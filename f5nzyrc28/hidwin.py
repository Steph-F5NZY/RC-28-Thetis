# Copyright (C) 2026 Steph Collas (F5NZY)
# SPDX-License-Identifier: GPL-3.0-only
# Additional terms under GPLv3 section 7: see NOTICE.txt
"""Accès au RC-28 (USB HID) sous Windows, sans module à installer."""
import ctypes
import sys
import threading
from ctypes import wintypes as W

VID, PID = 0x0C26, 0x001E
TAG = "vid_%04x&pid_%04x" % (VID, PID)


def strip_report_id(raw):
    """Windows met en tête un octet 0 quand l'appareil ne numérote pas ses rapports."""
    return raw[1:] if raw[:1] == b"\x00" else raw


if sys.platform == "win32":
    class GUID(ctypes.Structure):
        _fields_ = [("a", W.DWORD), ("b", W.WORD), ("c", W.WORD), ("d", ctypes.c_ubyte * 8)]

    class IFDATA(ctypes.Structure):
        _fields_ = [("cbSize", W.DWORD), ("guid", GUID), ("flags", W.DWORD), ("reserved", ctypes.c_void_p)]

    class OVERLAPPED(ctypes.Structure):
        _fields_ = [("Internal", ctypes.c_void_p), ("InternalHigh", ctypes.c_void_p),
                    ("Offset", W.DWORD), ("OffsetHigh", W.DWORD), ("hEvent", W.HANDLE)]

    class CAPS(ctypes.Structure):
        _fields_ = [("Usage", W.USHORT), ("UsagePage", W.USHORT), ("In", W.USHORT),
                    ("Out", W.USHORT), ("Feature", W.USHORT), ("rest", W.USHORT * 27)]

    k32 = ctypes.WinDLL("kernel32", use_last_error=True)
    sapi = ctypes.WinDLL("setupapi", use_last_error=True)
    hid = ctypes.WinDLL("hid", use_last_error=True)
    INVALID = ctypes.c_void_p(-1).value

    def _proto(f, res, *args):
        f.restype, f.argtypes = res, list(args)

    P = ctypes.POINTER
    _proto(hid.HidD_GetHidGuid, None, P(GUID))
    _proto(hid.HidD_GetPreparsedData, W.BOOLEAN, W.HANDLE, P(ctypes.c_void_p))
    _proto(hid.HidD_FreePreparsedData, W.BOOLEAN, ctypes.c_void_p)
    _proto(hid.HidP_GetCaps, W.LONG, ctypes.c_void_p, P(CAPS))
    _proto(sapi.SetupDiGetClassDevsW, W.HANDLE, P(GUID), W.LPCWSTR, W.HWND, W.DWORD)
    _proto(sapi.SetupDiEnumDeviceInterfaces, W.BOOL, W.HANDLE, ctypes.c_void_p, P(GUID), W.DWORD, P(IFDATA))
    _proto(sapi.SetupDiGetDeviceInterfaceDetailW, W.BOOL, W.HANDLE, P(IFDATA), ctypes.c_void_p,
           W.DWORD, P(W.DWORD), ctypes.c_void_p)
    _proto(sapi.SetupDiDestroyDeviceInfoList, W.BOOL, W.HANDLE)
    _proto(k32.CreateFileW, W.HANDLE, W.LPCWSTR, W.DWORD, W.DWORD, ctypes.c_void_p, W.DWORD, W.DWORD, W.HANDLE)
    _proto(k32.CreateEventW, W.HANDLE, ctypes.c_void_p, W.BOOL, W.BOOL, W.LPCWSTR)
    _proto(k32.ResetEvent, W.BOOL, W.HANDLE)
    _proto(k32.ReadFile, W.BOOL, W.HANDLE, ctypes.c_void_p, W.DWORD, P(W.DWORD), P(OVERLAPPED))
    _proto(k32.WriteFile, W.BOOL, W.HANDLE, ctypes.c_void_p, W.DWORD, P(W.DWORD), ctypes.c_void_p)
    _proto(k32.WaitForSingleObject, W.DWORD, W.HANDLE, W.DWORD)
    _proto(k32.GetOverlappedResult, W.BOOL, W.HANDLE, P(OVERLAPPED), P(W.DWORD), W.BOOL)
    _proto(k32.CancelIo, W.BOOL, W.HANDLE)
    _proto(k32.CloseHandle, W.BOOL, W.HANDLE)

    def find_path():
        guid = GUID()
        hid.HidD_GetHidGuid(ctypes.byref(guid))
        info = sapi.SetupDiGetClassDevsW(ctypes.byref(guid), None, None, 0x12)
        if info == INVALID:
            return None
        try:
            index = 0
            while True:
                iface = IFDATA()
                iface.cbSize = ctypes.sizeof(IFDATA)
                if not sapi.SetupDiEnumDeviceInterfaces(info, None, ctypes.byref(guid), index, ctypes.byref(iface)):
                    return None
                index += 1
                need = W.DWORD()
                sapi.SetupDiGetDeviceInterfaceDetailW(info, ctypes.byref(iface), None, 0, ctypes.byref(need), None)
                buf = ctypes.create_string_buffer(need.value + 4)
                ctypes.cast(buf, P(W.DWORD))[0] = 8 if ctypes.sizeof(ctypes.c_void_p) == 8 else 6
                if sapi.SetupDiGetDeviceInterfaceDetailW(info, ctypes.byref(iface), buf, need, None, None):
                    path = ctypes.wstring_at(ctypes.addressof(buf) + 4)
                    if TAG in path.lower():
                        return path
        finally:
            sapi.SetupDiDestroyDeviceInfoList(info)


