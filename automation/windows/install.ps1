# 가치마 단축 명령(gachimabuild 등)을 어디서나 쓰게: 이 폴더를 사용자 PATH 에 추가
#   powershell -ExecutionPolicy Bypass -File automation\windows\install.ps1
$dir = $PSScriptRoot
$cur = [Environment]::GetEnvironmentVariable('Path', 'User')
if (($cur -split ';') -contains $dir) { Write-Host "이미 등록됨: $dir" }
else {
  [Environment]::SetEnvironmentVariable('Path', ($(if ($cur) { "$cur;" } else { '' }) + $dir), 'User')
  Write-Host "등록함: $dir"
}
Write-Host '새 터미널 창을 열면 gachimahelp 로 명령 목록을 볼 수 있습니다.'
