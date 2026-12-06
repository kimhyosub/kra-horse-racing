@echo off
rem 서버에 접속
chcp 65001 >nul
set F=
if exist C:\kra-data\sshkey\config set F=-F C:\kra-data\sshkey\config
ssh %F% gachima
