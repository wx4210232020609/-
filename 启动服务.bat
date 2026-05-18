@echo off
title 大西瓜美食记 - 服务器
cd /d "%~dp0"
echo ================================
echo   大西瓜美食记 - 后端服务启动
echo ================================
echo.
echo 启动中，请勿关闭此窗口...
echo 公网地址将显示在下方
echo.
python start_all.py
pause