class RC28Device(threading.Thread):
    """Lit le RC-28 dans un fil à part ; se reconnecte tout seul."""

    def __init__(self, on_report, on_state):
        super().__init__(daemon=True)
        self.on_report, self.on_state = on_report, on_state
        self._stop_evt = threading.Event()
        self._lock = threading.Lock()
        self._out = None
        self._out_len = 0
        self._leds = 0x0F

    def stop(self):
        self._stop_evt.set()

    def set_leds(self, mask):
        with self._lock:
            self._leds = mask
            self._write()

    def _write(self):
        if self._out is None:
            return
        data = bytes([0, 1, self._leds]).ljust(self._out_len, b"\x00")
        done = W.DWORD()
        k32.WriteFile(self._out, data, len(data), ctypes.byref(done), None)

    def run(self):
        if sys.platform != "win32":
            return
        while not self._stop_evt.is_set():
            path = find_path()
            if path:
                self._session(path)
            self._stop_evt.wait(1.0)

    def _session(self, path):
        rd = k32.CreateFileW(path, 0x80000000, 3, None, 3, 0x40000000, None)
        if rd == INVALID:
            return
        wr = k32.CreateFileW(path, 0x40000000, 3, None, 3, 0, None)
        event = k32.CreateEventW(None, True, False, None)
        try:
            pre, caps = ctypes.c_void_p(), CAPS()
            if not hid.HidD_GetPreparsedData(rd, ctypes.byref(pre)):
                return
            hid.HidP_GetCaps(pre, ctypes.byref(caps))
            hid.HidD_FreePreparsedData(pre)
            with self._lock:
                self._out = None if wr == INVALID else wr
                self._out_len = caps.Out
                self._write()
            self.on_state(True)
            buf = ctypes.create_string_buffer(caps.In)
            while not self._stop_evt.is_set():
                ov, got = OVERLAPPED(), W.DWORD()
                ov.hEvent = event
                k32.ResetEvent(event)
                if not k32.ReadFile(rd, buf, caps.In, None, ctypes.byref(ov)) and ctypes.get_last_error() != 997:
                    break
                while k32.WaitForSingleObject(event, 100) != 0:
                    if self._stop_evt.is_set():
                        k32.CancelIo(rd)
                        k32.GetOverlappedResult(rd, ctypes.byref(ov), ctypes.byref(got), True)
                        return
                if not k32.GetOverlappedResult(rd, ctypes.byref(ov), ctypes.byref(got), False):
                    break
                self.on_report(strip_report_id(buf.raw[:got.value]))
        finally:
            with self._lock:
                if self._stop_evt.is_set():
                    self._leds = 0x0F
                    self._write()
                self._out = None
            k32.CloseHandle(rd)
            if wr != INVALID:
                k32.CloseHandle(wr)
            k32.CloseHandle(event)
            self.on_state(False)
