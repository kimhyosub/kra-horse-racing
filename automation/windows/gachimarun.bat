@echo off
rem 서버 저장소 폴더에서 명령 실행. 예: gachimarun python3 kra-analysis/check_conv.py /srv/kra-data/web
call "%~dp0_g.bat" run %*
