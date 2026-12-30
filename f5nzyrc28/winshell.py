# Copyright (C) 2026 Steph Collas (F5NZY)
# SPDX-License-Identifier: GPL-3.0-only
# Additional terms under GPLv3 section 7: see NOTICE.txt
"""Identité de RC-28 pour Thetis sous Windows : fenêtre et raccourcis, pour que l'épinglage garde la bonne icône."""
import ctypes
import os
import uuid
from .i18n import tr

APP_ID = "F5NZY.RC28"
NAME = "RC-28 pour Thetis"      # traduit à l'affichage
_PKEY = "9f4c2855-9f79-4b39-a8d0-e1d42de1d5f3"     # System.AppUserModel.*
_RELAUNCH_COMMAND, _RELAUNCH_ICON, _RELAUNCH_NAME, _ID = 2, 3, 4, 5
_IID_STORE = "886d8eeb-8cf2-4446-8d02-cdba1dbdcf99"
_CLSID_LINK = "00021401-0000-0000-c000-000000000046"
_IID_LINK = "000214f9-0000-0000-c000-000000000046"
_IID_FILE = "0000010b-0000-0000-c000-000000000046"


class GUID(ctypes.Structure):
    _fields_ = [("raw", ctypes.c_ubyte * 16)]

    def __init__(self, text):
        super().__init__()
        self.raw[:] = uuid.UUID(text).bytes_le


class KEY(ctypes.Structure):
    _fields_ = [("fmtid", GUID), ("pid", ctypes.c_uint32)]


class VARIANT(ctypes.Structure):          # PROPVARIANT, 24 octets en 64 bits
    _fields_ = [("vt", ctypes.c_ushort), ("r1", ctypes.c_ushort), ("r2", ctypes.c_ushort),
                ("r3", ctypes.c_ushort), ("text", ctypes.c_wchar_p), ("more", ctypes.c_void_p)]


def properties(folder):
    """Les propriétés de la fenêtre ; l'identifiant vient en dernier, Windows lit alors le reste."""
    exe, ico = os.path.join(folder, "RC-28_Thetis.exe"), os.path.join(folder, "rc28.ico")
    return ((_RELAUNCH_COMMAND, '"%s"' % exe), (_RELAUNCH_NAME, tr(NAME)),
            (_RELAUNCH_ICON, "%s,0" % ico), (_ID, APP_ID))


def _call(obj, index, types, *args):
    """Appelle la méthode numéro `index` d'un objet COM ; OSError si elle échoue."""
    table = ctypes.cast(obj, ctypes.POINTER(ctypes.POINTER(ctypes.c_void_p))).contents
    method = ctypes.WINFUNCTYPE(ctypes.c_long, ctypes.c_void_p, *types)(table[index])
    result = method(obj, *args)
    if result < 0:
        raise OSError("COM 0x%08X" % (result & 0xFFFFFFFF))


def _set(store, pid, text):
    key = KEY(GUID(_PKEY), pid)
    value = VARIANT(31 if text is not None else 0, 0, 0, 0, text, None)     # 31 : VT_LPWSTR
    _call(store, 6, (ctypes.c_void_p, ctypes.c_void_p), ctypes.byref(key), ctypes.byref(value))


def _window_store(hwnd):
    function = ctypes.windll.shell32.SHGetPropertyStoreForWindow
    function.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p]
    function.restype = ctypes.c_long
    store, iid = ctypes.c_void_p(), GUID(_IID_STORE)
    result = function(hwnd, ctypes.byref(iid), ctypes.byref(store))
    if result < 0 or not store.value:
        raise OSError("fenêtre 0x%08X" % (result & 0xFFFFFFFF))
    return store


def mark_window(hwnd, folder):
    """Dit à Windows quoi relancer (nom, icône, programme) quand on épingle la fenêtre."""
    if not os.path.isfile(os.path.join(folder, "RC-28_Thetis.exe")):
        return
    store = _window_store(hwnd)
    try:
        for pid, text in properties(folder):
            _set(store, pid, text)
    finally:
        _call(store, 2, ())


def mark_shortcuts(paths):
    """Donne la même identité aux raccourcis créés par l'installeur."""
    ole = ctypes.windll.ole32
    ole.CoInitialize(None)
    create = ole.CoCreateInstance
    create.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_uint32, ctypes.c_void_p, ctypes.c_void_p]
    create.restype = ctypes.c_long
    for path in paths:
        link, file, store = ctypes.c_void_p(), ctypes.c_void_p(), ctypes.c_void_p()
        clsid, iid = GUID(_CLSID_LINK), GUID(_IID_LINK)
        if create(ctypes.byref(clsid), None, 1, ctypes.byref(iid), ctypes.byref(link)) < 0:
            raise OSError("raccourci")
        for wanted, out in ((_IID_FILE, file), (_IID_STORE, store)):
            _call(link, 0, (ctypes.c_void_p, ctypes.c_void_p), ctypes.byref(GUID(wanted)), ctypes.byref(out))
        _call(file, 5, (ctypes.c_wchar_p, ctypes.c_uint32), path, 2)       # Load, en écriture
        _set(store, _ID, APP_ID)
        _call(store, 7, ())                                                 # Commit
        _call(file, 6, (ctypes.c_wchar_p, ctypes.c_int), path, 1)          # Save
        for obj in (store, file, link):
            _call(obj, 2, ())
