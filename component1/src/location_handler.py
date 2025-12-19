"""GPS location handling using NMEA."""
import objc
import socket
import time
import pynmea2
from threading import Thread, Lock
from Foundation import NSObject, NSTimer, NSRunLoop, NSDefaultRunLoopMode

from src.config import NMEA_HOST, NMEA_PORT


class SimpleCoordinate:
    def __init__(self, latitude, longitude):
        self.latitude = latitude
        self.longitude = longitude


class SimpleLocation:
    def __init__(self, latitude, longitude, course=None, course_accuracy=None, timestamp=None):
        self._coordinate = SimpleCoordinate(latitude, longitude)
        self._course = course
        self._course_accuracy = course_accuracy
        self._timestamp = timestamp if timestamp is not None else time.time()
    
    def coordinate(self):
        return self._coordinate
    
    def course(self):
        return self._course
    
    def courseAccuracy(self):
        return self._course_accuracy


class NMEAListener:
    def __init__(self, host, port):
        self.host = host
        self.port = port
        self.latest_data = {"ts": None, "lat": None, "lon": None, "spd": None, "acc": None, "course": None}
        self.lock = Lock()
        self.running = False
        self.thread = None
    
    def start(self):
        if self.running:
            return
        self.running = True
        self.thread = Thread(target=self._nmea_listener, daemon=True)
        self.thread.start()
    
    def stop(self):
        self.running = False
    
    def reconnect(self):
        print("Reconnecting to NMEA server...")
        self.stop()
        if self.thread is not None:
            self.thread.join(timeout=2.0)
        with self.lock:
            self.latest_data = {"ts": None, "lat": None, "lon": None, "spd": None, "acc": None, "course": None}
        self.start()
    
    def _nmea_listener(self):
        buf = ""
        reconnect_delay = 1.0
        while self.running:
            try:
                with socket.create_connection((self.host, self.port), timeout=10) as s:
                    s.settimeout(5)
                    reconnect_delay = 1.0
                    buf = ""
                    print(f"Connected to NMEA server at {self.host}:{self.port}")

                    while self.running:
                        try:
                            chunk = s.recv(1024).decode("ascii", errors="ignore")
                        except socket.timeout:
                            continue
                        if not chunk:
                            break
                        buf += chunk

                        while "\n" in buf:
                            line, buf = buf.split("\n", 1)
                            line = line.strip()
                            if not line.startswith("$"):
                                continue

                            try:
                                msg = pynmea2.parse(line)
                            except Exception:
                                continue

                            with self.lock:
                                if msg.sentence_type in ("RMC", "GPRMC", "GNRMC"):
                                    self.latest_data["ts"] = time.time()
                                    if msg.latitude is not None and msg.longitude is not None:
                                        self.latest_data["lat"] = msg.latitude
                                        self.latest_data["lon"] = msg.longitude
                                    self.latest_data["spd"] = getattr(msg, "spd_over_grnd", None)
                                    course = getattr(msg, "true_course", None)
                                    if course is None:
                                        course = getattr(msg, "course", None)
                                    if course is not None and course != "":
                                        self.latest_data["course"] = float(course)
                                    else:
                                        self.latest_data["course"] = None
                                elif msg.sentence_type in ("GGA", "GPGGA", "GNGGA"):
                                    self.latest_data["acc"] = getattr(msg, "hdop", None)
            except OSError:
                time.sleep(reconnect_delay)
                reconnect_delay = min(reconnect_delay * 2.0, 10.0)
    
    def get_latest_location(self):
        with self.lock:
            if self.latest_data["lat"] is not None and self.latest_data["lon"] is not None:
                return {
                    "lat": self.latest_data["lat"],
                    "lon": self.latest_data["lon"],
                    "course": self.latest_data["course"],
                    "acc": self.latest_data["acc"],
                    "ts": self.latest_data["ts"]
                }
        return None


class LocationDelegate(NSObject):
    def init(self):
        # Delegate to the configurable initializer (defaults applied there)
        return self.initWithHost_port_(None, None)

    def initWithHost_port_(self, host, port):
        self = objc.super(LocationDelegate, self).init()
        if self is None:
            return None

        self.latest_location = None
        self.previous_location = None
        self.latest_heading = None
        self.heading_accuracy = None
        self.latest_course = None
        self.course_accuracy = None
        self._distance_callback = None

        host = host or NMEA_HOST
        port = int(port) if port is not None else NMEA_PORT

        self.nmea_listener = NMEAListener(host, port)
        self.nmea_listener.start()
        self._start_update_timer()

        return self

    @objc.python_method
    def set_distance_callback(self, callback):
        self._distance_callback = callback
    
    @objc.python_method
    def reconnect_nmea(self):
        if self.nmea_listener is not None:
            self.nmea_listener.reconnect()

    @objc.python_method
    def _start_update_timer(self):
        timer = NSTimer.timerWithTimeInterval_target_selector_userInfo_repeats_(
            0.5, self, "timerFired:", None, True
        )
        NSRunLoop.currentRunLoop().addTimer_forMode_(timer, NSDefaultRunLoopMode)

    def timerFired_(self, timer):
        self._check_location_update()

    @objc.python_method
    def _check_location_update(self):
        data = self.nmea_listener.get_latest_location()
        if data is None:
            return
        
        location_changed = False
        if self.latest_location is None:
            location_changed = True
        else:
            current_coord = self.latest_location.coordinate()
            if (abs(current_coord.latitude - data["lat"]) > 1e-8 or 
                abs(current_coord.longitude - data["lon"]) > 1e-8):
                location_changed = True
        
        if not location_changed:
            if data["course"] is not None and self.latest_course != data["course"]:
                self.latest_course = data["course"]
                self.course_accuracy = None
            return
        
        new_location = SimpleLocation(
            latitude=data["lat"],
            longitude=data["lon"],
            course=data["course"],
            course_accuracy=None,
            timestamp=data["ts"]
        )
        
        if self.latest_location is not None:
            self.previous_location = self.latest_location
        
        self.latest_location = new_location
        print(f"Location update: Lat: {data['lat']}, Lon: {data['lon']}")
        
        if data["course"] is not None:
            self.latest_course = data["course"]
            self.course_accuracy = None
        
        if self._distance_callback is not None:
            self._distance_callback(new_location)


class DummyLocationManager:
    def __init__(self):
        pass


def create_location_manager(host=None, port=None):
    location_delegate = LocationDelegate.alloc().initWithHost_port_(host, port)
    location_manager = DummyLocationManager()
    return location_manager, location_delegate
