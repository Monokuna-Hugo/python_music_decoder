@echo off
echo ========================================
echo FFmpeg 安装助手
echo ========================================
echo.

echo 正在检查系统环境...

REM 检查是否已安装FFmpeg
where ffmpeg >nul 2>&1
if %errorlevel% equ 0 (
    echo ✓ FFmpeg 已安装
    echo.
    ffmpeg -version
    echo.
    pause
    exit /b 0
)

echo ✗ FFmpeg 未安装或未添加到PATH
echo.

echo 请选择安装方式:
echo 1. 自动下载并安装FFmpeg (推荐)
echo 2. 手动安装FFmpeg
echo 3. 退出
set /p choice=请选择 [1-3]: 

if "%choice%"=="1" goto auto_install
if "%choice%"=="2" goto manual_install
if "%choice%"=="3" goto exit

echo 无效选择，请重新运行脚本
pause
exit /b 1

:auto_install
echo.
echo 正在自动安装FFmpeg...

REM 创建临时目录
set temp_dir=%temp%\ffmpeg_install
if not exist "%temp_dir%" mkdir "%temp_dir%"

REM 下载FFmpeg
powershell -Command "Invoke-WebRequest -Uri 'https://github.com/BtbN/FFmpeg-Builds/releases/download/latest/ffmpeg-master-latest-win64-gpl.zip' -OutFile '%temp_dir%\ffmpeg.zip'"

if not exist "%temp_dir%\ffmpeg.zip" (
    echo ✗ 下载失败，请检查网络连接
    pause
    exit /b 1
)

echo ✓ 下载完成，正在解压...

REM 解压文件
powershell -Command "Expand-Archive -Path '%temp_dir%\ffmpeg.zip' -DestinationPath '%temp_dir%' -Force"

REM 查找ffmpeg.exe
for /r "%temp_dir%" %%i in (ffmpeg.exe) do set ffmpeg_path=%%~dpi

if "%ffmpeg_path%"=="" (
    echo ✗ 解压失败，文件结构异常
    pause
    exit /b 1
)

echo ✓ 解压完成，正在安装到系统...

REM 复制到程序文件目录
set install_dir=C:\ffmpeg
if not exist "%install_dir%" mkdir "%install_dir%"
xcopy "%ffmpeg_path%*" "%install_dir%" /s /y >nul

REM 添加到用户PATH
setx PATH "%PATH%;%install_dir%\bin" /M

REM 清理临时文件
rmdir /s /q "%temp_dir%"

echo ✓ FFmpeg 安装完成！
echo.
echo 安装目录: %install_dir%
echo 已添加到系统PATH环境变量
echo.
echo 请重启命令行窗口使更改生效
echo.
ffmpeg -version
pause
exit /b 0

:manual_install
echo.
echo 手动安装说明:
echo 1. 访问 https://ffmpeg.org/download.html
echo 2. 下载Windows版本ffmpeg
echo 3. 解压到 C:\\ffmpeg 目录
echo 4. 将 C:\\ffmpeg\\bin 添加到系统PATH环境变量
echo 5. 重启命令行窗口
echo.
echo 完成后重新运行此脚本验证安装
echo.
pause
exit /b 0

:exit
echo 退出安装助手
pause
exit /b 0