"""UI components for road condition data collector."""
from AppKit import (
    NSButton,
    NSWindow,
    NSWindowStyleMaskClosable,
    NSWindowStyleMaskTitled,
    NSBezelStyleRounded,
    NSMakeRect,
    NSBackingStoreBuffered,
    NSTextField,
    NSFont,
    NSLeftTextAlignment,
    NSImageView,
    NSImageScaleProportionallyUpOrDown,
    NSImageAlignCenter,
    NSPopUpButton,
)


def create_main_window():
    style_mask = NSWindowStyleMaskTitled | NSWindowStyleMaskClosable
    window = NSWindow.alloc().initWithContentRect_styleMask_backing_defer_(
        NSMakeRect(0, 0, 900, 420), style_mask, NSBackingStoreBuffered, False
    )
    window.center()
    window.setTitle_("Road Condition Data Collector")
    return window


def _create_label(rect, text, font=None, alignment=NSLeftTextAlignment):
    label = NSTextField.alloc().initWithFrame_(rect)
    label.setStringValue_(text)
    label.setBezeled_(False)
    label.setDrawsBackground_(False)
    label.setEditable_(False)
    label.setSelectable_(False)
    label.setAlignment_(alignment)
    if font:
        label.setFont_(font)
    return label


def setup_ui_components(window, available_cameras=None, camera_names=None):
    content_view = window.contentView()
    components = {}
    
    title = _create_label(NSMakeRect(20, 350, 400, 30), "Road Condition Data Collection", 
                         NSFont.boldSystemFontOfSize_(18))
    content_view.addSubview_(title)

    camera_label = _create_label(NSMakeRect(20, 310, 150, 20), "Camera:")
    content_view.addSubview_(camera_label)

    camera_popup = NSPopUpButton.alloc().initWithFrame_(NSMakeRect(20, 280, 300, 25))
    if camera_names:
        camera_popup.addItemsWithTitles_(camera_names)
        camera_popup.selectItemAtIndex_(0)
    components["camera_popup"] = camera_popup
    content_view.addSubview_(camera_popup)

    info_label = _create_label(NSMakeRect(20, 240, 400, 40),
        "Note: Road conditions and problem types will be annotated later with bounding boxes for YOLO training.",
        NSFont.systemFontOfSize_(11))
    content_view.addSubview_(info_label)

    image_view = NSImageView.alloc().initWithFrame_(NSMakeRect(480, 50, 400, 300))
    image_view.setImageScaling_(NSImageScaleProportionallyUpOrDown)
    image_view.setImageAlignment_(NSImageAlignCenter)
    image_view.setImageFrameStyle_(0)
    components["image_view"] = image_view
    content_view.addSubview_(image_view)
    
    preview_label = _create_label(NSMakeRect(480, 350, 400, 20), "Most Recent Capture",
                                  NSFont.boldSystemFontOfSize_(12))
    content_view.addSubview_(preview_label)

    capture_button = NSButton.alloc().initWithFrame_(NSMakeRect(150, 180, 200, 50))
    capture_button.setTitle_("Capture Snapshot")
    capture_button.setBezelStyle_(NSBezelStyleRounded)
    components["capture_button"] = capture_button
    content_view.addSubview_(capture_button)

    reconnect_button = NSButton.alloc().initWithFrame_(NSMakeRect(20, 180, 120, 40))
    reconnect_button.setTitle_("Reconnect GPS")
    reconnect_button.setBezelStyle_(NSBezelStyleRounded)
    components["reconnect_button"] = reconnect_button
    content_view.addSubview_(reconnect_button)

    status_label = _create_label(NSMakeRect(20, 80, 400, 30), "Ready to capture")
    components["status_label"] = status_label
    content_view.addSubview_(status_label)

    count_label = _create_label(NSMakeRect(20, 50, 400, 20), "")
    components["count_label"] = count_label
    content_view.addSubview_(count_label)

    auto_capture_label = _create_label(NSMakeRect(20, 20, 400, 20), 
        "Auto-capture: Enabled (every 20m)", NSFont.systemFontOfSize_(10))
    components["auto_capture_label"] = auto_capture_label
    content_view.addSubview_(auto_capture_label)

    return components

