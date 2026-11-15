# Melodex yayin hatti tek seferlik kurulum. Bu dosya yalnizca ASCII karakter icerir.
$ErrorActionPreference = 'Stop'
$here = Split-Path -Parent $MyInvocation.MyCommand.Path
$work = Split-Path -Parent $here
$root = Split-Path -Parent $work

function Fail($text) {
  Write-Host ''
  Write-Host "HATA: $text" -ForegroundColor Red
  exit 1
}
function Quiet($exe, $argList) {
  $old = $ErrorActionPreference
  $ErrorActionPreference = 'Continue'
  & $exe @argList *> $null
  $code = $LASTEXITCODE
  $ErrorActionPreference = $old
  return $code
}
function Loud($exe, $argList) {
  # Gorunur calisir (cikti pencerede akar); donus degeri yalnizca cikis kodudur.
  $process = Start-Process -FilePath $exe -ArgumentList $argList -NoNewWindow -Wait -PassThru
  return [int]$process.ExitCode
}
function Find-Tool($name, $candidates) {
  $found = Get-Command $name -CommandType Application -ErrorAction SilentlyContinue | Select-Object -First 1
  if ($found) { return $found.Source }
  foreach ($candidate in $candidates) { if (Test-Path $candidate) { return $candidate } }
  return $null
}

Write-Host '== Melodex yayin hatti kurulumu =='
Write-Host ''

$py = Join-Path $work 'desktop-venv\Scripts\python.exe'
$iscc = Join-Path $work 'inno\ISCC.exe'
$ffmpeg = Join-Path $root 'outputs\melodex\windows\ffmpeg'
$surum = Join-Path $root 'outputs\melodex-windows'
foreach ($item in @(@('Python (desktop-venv)', $py), @('Inno Setup', $iscc), @('FFmpeg klasoru', $ffmpeg), @('yayinla.py', (Join-Path $here 'yayinla.py')))) {
  if (-not (Test-Path $item[1])) { Fail ("{0} bulunamadi: {1}" -f $item[0], $item[1]) }
}
if ($here -match '\s') { Fail "Klasor yolunda bosluk var: $here" }
New-Item -ItemType Directory -Force $surum | Out-Null

$git = Find-Tool 'git' @('C:\Program Files\Git\cmd\git.exe', 'C:\Program Files (x86)\Git\cmd\git.exe')
if (-not $git) { Fail 'Git bulunamadi. https://git-scm.com adresinden kurup tekrar calistir.' }

$ghCandidates = @('C:\Program Files\GitHub CLI\gh.exe', (Join-Path $env:LOCALAPPDATA 'Programs\GitHub CLI\gh.exe'))
$gh = Find-Tool 'gh' $ghCandidates
if (-not $gh) {
  Write-Host '1/5  GitHub CLI kuruluyor (Windows izin penceresi cikabilir)...'
  $winget = Get-Command winget -CommandType Application -ErrorAction SilentlyContinue | Select-Object -First 1
  if (-not $winget) { Fail 'winget yok. https://cli.github.com adresinden GitHub CLI kurup bu dosyayi tekrar calistir.' }
  [void](Loud $winget.Source @('install', '--id', 'GitHub.cli', '-e', '--accept-source-agreements', '--accept-package-agreements'))
  $gh = Find-Tool 'gh' $ghCandidates
  if (-not $gh) { Fail 'GitHub CLI kurulamadi. https://cli.github.com adresinden elle kurup tekrar calistir.' }
} else {
  Write-Host '1/5  GitHub CLI hazir.'
}

if ((Quiet $gh @('auth', 'status')) -ne 0) {
  Write-Host '2/5  GitHub girisi: tarayici acilacak, kodu girip kendi hesabinla onayla (sifreni bu pencereye yazma).'
  if ((Loud $gh @('auth', 'login', '--hostname', 'github.com', '--git-protocol', 'https', '--web')) -ne 0) { Fail 'GitHub girisi tamamlanamadi.' }
} else {
  Write-Host '2/5  GitHub girisi zaten var.'
}
[void](Quiet $gh @('auth', 'setup-git'))

$depo = Join-Path $here 'depo'
$marker = Join-Path $depo '.git\melodex-yayin-depo'
if (-not (Test-Path (Join-Path $depo '.git'))) {
  Write-Host '3/5  Yayin hattinin kendi kopyasi indiriliyor (endisch/melodex)...'
  if ((Loud $gh @('repo', 'clone', 'endisch/melodex', $depo)) -ne 0) { Fail 'Depo indirilemedi; GitHub hesabinin endisch/melodex deposuna erisimi olmali.' }
  Set-Content -Path $marker -Value 'Bu klasor yayin hattina aittir; icindeki degisiklikler silinebilir.' -Encoding ASCII
  [void](Quiet $git @('-C', $depo, 'config', 'core.autocrlf', 'false'))
} elseif (-not (Test-Path $marker)) {
  Fail "$depo klasoru yayin hattinin kopyasi degil. Klasoru elle sil ve tekrar calistir."
} else {
  Write-Host '3/5  Yayin hattinin kopyasi hazir.'
}

$config = [ordered]@{ py = $py; iscc = $iscc; ffmpeg = $ffmpeg; surum = $surum; git = $git; gh = $gh; depo = $depo }
$config | ConvertTo-Json | Set-Content -Path (Join-Path $here 'yapilandirma.json') -Encoding ASCII

Write-Host '4/5  On kontrol: araclar, imza anahtari, GitHub yetkisi...'
$check = @('-X', 'utf8', (Join-Path $here 'yayinla.py'), '--calisma', $here, '--depo', $depo, '--git', $git, '--gh', $gh,
  '--py', $py, '--iscc', $iscc, '--ffmpeg', $ffmpeg, '--surum-klasoru', $surum, '--kontrol')
if ((Loud $py $check) -ne 0) { Fail 'On kontrol basarisiz. Yukaridaki SORUN satirlarini duzeltip tekrar calistir.' }

Write-Host ''
Write-Host '5/5  Otomatik kontrol (istege bagli)'
Write-Host '     Bilgisayar acik ve oturumun aciksa 30 dakikada bir yeni surum etiketi aranir;'
Write-Host '     bulunursa Melodex derlenir, imzalanir ve yayinlanir. Kapatmak icin yayin-durdur.bat.'
$answer = Read-Host '     Acilsin mi? (E/H)'
if ($answer -match '^[EeYy]') {
  $vbs = Join-Path $here 'gizli.vbs'
  $taskCommand = "wscript.exe //B //Nologo $vbs"
  if ((Quiet 'schtasks.exe' @('/Create', '/TN', 'Melodex Yayin Hatti', '/TR', $taskCommand, '/SC', 'MINUTE', '/MO', '30', '/F')) -eq 0) {
    Write-Host '     Otomatik kontrol acildi.'
  } else {
    Write-Host '     Zamanlanmis gorev olusturulamadi; yayinla.bat ile elle yayinlayabilirsin.'
  }
} else {
  Write-Host '     Otomatik kontrol acilmadi. Yayinlamak icin yayinla.bat cift tiklanir.'
}
Write-Host ''
Write-Host 'Kurulum tamam.'
