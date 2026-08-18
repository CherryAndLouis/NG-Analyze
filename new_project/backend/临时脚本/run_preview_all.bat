@echo off
cd /d "%~dp0"
echo ============================================
echo Token Report Preview
echo ============================================
python token_report_all_in_one.py --local usage_stats_20260522_102445.xlsx usage_stats_20260522_102445.xlsx
echo ============================================
pause