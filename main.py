"""VideoLite 主程序：极简 Windows 视频播放器（tkinter + mpv 内核）。"""

import json
import os
import subprocess
import sys
import tkinter as tk
from tkinter import filedialog

from libmpv import LibMPV, _find_libmpv

APP = "VideoLite"
CFG_DIR = os.path.join(os.environ.get("APPDATA", os.path.expanduser("~")), APP)
CFG_FILE = os.path.join(CFG_DIR, "progress.json")
BG = "#111111"
BAR_BG = "#1c1c1c"
FG = "#dddddd"
ACCENT = "#3b82f6"
SPEEDS = [0.5, 0.75, 1.0, 1.25, 1.5, 2.0]


def fmt(sec):
    try:
        sec = max(0, int(sec))
        return f"{sec // 60:02d}:{sec % 60:02d}"
    except Exception:
        return "00:00"


def load_progress():
    try:
        with open(CFG_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {}


def save_progress(path, pos):
    try:
        os.makedirs(CFG_DIR, exist_ok=True)
        data = load_progress()
        data[path] = pos
        # 只留最近 50 条
        if len(data) > 50:
            for k in list(data)[:-50]:
                data.pop(k, None)
        with open(CFG_FILE, "w", encoding="utf-8") as f:
            json.dump(data, f)
    except Exception:
        pass


def find_mpv():
    """找 libmpv-2.dll（程序目录优先，其次已知位置）。"""
    return _find_libmpv()


class Player:
    def __init__(self, root, media, mpv_exe):
        self.root = root
        self.media = media
        self.mpv_exe = mpv_exe
        self._closing = False
        self._speed = 1.0
        self._hold_timer = None
        self._bar_hide_job = None
        self._last_pos = 0

        root.title(os.path.basename(media))
        root.configure(bg=BG)
        root.geometry("960x600")
        root.minsize(480, 320)

        # 视频区
        self.video = tk.Frame(root, bg="#000000", highlightthickness=0)
        self.video.pack(side="top", fill="both", expand=True)

        # 控制条
        self.bar = tk.Frame(root, bg=BAR_BG, height=44)
        self.bar.pack(side="bottom", fill="x")
        self.bar.pack_propagate(False)

        self._build_bar()

        root.update_idletasks()
        root.update()
        wid = self.video.winfo_id()
        self.mpv = LibMPV(media, wid)

        # 恢复进度
        saved = load_progress().get(os.path.abspath(media), 0)
        if saved and saved > 5:
            try:
                self.mpv.seek(saved, absolute=True)
            except Exception:
                pass

        try:
            self.vol_scale.set(self.mpv.get_volume())
        except Exception:
            pass
        self._bind_keys()
        self._tick()

    # ---------- 界面 ----------
    def _build_bar(self):
        bar = self.bar

        self.btn_play = tk.Button(bar, text="▶", command=self.toggle_pause, bg=BAR_BG, fg=FG,
                                  activebackground=BAR_BG, activeforeground=FG, bd=0,
                                  font=("Segoe UI", 14), width=3, cursor="hand2")
        self.btn_play.pack(side="left", padx=(8, 4))

        self.time_lbl = tk.Label(bar, text="00:00 / 00:00", bg=BAR_BG, fg=FG,
                                 font=("Consolas", 10))
        self.time_lbl.pack(side="left", padx=(2, 8))

        # 进度条
        self.progress = tk.Canvas(bar, height=14, bg=BAR_BG, highlightthickness=0, cursor="hand2")
        self.progress.pack(side="left", fill="x", expand=True, padx=6)
        self.progress.bind("<Button-1>", self._on_seek_click)
        self.progress.bind("<B1-Motion>", self._on_seek_click)
        self._progress_bg = self.progress.create_rectangle(0, 5, 0, 9, fill="#444444", outline="")
        self._progress_fg = self.progress.create_rectangle(0, 5, 0, 9, fill=ACCENT, outline="")

        # 倍速
        self.speed_var = tk.StringVar(value="1.0x")
        self.speed_box = tk.OptionMenu(bar, self.speed_var, *[f"{s}x" for s in SPEEDS],
                                       command=self._on_speed)
        self.speed_box.configure(bg=BAR_BG, fg=FG, activebackground=BAR_BG, activeforeground=FG,
                                 bd=0, highlightthickness=0, font=("Segoe UI", 9), width=5)
        self.speed_box["menu"].configure(bg=BAR_BG, fg=FG)
        self.speed_box.pack(side="right", padx=4)

        # 音量：图标 + 滑块
        self.vol_lbl = tk.Label(bar, text="🔊", bg=BAR_BG, fg=FG, font=("Segoe UI", 11), width=2)
        self.vol_lbl.pack(side="right", padx=(4, 0))
        self.vol_scale = tk.Scale(bar, from_=0, to=130, orient="horizontal", showvalue=False,
                                  bg=BAR_BG, fg=FG, troughcolor="#3a3a3a", highlightthickness=0,
                                  bd=0, sliderrelief="flat", length=90, command=self._on_volume,
                                  activebackground=ACCENT)
        self.vol_scale.set(100)
        self.vol_scale.pack(side="right", padx=(0, 4))

        self.btn_audio = tk.Button(bar, text="提取音频", command=self.extract_audio, bg=BAR_BG, fg=FG,
                                   activebackground=BAR_BG, activeforeground=FG, bd=0,
                                   font=("Microsoft YaHei UI", 9), cursor="hand2")
        self.btn_audio.pack(side="right", padx=4)

        self.btn_full = tk.Button(bar, text="⛶", command=self.toggle_fullscreen, bg=BAR_BG, fg=FG,
                                  activebackground=BAR_BG, activeforeground=FG, bd=0,
                                  font=("Segoe UI", 13), width=3, cursor="hand2")
        self.btn_full.pack(side="right", padx=4)

        self._fullscreen = False

    def _on_seek_click(self, event):
        try:
            w = max(1, self.progress.winfo_width())
            dur = self.mpv.get_duration()
            if dur > 0:
                self.mpv.seek(dur * (event.x / w), absolute=True)
        except Exception:
            pass

    def _on_speed(self, value):
        try:
            s = float(str(value).replace("x", ""))
            self._speed = s
            self.mpv.set_speed(s)
        except Exception:
            pass

    def _on_volume(self, value):
        try:
            v = float(value)
            self.mpv.set_volume(v)
            if v <= 0:
                self.vol_lbl.configure(text="🔇")
            elif v < 50:
                self.vol_lbl.configure(text="🔉")
            else:
                self.vol_lbl.configure(text="🔊")
        except Exception:
            pass

    # ---------- 按键 ----------
    def _bind_keys(self):
        r = self.root
        r.bind("<space>", lambda e: self.toggle_pause())
        r.bind("q", lambda e: self.seek_rel(-5))
        r.bind("<KeyPress-e>", self.on_e_down)
        r.bind("<KeyRelease-e>", self.on_e_up)
        r.bind("<Left>", lambda e: self.seek_rel(-10))
        r.bind("<Right>", lambda e: self.seek_rel(10))
        r.bind("<Up>", lambda e: self.change_volume(5))
        r.bind("<Down>", lambda e: self.change_volume(-5))
        r.bind("f", lambda e: self.toggle_fullscreen())
        r.bind("F", lambda e: self.toggle_fullscreen())
        r.bind("<Escape>", lambda e: self.exit_fullscreen())
        r.bind("<MouseWheel>", self.on_wheel)
        r.bind("<Button-4>", self.on_wheel)
        r.bind("<Button-5>", self.on_wheel)
        r.protocol("WM_DELETE_WINDOW", self.on_close)

    def on_e_down(self, event=None):
        if self._hold_timer:
            return
        self._hold_timer = self.root.after(400, self._speed_hold_start)

    def _speed_hold_start(self):
        try:
            self.mpv.set_speed(3.0)
            self.btn_play.configure(text="▶▶")
        except Exception:
            pass

    def on_e_up(self, event=None):
        released_before_hold = self._hold_timer is not None
        if self._hold_timer:
            self.root.after_cancel(self._hold_timer)
            self._hold_timer = None
        try:
            if released_before_hold:
                # 没到长按阈值：普通快进
                self.mpv.seek(5)
            else:
                self.mpv.set_speed(self._speed)
                self.btn_play.configure(text="❚❚" if not self.mpv.is_paused() else "▶")
        except Exception:
            pass

    def on_wheel(self, event):
        if getattr(event, "num", None) == 4:
            self.change_volume(5)
        elif getattr(event, "num", None) == 5:
            self.change_volume(-5)
        else:
            self.change_volume(5 if event.delta > 0 else -5)

    # ---------- 操作 ----------
    def toggle_pause(self):
        try:
            if self.mpv.is_paused():
                self.mpv.play()
                self.btn_play.configure(text="❚❚")
            else:
                self.mpv.pause()
                self.btn_play.configure(text="▶")
        except Exception:
            pass

    def seek_rel(self, sec):
        try:
            self.mpv.seek(sec)
            self.btn_play.configure(relief="flat")
        except Exception:
            pass

    def change_volume(self, delta):
        try:
            v = self.mpv.get_volume() + delta
            self.mpv.set_volume(v)
            self.vol_scale.set(max(0, min(130, v)))
        except Exception:
            pass

    def toggle_fullscreen(self):
        self._fullscreen = not self._fullscreen
        self.root.attributes("-fullscreen", self._fullscreen)

    def exit_fullscreen(self):
        if self._fullscreen:
            self._fullscreen = False
            self.root.attributes("-fullscreen", False)

    def extract_audio(self):
        """用 ffmpeg 把当前视频的音轨抽成 mp3，放在同目录。"""
        src = os.path.abspath(self.media)
        base = os.path.splitext(src)[0] + ".mp3"
        ff = self._find_ffmpeg()
        if not ff:
            self._toast("找不到 ffmpeg，无法提取音频")
            return
        try:
            subprocess.Popen(
                [ff, "-y", "-i", src, "-vn", "-acodec", "libmp3lame", "-b:a", "192k", base],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                creationflags=subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0,
            )
            self._toast("开始提取：" + os.path.basename(base))
        except Exception as e:
            self._toast("提取失败：" + str(e)[:60])

    @staticmethod
    def _find_ffmpeg():
        import shutil

        here = os.path.dirname(os.path.abspath(sys.argv[0]))
        candidates = [os.path.join(here, "ffmpeg.exe")]
        if getattr(sys, "frozen", False):
            base = getattr(sys, "_MEIPASS", here)
            candidates.insert(0, os.path.join(base, "ffmpeg.exe"))
        candidates.append(shutil.which("ffmpeg"))
        # 用之前脚本里的 ffmpeg
        candidates.append(r"C:\Users\36206\.dsh\tools\ffmpeg\bin\ffmpeg.exe")
        for c in candidates:
            if c and os.path.isfile(c):
                return c
        return None

    def _toast(self, text):
        if hasattr(self, "_toast_lbl") and self._toast_lbl.winfo_exists():
            self._toast_lbl.destroy()
        self._toast_lbl = tk.Label(self.video, text=text, bg="#222222", fg="#ffffff",
                                   font=("Microsoft YaHei UI", 10), padx=12, pady=6)
        self._toast_lbl.place(relx=0.5, y=16, anchor="n")
        self.root.after(2500, lambda: self._toast_lbl.destroy() if self._toast_lbl.winfo_exists() else None)

    # ---------- 心跳 ----------
    def _tick(self):
        if self._closing:
            return
        try:
            pos = self.mpv.get_position()
            dur = self.mpv.get_duration()
            self._last_pos = pos
            self.time_lbl.configure(text=f"{fmt(pos)} / {fmt(dur)}")
            w = max(1, self.progress.winfo_width())
            if dur > 0:
                frac = min(1.0, max(0.0, pos / dur))
                self.progress.coords(self._progress_fg, 0, 5, int(w * frac), 9)
            if dur <= 0:
                # 还没读到时长，初始化底条
                self.progress.coords(self._progress_bg, 0, 5, w, 9)
        except Exception:
            pass
        self.root.after(300, self._tick)

    def on_close(self):
        self._closing = True
        try:
            save_progress(os.path.abspath(self.media), self._last_pos)
        except Exception:
            pass
        try:
            self.mpv.close()
        except Exception:
            pass
        self.root.destroy()


def main():
    if len(sys.argv) < 2:
        # 无参数：弹文件选择
        tmp = tk.Tk()
        tmp.withdraw()
        media = filedialog.askopenfilename(
            title="选择视频",
            filetypes=[("视频", "*.mp4 *.mkv *.avi *.mov *.webm *.flv *.wmv *.ts *.m2ts"),
                       ("所有文件", "*.*")],
        )
        tmp.destroy()
        if not media:
            return
    else:
        media = sys.argv[1]
        if not os.path.isfile(media):
            print("文件不存在：", media)
            return

    try:
        mpv_exe = find_mpv()
    except FileNotFoundError as e:
        print(e)
        input("按回车退出...")
        return

    root = tk.Tk()
    Player(root, media, mpv_exe)
    root.mainloop()


if __name__ == "__main__":
    main()
