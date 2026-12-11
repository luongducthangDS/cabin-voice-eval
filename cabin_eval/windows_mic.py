"""Thu WAV PCM16 mono 16 kHz bằng waveIn của Windows."""
import ctypes as ct
from ctypes import wintypes as wt
import sys
import time


class Format(ct.Structure):
    _pack_ = 1
    _fields_ = [("tag", wt.WORD), ("channels", wt.WORD), ("rate", wt.DWORD),
                ("bytes_per_second", wt.DWORD), ("alignment", wt.WORD),
                ("bits", wt.WORD), ("extra", wt.WORD)]


class Caps(ct.Structure):
    _fields_ = [("manufacturer", wt.WORD), ("product", wt.WORD), ("driver", wt.DWORD),
                ("name", wt.WCHAR * 32), ("formats", wt.DWORD), ("channels", wt.WORD),
                ("reserved", wt.WORD)]


class Header(ct.Structure):
    _fields_ = [("data", ct.c_void_p), ("size", wt.DWORD), ("recorded", wt.DWORD),
                ("user", ct.c_size_t), ("flags", wt.DWORD), ("loops", wt.DWORD),
                ("next", ct.c_void_p), ("reserved", ct.c_size_t)]


def api():
    if sys.platform != "win32":
        raise OSError("Phần thu micro dùng Windows.")
    return ct.WinDLL("winmm")


def checked(lib, result):
    if result:
        message = ct.create_unicode_buffer(256)
        lib.waveInGetErrorTextW(result, message, len(message))
        raise OSError(f"Micro Windows ({result}): {message.value}")


def devices():
    lib = api()
    available = {}
    for index in range(lib.waveInGetNumDevs()):
        caps = Caps()
        if lib.waveInGetDevCapsW(index, ct.byref(caps), ct.sizeof(caps)) == 0:
            available[index] = caps.name
    return available


def query_format(device):
    """WAVE_FORMAT_QUERY checks driver support without opening the microphone."""
    lib = api()
    fmt = Format(1, 1, 16000, 32000, 2, 16, 0)
    checked(lib, lib.waveInOpen(None, device, ct.byref(fmt), 0, 0, 1))


def capture(device, seconds=5):
    lib = api()
    fmt = Format(1, 1, 16000, 32000, 2, 16, 0)
    handle = wt.HANDLE()
    checked(lib, lib.waveInOpen(ct.byref(handle), device, ct.byref(fmt), 0, 0, 0))
    try:
        buffer = ct.create_string_buffer(seconds * 32000)
        header = Header(data=ct.addressof(buffer), size=ct.sizeof(buffer))
        ref, size = ct.byref(header), ct.sizeof(header)
        checked(lib, lib.waveInPrepareHeader(handle, ref, size))
        try:
            checked(lib, lib.waveInAddBuffer(handle, ref, size))
            checked(lib, lib.waveInStart(handle))
            print(f"● ĐANG THU — đọc câu ngay bây giờ ({seconds} giây).", flush=True)
            deadline = time.monotonic() + seconds + 5
            while not header.flags & 1:  # WHDR_DONE
                if time.monotonic() >= deadline:
                    raise OSError("Micro chưa trả đủ mẫu. Kiểm tra thiết bị rồi thử lại.")
                time.sleep(0.05)
            if header.recorded != len(buffer):
                raise OSError("Windows trả về clip thiếu mẫu. Hãy thu lại.")
            return buffer.raw[:header.recorded]
        finally:
            lib.waveInReset(handle)
            lib.waveInUnprepareHeader(handle, ref, size)
    finally:
        lib.waveInClose(handle)
