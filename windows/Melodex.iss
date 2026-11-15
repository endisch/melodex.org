#ifndef AppBuild
  #define AppBuild "..\..\..\..\work\desktop-dist\Melodex"
#endif
#ifndef ReleaseDir
  #define ReleaseDir "..\..\melodex-windows"
#endif
[Setup]
AppId={{A1502D25-15A7-4E72-A4B9-91E497F7E856}
AppName=Melodex
AppVersion=2.1.0
AppVerName=Melodex 2.1.0
AppPublisher=Melodex
AppPublisherURL=https://www.melodex.org
AppSupportURL=https://www.melodex.org
DefaultDirName={localappdata}\Programs\Melodex
DefaultGroupName=Melodex
DisableProgramGroupPage=yes
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
MinVersion=10.0.19041
OutputDir={#ReleaseDir}
OutputBaseFilename=Melodex-Setup-2.1.0-x64
SetupIconFile=assets\melodex.ico
UninstallDisplayIcon={app}\Melodex.exe
WizardStyle=modern dark includetitlebar
WizardSizePercent=125,120
WizardImageFile=assets\setup-side.png
WizardSmallImageFile=assets\setup-small.png
WizardImageStretch=yes
WizardImageBackColor=$000E0B09
WizardBackColor=$00140F0D
DisableWelcomePage=no
DisableReadyPage=yes
DisableDirPage=auto
AllowNoIcons=yes
Compression=lzma2/fast
SolidCompression=yes
LZMANumBlockThreads=1
LZMADictionarySize=8192
Uninstallable=yes
CloseApplications=yes
RestartApplications=no
SetupMutex=MelodexSetup1
VersionInfoVersion=2.1.0.0
VersionInfoProductName=Melodex
[Languages]
Name: "turkish"; MessagesFile: "compiler:Languages\Turkish.isl"
[Messages]
turkish.ClickNext=Devam etmek için Devam et, çıkmak için İptal seçeneğini kullan.
turkish.WelcomeLabel1=Şarkına yer aç
turkish.WelcomeLabel2=Melodex’i bilgisayarına kuralım.%n%nŞarkı fikirlerin, ses kayıtların ve Suno hazırlıkların için tek bir çalışma alanı.%n%nPython veya ayrı bir tarayıcı kurmana gerek yok. Aranjman ve ses analizi bilgisayarında çalışır.%n%nHazırsan devam edelim.
turkish.ButtonNext=Devam et >
turkish.ButtonInstall=Melodex’i kur
turkish.FinishedHeadingLabel=Stüdyon hazır
turkish.FinishedLabel=Melodex bilgisayarına kuruldu.%n%nBir fikir yaz, sesini ekle ve şarkının aranjmanını birlikte şekillendirelim.
[Tasks]
Name: "desktopicon"; Description: "Masaüstüne Melodex kısayolu ekle"; GroupDescription: "Nasıl ulaşmak istersin?"; Flags: checkedonce
[Files]
Source: "assets\setup-frames\setup-frame-*.bmp"; Flags: dontcopy
Source: "assets\melodex-logo.wav"; Flags: dontcopy
Source: "{#AppBuild}\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs
[Icons]
Name: "{group}\Melodex"; Filename: "{app}\Melodex.exe"; WorkingDir: "{app}"
Name: "{autodesktop}\Melodex"; Filename: "{app}\Melodex.exe"; WorkingDir: "{app}"; Tasks: desktopicon
[Run]
Filename: "{app}\Melodex.exe"; Description: "Melodex’i aç"; Flags: nowait postinstall skipifsilent
Filename: "{app}\Melodex.exe"; Flags: nowait; Check: RelaunchRequested
[Code]
function RelaunchRequested: Boolean;
begin
  Result := ExpandConstant('{param:RELAUNCH|0}') = '1';
end;

function SetTimer(hWnd: HWND; nIDEvent: UINT_PTR; uElapse: UINT; lpTimerFunc: NativeInt): UINT_PTR;
external 'SetTimer@user32.dll stdcall';
function KillTimer(hWnd: HWND; nIDEvent: UINT_PTR): Boolean;
external 'KillTimer@user32.dll stdcall';
function PlaySound(pszSound: String; hmod: NativeInt; fdwSound: DWORD): Boolean;
external 'PlaySoundW@winmm.dll stdcall';

var
  BrandTimer: UINT_PTR;
  BrandFrame: Integer;
  BrandTick: Integer;
  SoundEnabled: Boolean;
  SoundPlayed: Boolean;
  SoundButton: TNewButton;

procedure AnimateBrand(Arg1: HWND; Arg2: UINT; Arg3: UINT_PTR; Arg4: DWORD);
var FrameName: String;
begin
  BrandFrame := (BrandFrame + 1) mod 20;
  Inc(BrandTick);
  FrameName := IntToStr(BrandFrame);
  if BrandFrame < 10 then FrameName := '0' + FrameName;
  FrameName := ExpandConstant('{tmp}\setup-frame-') + FrameName + '.bmp';
  if FileExists(FrameName) then begin
    WizardForm.WizardBitmapImage.Bitmap.LoadFromFile(FrameName);
    WizardForm.WizardBitmapImage2.Bitmap.LoadFromFile(FrameName);
  end;
  if BrandTick < 22 then
    WizardForm.WelcomeLabel1.Caption := Copy('Şarkına yer aç', 1, BrandTick);
end;

procedure ToggleSound(Sender: TObject);
begin
  SoundEnabled := not SoundEnabled;
  if SoundEnabled then SoundButton.Caption := '♪' else SoundButton.Caption := '×';
end;

procedure InitializeWizard;
begin
  WizardForm.WelcomeLabel1.Font.Size := 24;
  WizardForm.WelcomeLabel1.Font.Style := [fsBold];
  WizardForm.WelcomeLabel2.Font.Size := 11;
  WizardForm.FinishedHeadingLabel.Font.Size := 23;
  WizardForm.FinishedHeadingLabel.Font.Style := [fsBold];
  SoundEnabled := True;
  SoundPlayed := False;
  if not WizardSilent then begin
    ExtractTemporaryFiles('{tmp}\setup-frame-*.bmp');
    ExtractTemporaryFile('melodex-logo.wav');
    SoundButton := TNewButton.Create(WizardForm);
    SoundButton.Parent := WizardForm;
    SoundButton.SetBounds(ScaleX(18), WizardForm.CancelButton.Top, ScaleX(34), WizardForm.CancelButton.Height);
    SoundButton.Caption := '♪';
    SoundButton.Hint := 'Kurulum sesini aç veya kapat';
    SoundButton.ShowHint := True;
    SoundButton.OnClick := @ToggleSound;
    BrandTimer := SetTimer(0, 0, 85, CreateCallback(@AnimateBrand));
  end;
end;

function NextButtonClick(CurPageID: Integer): Boolean;
begin
  Result := True;
  if (CurPageID = wpWelcome) and SoundEnabled and (not SoundPlayed) then begin
    PlaySound(ExpandConstant('{tmp}\melodex-logo.wav'), 0, $00020003);
    SoundPlayed := True;
  end;
end;

procedure DeinitializeSetup;
begin
  if BrandTimer <> 0 then KillTimer(0, BrandTimer);
end;
