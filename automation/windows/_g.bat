@echo off
rem 가치마 서버에서 g.sh 실행: call _g.bat <명령> [인자]
chcp 65001 >nul
set F=
if exist C:\kra-data\sshkey\config set F=-F C:\kra-data\sshkey\config
set SSH=ssh
where ssh >nul 2>nul || set SSH=%WINDIR%\System32\OpenSSH\ssh.exe
"%SSH%" %F% gachima "cd ~/kra-horse-racing && { [ -f automation/linux/g.sh ] || git pull -q --ff-only; } && bash automation/linux/g.sh %*"
