"""Road condition data collection app."""
import argparse
import os
import time
import json
from datetime import datetime, timezone
from io import BytesIO

import objc
from AppKit import NSApp, NSApplication, NSSound, NSImage
from Foundation import NSObject, NSTimer, NSRunLoop, NSDefaultRunLoopMode
from PyObjCTools import AppHelper
from PIL import Image
from AVFoundation import AVCapturePhotoSettings

from src.config import CAPTURE_DIR, NMEA_HOST, NMEA_PORT
from src.utils import format_heading, bearing_between, distance_between
from src.location_handler import SimpleCoordinate, create_location_manager
from src.photo_capture import (
    create_capture_session,
    PhotoCaptureDelegate,
    get_available_cameras,
    get_camera_name,
    switch_camera,
)
from src.ui import create_main_window, setup_ui_components

os.environ.pop("CAPTURE_LOGGER_SKIP_REEXEC", None)


class AppController(NSObject):
    def init(self):
        # Delegate to the configurable initializer (defaults handled downstream)
        return self.initWithHost_port_(None, None)

    def initWithHost_port_(self, host, port):
        self = objc.super(AppController, self).init()
        if self is None:
            return None

        CAPTURE_DIR.mkdir(parents=True, exist_ok=True)
        self.location_manager, self.location_delegate = create_location_manager(
            host=host, port=port
        )

        self.available_cameras = get_available_cameras()
        if not self.available_cameras:
            print("No video capture devices found")
            return None

        (
            self.capture_session,
            self.photo_output,
            self.current_camera,
            self.current_input,
        ) = create_capture_session()

        self._active_photo_delegates = []
        self._capture_in_progress = False
        self._capture_timeout_timer = None
        self._last_capture_location = None
        self._auto_capture_enabled = True
        self._auto_capture_distance_threshold = 20.0
        self._distance_check_timer = None
        self._last_capture_time = None

        return self

    def applicationDidFinishLaunching_(self, notification):
        self.window = create_main_window()
        camera_names = [get_camera_name(cam) for cam in self.available_cameras]
        ui_components = setup_ui_components(self.window, self.available_cameras, camera_names)
        
        self.image_view = ui_components["image_view"]
        self.status_label = ui_components["status_label"]
        self.count_label = ui_components["count_label"]
        self.camera_popup = ui_components["camera_popup"]
        self.auto_capture_label = ui_components["auto_capture_label"]
        
        ui_components["capture_button"].setTarget_(self)
        ui_components["capture_button"].setAction_("capturePressed:")
        ui_components["reconnect_button"].setTarget_(self)
        ui_components["reconnect_button"].setAction_("reconnectGPSPressed:")
        
        self.camera_popup.setTarget_(self)
        self.camera_popup.setAction_("cameraChanged:")
        
        if self.current_camera in self.available_cameras:
            index = self.available_cameras.index(self.current_camera)
            self.camera_popup.selectItemAtIndex_(index)
        
        self._update_count_label()
        self._load_most_recent_image()
        self._initialize_last_capture_location()
        
        if self._last_capture_location is None:
            self.auto_capture_label.setStringValue_(
                f"Auto-capture: Waiting for location... ({self._auto_capture_distance_threshold}m threshold)"
            )
        else:
            self.auto_capture_label.setStringValue_(
                f"Auto-capture: 0.0m / {self._auto_capture_distance_threshold}m"
            )
        
        self.location_delegate.set_distance_callback(self._on_location_update)
        print(f"Auto-capture enabled: {self._auto_capture_enabled}, threshold: {self._auto_capture_distance_threshold}m")
        print(f"Last capture location initialized: {self._last_capture_location is not None}")
        self._start_distance_check_timer()
        
        self.window.makeKeyAndOrderFront_(None)
        NSApp.activateIgnoringOtherApps_(True)
        self.window.setDelegate_(self)

    def applicationWillTerminate_(self, notification):
        if self._distance_check_timer is not None:
            self._distance_check_timer.invalidate()
            self._distance_check_timer = None
        if self.capture_session.isRunning():
            self.capture_session.stopRunning()

    def windowWillClose_(self, notification):
        NSApp.terminate_(self)

    @objc.python_method
    def _update_count_label(self):
        json_files = list(CAPTURE_DIR.glob("*.json"))
        self.count_label.setStringValue_(f"Total captures: {len(json_files)} / 500 minimum")

    @objc.python_method
    def _load_most_recent_image(self):
        image_files = sorted(CAPTURE_DIR.glob("*.jpg"), key=lambda p: p.stat().st_mtime, reverse=True)
        if image_files:
            image = NSImage.alloc().initWithContentsOfFile_(str(image_files[0]))
            self.image_view.setImage_(image if image else None)
        else:
            self.image_view.setImage_(None)

    @objc.python_method
    def _play_capture_sound(self):
        for sound_name in ["CameraShutter", "Glass", "Tink"]:
            sound = NSSound.soundNamed_(sound_name)
            if sound is not None:
                sound.play()
                return

    @objc.python_method
    def _initialize_last_capture_location(self):
        json_files = sorted(CAPTURE_DIR.glob("*.json"), key=lambda p: p.stat().st_mtime, reverse=True)
        if json_files:
            with open(json_files[0], "r", encoding="utf-8") as f:
                data = json.load(f)
            latitude = data.get("latitude")
            longitude = data.get("longitude")
            if latitude is not None and longitude is not None:
                self._last_capture_location = SimpleCoordinate(latitude, longitude)
                print(f"Initialized last capture location from {json_files[0].name}")

    @objc.python_method
    def _start_distance_check_timer(self):
        self._distance_check_timer = NSTimer.timerWithTimeInterval_target_selector_userInfo_repeats_(
            0.5, self, "timerFired:", None, True
        )
        NSRunLoop.currentRunLoop().addTimer_forMode_(self._distance_check_timer, NSDefaultRunLoopMode)

    def timerFired_(self, timer):
        self._check_distance_and_update_ui()
    
    def captureTimeoutFired_(self, timer):
        if self._capture_in_progress:
            print("Warning: Capture timeout - clearing stuck flag")
            self._capture_in_progress = False
            if self._active_photo_delegates:
                self._active_photo_delegates.clear()
        self._capture_timeout_timer = None

    @objc.python_method
    def _check_distance_and_update_ui(self):
        if not self._auto_capture_enabled:
            return
        if self._capture_in_progress or len(self._active_photo_delegates) > 0:
            return
        if self._last_capture_time is not None:
            if time.time() - self._last_capture_time < 0.5:
                return

        location = self.location_delegate.latest_location
        if location is None:
            if hasattr(self, 'auto_capture_label'):
                self.auto_capture_label.setStringValue_(
                    f"Auto-capture: Waiting for location... ({self._auto_capture_distance_threshold}m threshold)"
                )
            return

        current_coord = location.coordinate()
        if self._last_capture_location is None:
            self._last_capture_location = current_coord
            self._update_distance_label(0.0)
            return

        distance = distance_between(self._last_capture_location, current_coord)
        if distance is None:
            return

        self._update_distance_label(distance)

        if distance >= self._auto_capture_distance_threshold:
            print(f"Auto-capturing: moved {distance:.1f}m since last capture")
            self._last_capture_location = current_coord
            self._update_distance_label(0.0)
            self._capture_image(auto_capture=True)

    @objc.python_method
    def _update_distance_label(self, distance):
        if hasattr(self, 'auto_capture_label'):
            AppHelper.callAfter(lambda: self.auto_capture_label.setStringValue_(
                f"Auto-capture: {distance:.1f}m / {self._auto_capture_distance_threshold}m"
            ))

    @objc.python_method
    def _on_location_update(self, location):
        pass

    def capturePressed_(self, sender):
        self._capture_image(auto_capture=False)

    @objc.python_method
    def _capture_image(self, auto_capture=False):
        if self._capture_in_progress or len(self._active_photo_delegates) > 0:
            if not auto_capture:
                self.status_label.setStringValue_("Capture already in progress. Please wait.")
            return
        
        if not self.capture_session.isRunning():
            print("Warning: Capture session is not running. Attempting to restart...")
            try:
                self.capture_session.startRunning()
                time.sleep(0.1)
            except Exception:
                self._capture_in_progress = False
                if not auto_capture:
                    self.status_label.setStringValue_("Camera session error. Please restart the app.")
                return
        
        self._capture_in_progress = True
        self._last_capture_time = time.time()
        
        if self._capture_timeout_timer is not None:
            self._capture_timeout_timer.invalidate()
        
        self._capture_timeout_timer = NSTimer.timerWithTimeInterval_target_selector_userInfo_repeats_(
            5.0, self, "captureTimeoutFired:", None, False
        )
        NSRunLoop.currentRunLoop().addTimer_forMode_(self._capture_timeout_timer, NSDefaultRunLoopMode)
        
        timestamp = datetime.now(timezone.utc)
        base_name = timestamp.strftime("%Y%m%d_%H%M%S")
        image_path = CAPTURE_DIR / f"{base_name}.jpg"
        metadata_path = CAPTURE_DIR / f"{base_name}.json"

        location = self.location_delegate.latest_location
        coord = location.coordinate() if location is not None else None
        latitude = coord.latitude if coord is not None else None
        longitude = coord.longitude if coord is not None else None

        heading = self.location_delegate.latest_heading
        heading_label = format_heading(heading) if heading is not None else None
        heading_accuracy = self.location_delegate.heading_accuracy
        if heading_accuracy is not None and heading_accuracy < 0:
            heading_accuracy = None

        course = self.location_delegate.latest_course
        course_label = format_heading(course) if course is not None else None
        course_accuracy = self.location_delegate.course_accuracy

        direction_degrees = None
        direction_cardinal = None
        direction_accuracy = None
        direction_source = None

        if heading is not None:
            direction_degrees, direction_cardinal, direction_accuracy, direction_source = heading, heading_label, heading_accuracy, "heading"
        elif course is not None:
            direction_degrees, direction_cardinal, direction_accuracy, direction_source = course, course_label, course_accuracy, "course"
        else:
            prev_loc = self.location_delegate.previous_location
            if location is not None and prev_loc is not None:
                bearing = bearing_between(prev_loc.coordinate(), location.coordinate())
                if bearing is not None:
                    direction_degrees, direction_cardinal, direction_source = bearing, format_heading(bearing), "derived"

        metadata = {
            "timestamp_iso": timestamp.isoformat(),
            "timestamp_utc": timestamp.strftime("%Y-%m-%d %H:%M:%S UTC"),
            "image_file": str(image_path.name),
            "image_path": str(image_path),
            "latitude": latitude,
            "longitude": longitude,
            "heading_degrees": heading,
            "heading_cardinal": heading_label,
            "heading_accuracy": heading_accuracy,
            "course_degrees": course,
            "course_cardinal": course_label,
            "course_accuracy": course_accuracy,
            "direction_degrees": direction_degrees,
            "direction_cardinal": direction_cardinal,
            "direction_accuracy": direction_accuracy,
            "direction_source": direction_source,
        }

        settings = AVCapturePhotoSettings.photoSettings()

        def on_photo_finished(success, data):
            if self._capture_timeout_timer is not None:
                self._capture_timeout_timer.invalidate()
                self._capture_timeout_timer = None
            
            self._capture_in_progress = False
            if delegate_ref in self._active_photo_delegates:
                self._active_photo_delegates.remove(delegate_ref)
            
            if not success or data is None:
                if not auto_capture:
                    self.status_label.setStringValue_("Failed to capture photo.")
                print("Failed to capture photo.")
            else:
                try:
                    image = Image.open(BytesIO(bytes(data)))
                    flipped_image = image.transpose(Image.Transpose.FLIP_TOP_BOTTOM)
                    flipped_image.save(image_path, format='JPEG', quality=95)
                except Exception:
                    with open(image_path, "wb") as f:
                        f.write(bytes(data))

                with open(metadata_path, "w", encoding="utf-8") as f:
                    json.dump(metadata, f, indent=2)

                if location is not None and not auto_capture:
                    self._last_capture_location = location.coordinate()
                    self._update_distance_label(0.0)

                self.status_label.setStringValue_(f"{'Auto-captured' if auto_capture else 'Captured'}: {image_path.name}")
                self._update_count_label()
                
                image = NSImage.alloc().initWithContentsOfFile_(str(image_path))
                if image is not None:
                    self.image_view.setImage_(image)
                
                print(f"{'Auto-captured' if auto_capture else 'Saved capture'} {image_path.name}")
                self._play_capture_sound()

        delegate_ref = PhotoCaptureDelegate.alloc().initWithTarget_(on_photo_finished)
        self._active_photo_delegates.append(delegate_ref)
        
        try:
            self.photo_output.capturePhotoWithSettings_delegate_(settings, delegate_ref)
        except Exception:
            self._capture_in_progress = False
            if self._capture_timeout_timer is not None:
                self._capture_timeout_timer.invalidate()
                self._capture_timeout_timer = None
            if delegate_ref in self._active_photo_delegates:
                self._active_photo_delegates.remove(delegate_ref)
            if not auto_capture:
                self.status_label.setStringValue_("Capture failed to start.")

    def cameraChanged_(self, sender):
        selected_index = self.camera_popup.indexOfSelectedItem()
        if selected_index < 0 or selected_index >= len(self.available_cameras):
            return
        
        new_camera = self.available_cameras[selected_index]
        if new_camera == self.current_camera:
            return
        
        if self._capture_in_progress or len(self._active_photo_delegates) > 0:
            self.status_label.setStringValue_("Cannot switch camera while capturing. Please wait.")
            if self.current_camera in self.available_cameras:
                self.camera_popup.selectItemAtIndex_(self.available_cameras.index(self.current_camera))
            return
        
        self.status_label.setStringValue_("Switching camera...")
        if self.capture_session.isRunning():
            self.capture_session.stopRunning()
        
        success, new_input, error = switch_camera(self.capture_session, new_camera, self.current_input)
        
        if success:
            self.current_camera = new_camera
            self.current_input = new_input
            self.capture_session.startRunning()
            camera_name = get_camera_name(new_camera)
            self.status_label.setStringValue_(f"Switched to: {camera_name}")
            print(f"Switched to camera: {camera_name}")
        else:
            self.status_label.setStringValue_(f"Failed to switch camera: {error}")
            print(f"Failed to switch camera: {error}")
            if self.current_camera in self.available_cameras:
                self.camera_popup.selectItemAtIndex_(self.available_cameras.index(self.current_camera))

    def reconnectGPSPressed_(self, sender):
        self.status_label.setStringValue_("Reconnecting to GPS server...")
        print("User requested GPS reconnection")
        if hasattr(self, 'location_delegate') and self.location_delegate is not None:
            self.location_delegate.reconnect_nmea()
            self.status_label.setStringValue_("GPS reconnection initiated. Check console for status.")
        else:
            self.status_label.setStringValue_("Error: Location delegate not found")
            print("Error: location_delegate not found")


def main():
    parser = argparse.ArgumentParser(description="Road condition data collection app")
    parser.add_argument(
        "--ip",
        dest="ip",
        default=NMEA_HOST,
        help=f"NMEA server IP/hostname (default: {NMEA_HOST})",
    )
    parser.add_argument(
        "--port",
        dest="port",
        type=int,
        default=NMEA_PORT,
        help=f"NMEA server port (default: {NMEA_PORT})",
    )
    args = parser.parse_args()

    app = NSApplication.sharedApplication()
    controller = AppController.alloc().initWithHost_port_(args.ip, args.port)
    app.setDelegate_(controller)
    AppHelper.runEventLoop()


if __name__ == "__main__":
    main()
