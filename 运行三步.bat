@echo off
chcp 65001 >nul
cd /d "%~dp0"
echo ===== 第1步：抽帧（若已有切片可跳过）=====
echo python scripts/01_extract_frames.py "你的视频路径.mp4"
echo.
echo ===== 第2步：观察层（先试跑30帧）=====
python scripts/02_observation_v3.py --limit 30
if errorlevel 1 pause & exit /b 1
echo.
echo ===== 第3步：规则编码 =====
python scripts/03_rule_encode.py
if errorlevel 1 pause & exit /b 1
echo.
echo ===== 完成。全量跑请去掉 --limit 30 =====
echo 对比 gold: python scripts/04_compare_gold.py --gold results/3014/gold.csv
pause
