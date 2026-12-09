@echo off
rem VideoLite 打包脚本：生成单文件 exe
setlocal
cd /d "%~dp0"

set "PY=C:\Users\36206\.dsh\bili-duty\.venv\Scripts\python.exe"
set "SRC=%~dp0src"

echo [1/3] 检查 PyInstaller...
"%PY%" -m PyInstaller --version >nul 2>&1
if errorlevel 1 (
    echo    未安装，开始安装...
    "%PY%" -m pip install -i https://mirrors.aliyun.com/pypi/simple/ pyinstaller --no-input
    if errorlevel 1 (
        echo    安装失败，用清华源重试...
        "%PY%" -m pip install -i https://pypi.tuna.tsinghua.edu.cn/simple pyinstaller --no-input
    )
)

echo [2/3] 开始打包（约 1-3 分钟）...
"%PY%" -m PyInstaller ^
  --noconfirm --clean --onefile --noconsole ^
  --name VideoLite ^
  --add-binary "%SRC%\libmpv-2.dll;." ^
  --distpath "%~dp0dist" ^
  --workpath "%~dp0build" ^
  --specpath "%~dp0build" ^
  "%SRC%\main.py"

if errorlevel 1 (
    echo 打包失败。
    exit /b 1
)

echo [3/3] 完成：dist\VideoLite.exe
echo 把 dist\VideoLite.exe 放到任何地方双击即可（dll 已打进 exe）。
