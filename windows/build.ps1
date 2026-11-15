<# Melodex Windows derlemesi ve imzalı güncelleme bildirimi (yayıncının kendi bilgisayarında).
   Kullanım (proje kökünden):  powershell -ExecutionPolicy Bypass -File outputs/melodex/windows/build.ps1
   Özel imza anahtarı yalnızca %LOCALAPPDATA%\MelodexPublisher\update-key.pem konumunda durur; depoya, EXE'ye veya yayına eklenmez. #>
param(
  [string]$Python = 'work/desktop-venv/Scripts/python.exe',
  [string]$Iscc = 'work/inno/ISCC.exe',
  [string]$Source = 'outputs/melodex',
  [string]$Release = 'outputs/melodex-windows'
)
$ErrorActionPreference = 'Stop'
$key = Join-Path $env:LOCALAPPDATA 'MelodexPublisher/update-key.pem'
if (-not (Test-Path $key)) { throw "İmza anahtarı bulunamadı: $key" }
$version = (Select-String -Path "$Source/windows/melodex_windows.py" -Pattern "^VERSION = '([^']+)'").Matches[0].Groups[1].Value

& $Python "$Source/windows/prepare_assets.py"
& $Python -m unittest discover -s $Source -p 'test_*.py'
& $Python -m unittest discover -s "$Source/windows" -p 'test_desktop.py'
& $Python -m PyInstaller --noconfirm --distpath work/desktop-dist --workpath work/desktop-build "$Source/windows/Melodex.spec"
$appBuild = (Resolve-Path work/desktop-dist/Melodex).Path
New-Item -ItemType Directory -Force $Release | Out-Null
$releaseDir = (Resolve-Path $Release).Path
& $Iscc "/DAppBuild=$appBuild" "/DReleaseDir=$releaseDir" "$Source/windows/Melodex.iss"
if ($LASTEXITCODE -ne 0) { throw 'Inno Setup başarısız' }
& "work/desktop-dist/Melodex/Melodex.exe" --self-test work/test-report.json --data-dir work/test-data

$installer = Join-Path $releaseDir "Melodex-Setup-$version-x64.exe"
& $Python "$Source/windows/release_manifest.py" --key $key --installer $installer --version $version --output "$Source/ui/updates/windows.json"
Write-Host "Hazır: $installer"
Write-Host "Sıradaki: kurulum dosyasını endisch/melodex-releases deposunda v$version yayınına yükle, $Source/ui/updates/windows.json dosyasını depoya gönder."
