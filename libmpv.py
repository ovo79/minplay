"""libmpv.py —— 用 ctypes 直接加载 libmpv-2.dll 控制播放。

比 IPC 方案更好：无子进程、无管道、同步 API。
嵌入窗口：initialize 之前 set_option_string("wid", str(hwnd))。
"""

import ctypes
import ctypes.util
import os
import sys

# mpv_format
MPV_FORMAT_NONE = 0
MPV_FORMAT_STRING = 1
MPV_FORMAT_FLAG = 3
MPV_FORMAT_INT64 = 4
MPV_FORMAT_DOUBLE = 5


def _find_libmpv():
    """找 libmpv-2.dll：打包后优先 _MEIPASS，其次程序目录，最后已知位置。"""
    candidates = []
    # PyInstaller onefile：解压目录
    if getattr(sys, "frozen", False):
        base = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(sys.executable)))
        candidates.append(os.path.join(base, "libmpv-2.dll"))
        candidates.append(os.path.join(os.path.dirname(os.path.abspath(sys.executable)), "libmpv-2.dll"))
    here = os.path.dirname(os.path.abspath(sys.argv[0]))
    candidates += [
        os.path.join(here, "libmpv-2.dll"),
        os.path.join(here, "mpv", "libmpv-2.dll"),
        r"H:\zumi\libmpv-2.dll",
    ]
    for c in candidates:
        if c and os.path.isfile(c):
            return c
    raise FileNotFoundError("找不到 libmpv-2.dll")


class LibMPV:
    def __init__(self, media, wid, volume=100):
        self._lib = ctypes.CDLL(_find_libmpv())
        lib = self._lib

        lib.mpv_create.restype = ctypes.c_void_p
        lib.mpv_initialize.argtypes = [ctypes.c_void_p]
        lib.mpv_initialize.restype = ctypes.c_int
        lib.mpv_set_option_string.argtypes = [ctypes.c_void_p, ctypes.c_char_p, ctypes.c_char_p]
        lib.mpv_set_option_string.restype = ctypes.c_int
        lib.mpv_command_string.argtypes = [ctypes.c_void_p, ctypes.c_char_p]
        lib.mpv_command_string.restype = ctypes.c_int
        lib.mpv_get_property.argtypes = [ctypes.c_void_p, ctypes.c_char_p, ctypes.c_int, ctypes.c_void_p]
        lib.mpv_get_property.restype = ctypes.c_int
        lib.mpv_terminate_destroy.argtypes = [ctypes.c_void_p]
        lib.mpv_set_property.argtypes = [ctypes.c_void_p, ctypes.c_char_p, ctypes.c_int, ctypes.c_void_p]
        lib.mpv_set_property.restype = ctypes.c_int

        self._ctx = lib.mpv_create()
        if not self._ctx:
            raise RuntimeError("mpv_create 失败")

        # 选项（必须在 initialize 之前）
        self._opt("wid", str(int(wid)))
        self._opt("osc", "no")
        self._opt("osd-bar", "no")
        self._opt("input-default-bindings", "no")
        self._opt("keep-open", "yes")
        self._opt("hr-seek", "yes")
        self._opt("volume", str(int(volume)))
        self._opt("sub-auto", "fuzzy")

        if lib.mpv_initialize(self._ctx) != 0:
            raise RuntimeError("mpv_initialize 失败")

        self._cmd("loadfile %s" % self._quote(media))

    # ---------- 内部 ----------
    @staticmethod
    def _quote(path):
        return '"' + path.replace("\\", "\\\\").replace('"', '\\"') + '"'

    def _opt(self, name, value):
        if self._lib.mpv_set_option_string(self._ctx, name.encode(), value.encode()) != 0:
            pass  # 未知选项不致命

    def _cmd(self, command):
        return self._lib.mpv_command_string(self._ctx, command.encode())

    def _get_double(self, name, default=0.0):
        buf = ctypes.c_double(0.0)
        r = self._lib.mpv_get_property(self._ctx, name.encode(), MPV_FORMAT_DOUBLE, ctypes.byref(buf))
        return buf.value if r == 0 else default

    def _get_flag(self, name, default=False):
        buf = ctypes.c_int(0)
        r = self._lib.mpv_get_property(self._ctx, name.encode(), MPV_FORMAT_FLAG, ctypes.byref(buf))
        return bool(buf.value) if r == 0 else default

    def _set(self, name, value):
        if isinstance(value, bool):
            v = ctypes.c_int(1 if value else 0)
            self._lib.mpv_set_property(self._ctx, name.encode(), MPV_FORMAT_FLAG, ctypes.byref(v))
        elif isinstance(value, (int, float)):
            v = ctypes.c_double(float(value))
            self._lib.mpv_set_property(self._ctx, name.encode(), MPV_FORMAT_DOUBLE, ctypes.byref(v))
        else:
            s = str(value).encode()
            buf = ctypes.c_char_p(s)
            self._lib.mpv_set_property(self._ctx, name.encode(), MPV_FORMAT_STRING, ctypes.byref(buf))

    # ---------- 公开 API ----------
    def play(self):
        self._set("pause", False)

    def pause(self):
        self._set("pause", True)

    def is_paused(self):
        return self._get_flag("pause", True)

    def set_speed(self, s):
        self._set("speed", float(s))

    def get_speed(self):
        return self._get_double("speed", 1.0)

    def seek(self, seconds, absolute=False):
        if absolute:
            self._cmd("seek %.3f absolute" % seconds)
        else:
            self._cmd("seek %.3f relative" % seconds)

    def get_position(self):
        return self._get_double("time-pos", 0.0)

    def get_duration(self):
        return self._get_double("duration", 0.0)

    def set_volume(self, v):
        self._set("volume", max(0.0, min(150.0, float(v))))

    def get_volume(self):
        return self._get_double("volume", 100.0)

    def is_idle(self):
        return self._get_flag("idle-active", False)

    def close(self):
        try:
            if self._ctx:
                self._lib.mpv_terminate_destroy(self._ctx)
        except Exception:
            pass
        finally:
            self._ctx = None
