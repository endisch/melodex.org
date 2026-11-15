# Melodex yayin hatti baslaticisi. Elle: yayinla.bat   Zamanlanmis: gizli.vbs (-Otomatik)
# Bu dosya yalnizca ASCII karakter icerir (Windows PowerShell 5.1 uyumu).
param([switch]$Otomatik, [string]$Etiket = '')
$ErrorActionPreference = 'Stop'
$here = Split-Path -Parent $MyInvocation.MyCommand.Path
$cfgPath = Join-Path $here 'yapilandirma.json'
if (-not (Test-Path $cfgPath)) {
  Write-Host 'Once kur-yayin-hatti.bat calistirilmali.'
  exit 2
}
$c = Get-Content $cfgPath -Raw | ConvertFrom-Json
$arguments = @('-X', 'utf8', (Join-Path $here 'yayinla.py'),
  '--calisma', $here, '--depo', $c.depo, '--git', $c.git, '--gh', $c.gh, '--py', $c.py,
  '--iscc', $c.iscc, '--ffmpeg', $c.ffmpeg, '--surum-klasoru', $c.surum)
if ($Otomatik) { $arguments += '--otomatik' }
if ($Etiket) { $arguments += @('--etiket', $Etiket) }

$ErrorActionPreference = 'Continue'
& $c.py @arguments
$code = $LASTEXITCODE

$bildirim = Join-Path $here 'bildirim.txt'
if ($Otomatik -and (Test-Path $bildirim)) {
  try {
    Add-Type -AssemblyName System.Windows.Forms
    Add-Type -AssemblyName System.Drawing
    $message = (Get-Content $bildirim -Raw -Encoding UTF8).Trim()
    $icon = New-Object System.Windows.Forms.NotifyIcon
    $icon.Icon = [System.Drawing.SystemIcons]::Information
    $icon.Visible = $true
    $icon.ShowBalloonTip(10000, 'Melodex', $message, 'Info')
    Start-Sleep -Seconds 12
    $icon.Dispose()
  } catch { }
  Remove-Item $bildirim -Force -ErrorAction SilentlyContinue
}
exit $code
