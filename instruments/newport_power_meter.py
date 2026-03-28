"""
Newport 2936-R USB power meter driver.

Communicates via the Newport USB DLL (usbdll.dll).
"""

import ctypes
from ctypes import (
    c_long, c_int, c_char_p, c_ulong, c_ubyte,
    POINTER, byref, create_string_buffer,
)

# --------------------------------------------------------------------
# CONFIG – change this to the actual path where Newport USB driver is installed
# --------------------------------------------------------------------
USB_DLL_PATH = r"C:\Program Files\Newport\Newport USB Driver\Bin\usbdll.dll"

# Product ID for Newport Power Meter from NewportUSBDriver.inf (PID_CEC7)
NEWPORT_POWERMETER_PID = 0xCEC7  # 2936-R etc.

# --------------------------------------------------------------------
# Load DLL and declare function prototypes
# --------------------------------------------------------------------
usb = ctypes.WinDLL(USB_DLL_PATH)

usb.newp_usb_init_product.argtypes = [c_int]
usb.newp_usb_init_product.restype = c_long

usb.newp_usb_get_device_info.argtypes = [c_char_p]
usb.newp_usb_get_device_info.restype = c_long

usb.newp_usb_send_ascii.argtypes = [c_long, c_char_p, c_ulong]
usb.newp_usb_send_ascii.restype = c_long

usb.newp_usb_get_ascii_by_DeviceID.argtypes = [
    c_long,
    POINTER(c_ubyte),
    c_ulong,
    POINTER(c_ulong),
]
usb.newp_usb_get_ascii_by_DeviceID.restype = c_long

usb.newp_usb_uninit_system.argtypes = []
usb.newp_usb_uninit_system.restype = None


# --------------------------------------------------------------------
# Helper functions
# --------------------------------------------------------------------
def init_newport_pms():
    """Open all Newport power meters on the USB bus. Returns True on success."""
    status = usb.newp_usb_init_product(NEWPORT_POWERMETER_PID)
    return status == 0


def list_devices():
    """Return list of (device_id, description) for all open devices."""
    buf = create_string_buffer(4096)
    status = usb.newp_usb_get_device_info(buf)
    if status != 0:
        raise RuntimeError(f"newp_usb_get_device_info failed, status={status}")

    text = buf.value.decode("ascii", errors="ignore").strip(";\0")
    devices = []
    if text:
        for entry in text.split(";"):
            dev_id_str, desc = entry.split(",", 1)
            devices.append((int(dev_id_str), desc))
    return devices


def send_ascii(device_id: int, cmd: str):
    """Send an ASCII command to the given DeviceID."""
    cmd_bytes = cmd.encode("ascii")
    status = usb.newp_usb_send_ascii(
        c_long(device_id), c_char_p(cmd_bytes), c_ulong(len(cmd_bytes))
    )
    if status != 0:
        raise RuntimeError(f"newp_usb_send_ascii failed, status={status}")


def read_ascii(device_id: int, bufsize: int = 1024) -> str:
    """Read ASCII response from device. Strip CR/LF and NULs."""
    buf = (c_ubyte * bufsize)()
    bytes_read = c_ulong(0)
    status = usb.newp_usb_get_ascii_by_DeviceID(
        c_long(device_id), buf, c_ulong(bufsize), byref(bytes_read)
    )
    if status != 0:
        raise RuntimeError(f"newp_usb_get_ascii_by_DeviceID failed, status={status}")

    raw = bytes(buf[: bytes_read.value])
    text = raw.decode("ascii", errors="ignore")
    text = text.strip("\x00\r\n ")
    return text


def query(device_id: int, cmd: str, bufsize: int = 1024) -> str:
    """Convenience: send command then read reply."""
    send_ascii(device_id, cmd)
    return read_ascii(device_id, bufsize)


def parse_float_from_reply(reply: str) -> float:
    """Extract the first float-looking number from the reply string."""
    token = reply.replace(",", " ").split()[0]
    return float(token)


def init_and_get_id(channel: int = 1) -> int:
    """Initialize Newport USB, select channel, return device ID."""
    if not init_newport_pms():
        raise RuntimeError("Could not initialize Newport USB power meters")

    devices = list_devices()
    if not devices:
        raise RuntimeError("No Newport power meters found")

    dev_id, desc = devices[0]
    print(f"Using Newport DeviceID {dev_id}: {desc}")

    idn = query(dev_id, "*IDN?")
    print("Newport IDN:", idn)

    send_ascii(dev_id, f"PM:CHAN {channel}")
    return dev_id


def read_power(dev_id: int) -> float:
    """Read a single power value (units = whatever the meter is set to)."""
    power_str = query(dev_id, "PM:Power?")
    return parse_float_from_reply(power_str)


def shutdown():
    """Close all USB instruments."""
    usb.newp_usb_uninit_system()
