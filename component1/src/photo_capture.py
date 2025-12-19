"""Photo capture using AVFoundation."""
import objc
from AVFoundation import (
    AVCaptureDevice,
    AVCaptureDeviceInput,
    AVCapturePhotoOutput,
    AVCaptureSession,
    AVCaptureSessionPresetPhoto,
    AVMediaTypeVideo,
)
from Foundation import NSObject


class PhotoCaptureDelegate(NSObject):
    def initWithTarget_(self, callback):
        self = objc.super(PhotoCaptureDelegate, self).init()
        if self is None:
            return None
        self._callback = callback
        return self

    def captureOutput_didFinishProcessingPhoto_error_(self, output, photo, error):
        if error is not None:
            self._callback(success=False, data=None)
            return
        data = photo.fileDataRepresentation()
        self._callback(success=True, data=data)


def get_available_cameras():
    devices = AVCaptureDevice.devicesWithMediaType_(AVMediaTypeVideo)
    return list(devices) if devices else []


def get_camera_name(device):
    if device is None:
        return "Unknown Camera"
    if device.respondsToSelector_(b"localizedName"):
        name = device.localizedName()
        if name:
            return str(name)
    if device.respondsToSelector_(b"uniqueID"):
        unique_id = device.uniqueID()
        if unique_id:
            return str(unique_id)
    return "Unknown Camera"


def create_capture_session(device=None):
    capture_session = AVCaptureSession.alloc().init()
    capture_session.beginConfiguration()
    if capture_session.canSetSessionPreset_(AVCaptureSessionPresetPhoto):
        capture_session.setSessionPreset_(AVCaptureSessionPresetPhoto)

    if device is None:
        device = AVCaptureDevice.defaultDeviceWithMediaType_(AVMediaTypeVideo)
    
    if device is None:
        return None, None, None, None

    input_device, error_ptr = AVCaptureDeviceInput.deviceInputWithDevice_error_(device, None)
    if error_ptr is not None:
        return None, None, None, None

    if capture_session.canAddInput_(input_device):
        capture_session.addInput_(input_device)
    else:
        return None, None, None, None

    photo_output = AVCapturePhotoOutput.alloc().init()
    if capture_session.canAddOutput_(photo_output):
        capture_session.addOutput_(photo_output)
    else:
        return None, None, None, None

    capture_session.commitConfiguration()
    capture_session.startRunning()

    return capture_session, photo_output, device, input_device


def switch_camera(capture_session, new_device, current_input=None):
    if new_device is None:
        return False, None, "No device provided"
    
    capture_session.beginConfiguration()
    
    if current_input is not None:
        capture_session.removeInput_(current_input)
    else:
        inputs = capture_session.inputs()
        if inputs:
            for input_obj in inputs:
                if input_obj.respondsToSelector_(b"device"):
                    device = input_obj.device()
                    if device and device.hasMediaType_(AVMediaTypeVideo):
                        capture_session.removeInput_(input_obj)
                        break
    
    new_input, error_ptr = AVCaptureDeviceInput.deviceInputWithDevice_error_(new_device, None)
    if error_ptr is not None:
        capture_session.commitConfiguration()
        return False, None, f"Could not access camera: {error_ptr}"
    
    if capture_session.canAddInput_(new_input):
        capture_session.addInput_(new_input)
        capture_session.commitConfiguration()
        return True, new_input, None
    else:
        capture_session.commitConfiguration()
        return False, None, "Unable to add camera input"

