@echo off
rem 서버에 새 코드 반영 (기본 --all). 예: gachimabuild   /   gachimabuild --test
chcp 65001 >nul
set F=
if exist C:\kra-data\sshkey\config set F=-F C:\kra-data\sshkey\config
set SSH=ssh
where ssh >nul 2>nul || set SSH=%WINDIR%\System32\OpenSSH\ssh.exe
set A=%*
if "%A%"=="" set A=--all
"%SSH%" %F% gachima "bash ~/kra-horse-racing/automation/linux/deploy.sh %A%"
