# MinPlay

**极简 Windows 视频播放器。** 解压即用，不装 Python，不买解码器扩展。

> 本项目由一个 **DeepSeek v4.1 Flash** 模型编写，人类负责出需求、审查与验收。
> 完全开源，随意使用、修改、再分发。

## 它解决什么

- **系统播放器只有声没画面**（缺 HEVC/AV1 解码扩展，微软还收费）
- **第三方播放器卡**（夸克、腾讯视频这类是网页壳，软解慢）
- **想要极简**：不要广告、不要推送、不要更新器、不要会员

## 特点

| 特性 | 说明 |
|---|---|
| 轻 | 压缩包 28.5 MB，解压后约 80 MB（其中 37 MB 是播放内核） |
| 快 | 启动 1-2 秒，原生硬解，不占 CPU |
| 全兼容 | libmpv 内核：HEVC / AV1 / 10bit / HDR 全都能播 |
| 干净 | 无广告、无联网、无数据收集 |
| 便携 | 解压到任何目录、U 盘都能跑，不写注册表（除非你手动设默认） |

## 下载

去 [Releases](../../releases) 下载 `MinPlay-portable.zip`：

```
1. 解压整个文件夹（别只拖 exe 出来）
2. 双击 MinPlay.exe
3. 选视频，或把视频拖到 exe 上
```

## 按键

| 键 | 作用 |
|---|---|
| `空格` | 播放 / 暂停 |
| `q` | 快退 5 秒 |
| `e` | 快进 5 秒 |
| **长按 `e`** | 3 倍速快放（松开恢复） |
| `←` / `→` | 快退 / 快进 10 秒 |
| `↑` / `↓` | 音量 ±5（也可拖右下角音量条） |
| `滚轮` | 音量 |
| `F` | 全屏 |
| `Esc` | 退出全屏 |
| 点进度条 | 跳转 |

## 其他功能

- 倍速：0.5 ~ 2 倍
- 字幕：自动加载同名字幕（.srt / .ass）
- 进度记忆：关掉再开，从上次位置继续
- 提取音频：点控制栏按钮，同目录生成 .mp3（需要 ffmpeg）

## 从源码运行

```bash
# 需要 Python 3.10+ 和 libmpv-2.dll
pip install pillow   # 只用于生成图标
python main.py 某个视频.mp4
```

`libmpv.py` 是一个 ctypes 封装，会按顺序找 `libmpv-2.dll`：

```
程序目录 → mpv 子目录 → 系统已知位置
```

**libmpv-2.dll 需要你自己获取**（本项目不附带，原因见下）。可以从 [mpv 官方构建](https://github.com/shinchiro/mpv-winbuild-cmake/releases) 下载，或从已安装的 mpv 中复制。

## 自己打包成便携版

```bash
# 1. 准备一个完整的 Python 运行时（带 tkinter）
# 2. 把它和 main.py / libmpv.py / libmpv-2.dll / MinPlay.exe 放同一目录
# 3. build.bat 里有 PyInstaller 打包方式（需要装 pyinstaller）
```

## 许可证

- **本仓库的代码**（main.py、libmpv.py、Launcher.cs）：MIT License，见 [LICENSE](LICENSE)
- **libmpv / mpv**：GPLv2+，见 [mpv 项目](https://github.com/mpv-player/mpv)。本项目**不附带** libmpv-2.dll，请自行获取并遵守其许可证
- **图标**：本项目自绘

## 已知限制

- Windows 10/11 不允许程序自动成为默认播放器（微软 UserChoice 保护），需要手动在系统设置里选一次
- 只支持 Windows（Linux/macOS 需要用不同的窗口嵌入方式）
- 没有播放列表、截图、弹幕等功能——这不是一个功能齐全的播放器，是一个"够用就停"的播放器
