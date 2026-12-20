# 서버 /etc/gachima.env 의 캡처 토큰을 읽어 이 PC 사용자 환경변수에 넣는다 (값은 화면에 보이지 않음)
$cfg = 'C:\kra-data\sshkey\config'
$sshArgs = @()
if (Test-Path $cfg) { $sshArgs = @('-F', $cfg) }
$out = & ssh @sshArgs gachima "sudo grep '^GACHIMA_SHOT_TOKEN=' /etc/gachima.env | tail -1 | cut -d= -f2-"
$t = "$out".Trim().Trim('"')
if ($t.Length -lt 20) { Write-Host "토큰을 못 읽었습니다 (ssh 종료 코드 $LASTEXITCODE, 길이 $($t.Length))"; exit 1 }
[Environment]::SetEnvironmentVariable('GACHIMA_SHOT_TOKEN', $t, 'User')
Write-Host "저장했습니다 (길이 $($t.Length))"
