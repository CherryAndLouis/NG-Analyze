@echo off
REM Token报告定时发送任务
REM 每天早上8:30运行
REM 从FTP下载Excel并发送报告

cd /d C:\Users\l18630\Desktop\lxy\Python\qoder\backend\临时脚本

echo ========================================
echo Token报告定时发送任务
echo ========================================
echo 时间: %date% %time%
echo.

REM 运行Python脚本下载并发送报告
python token_report_ftp_download.py

echo.
echo 任务完成: %date% %time%
echo ========================================

REM 记录日志
echo [%date% %time%] Token报告发送完成 >> token_schedule.log