# Melodex Windows geliştirme ve yayın

Windows uygulaması aynı bağımsız Melodex motorlarını, paketlenmiş Python 3.12'yi ve
Qt WebEngine'i kullanır. Kullanıcının Python, Edge/WebView2 veya ek codec kurması gerekmez.
Sunucu yalnızca `127.0.0.1` üzerinde rastgele bir portta açılır. Her açılışta üretilen
anahtar yalnızca gömülü Chromium isteğine eklenir; anahtarsız erişim reddedilir.
Uygulama içinden dış kaynaklar yüklenmez; ses işleme yereldir.

`project_store.py` sürümlü ZIP proje biçimini uygular. Yalnızca tanımlı üç dosya
okunur; arşiv yolları diske açılmaz. Proje yazımı geçici dosya ve atomik değiştirme
ile yapılır. Program dosyaları, kullanıcı verileri ve yayıncı anahtarı ayrı tutulur.

## Derleme

Bu çalışma alanında araçlar `work/desktop-venv` ve `work/inno` altındadır.
`requirements-lock.txt` tam derleme bağımlılıklarını kaydeder. Komutları proje kökünden çalıştır:

```powershell
& work/desktop-venv/Scripts/python.exe outputs/melodex/windows/prepare_assets.py
& work/desktop-venv/Scripts/python.exe -m PyInstaller --noconfirm --distpath work/desktop-dist --workpath work/desktop-build outputs/melodex/windows/Melodex.spec
$appBuild=(Resolve-Path work/desktop-dist/Melodex).Path
$releaseDir=Join-Path (Get-Location) 'outputs/melodex-windows'
& work/inno/ISCC.exe ('/DAppBuild='+$appBuild) ('/DReleaseDir='+$releaseDir) outputs/melodex/windows/Melodex.iss
```

FFmpeg'in LGPL shared dağıtımı `windows/ffmpeg` altında bulunmalıdır. Bu sürüm
BtbN n8.1, 2026-10-25 derlemesidir. Varsayılan imageio GPL uygulaması alınmaz.
Qt'nin Windows ICU API'si, geliştirici bilgisayarındaki Poppler DLL'iyle gölgelenmemelidir;
spec dosyasındaki filtre bu çakışmayı engeller. Windows yayıncı sertifikası ayrıca
sağlanırsa EXE ve Setup için Authenticode imzası yayın aşamasında eklenebilir.

Envato JUST Sans font dosyaları EXE içine eklenmez. Marka için oluşturulan sabit
vektör ve raster tasarımlar kullanılır. Fonta ihtiyaç duyan tasarım üretimi için
geliştiricinin kendi lisanslı font kopyası gerekir. Web fontlarının kullanımı ayrı
web ürünü kapsamındadır. EXE'deki metinler paketlenmiş açık lisanslı fontlarla çalışır.

## Doğrulama

```powershell
& work/desktop-venv/Scripts/python.exe -m unittest discover -s outputs/melodex/windows -p test_desktop.py
& work/desktop-dist/Melodex/Melodex.exe --self-test work/test-report.json --data-dir work/test-data
```

Paketlenmiş test gerçek UI'yi, 293 tarzı, motorları, WebM/FFmpeg çözmeyi, WAV
oluşturmayı ve sesli proje kaydetme/açma akışını çalıştırır. Test sırasında güncelleme
ve mikrofon kullanımı otomatik başlatılmaz. Gerçek mikrofonun donanım kaydı ayrıca
kullanıcı izniyle sınanmalıdır.

## Güncelleme yayınlama

Sürümü `melodex_windows.py`, `version.txt` ve `Melodex.iss` içinde birlikte artır.
Derle, test et ve yeni kurulum dosyasını `endisch/melodex-releases` deposunda aynı
sürüm etiketli yayına yükle. Ana uygulama deposu `endisch/melodex` özel kalır.

Güncelleme imzalama anahtarı yalnızca bu bilgisayarda
`%LOCALAPPDATA%\MelodexPublisher\update-key.pem` konumundadır. Anahtarın erişimi
kullanıcı ve SYSTEM ile sınırlandırılmıştır. Anahtarı depoya, EXE'ye veya yayına ekleme.
Mevcut kullanıcıların doğrulama anahtarını değiştirmek için ayrıca geçiş gerekir;
her derlemede yeni bir imzalama anahtarı oluşturma.

```powershell
& work/desktop-venv/Scripts/python.exe outputs/melodex/windows/release_manifest.py --key "$env:LOCALAPPDATA/MelodexPublisher/update-key.pem" --installer outputs/melodex-windows/Melodex-Setup-1.1.0-x64.exe --version 1.1.0 --output outputs/melodex/ui/updates/windows.json
```

İmzalı `ui/updates/windows.json` dosyasını özel uygulama deposunun `main` dalında
yayınla. Railway bu dalı otomatik yayınlar. Uygulama açılıştan 15 saniye sonra ve
altı saatte bir kontrol yapar; daha yeni sürümü arka planda indirir. HTTPS, sabit
yayın adresi, Ed25519 imzası, boyut ve SHA-256 doğrulanır. Başarısız doğrulamada mevcut
sürüm korunur. Doğrulanmış kurulum, kullanıcı uygulamayı normal biçimde kapattıktan
sonra çalıştırılır; yeniden başlatma veya kullanıcı verilerinin silinmesi istenmez.

## Korunan kaynaklar

MAİS Studio, `endisch/thendisch-muzik`, korunan Railway projesi, bağlı Postgres ve
özgün F: dosyaları bu yayın akışının dışındadır. Üst dizindeki AGENTS.md talimatları geçerlidir.

## Bütünleşik pencere

`window_chrome.py`, Windows başlık çubuğunu kaldıran ortak üst menüyü oluşturur.
Tema rengi ve animasyon durumu masaüstü köprüsünden okunur. Tema değişikliği web
çalışma alanını yeniden oluşturmaz. Kenar boyutlandırması Windows hit testleriyle,
taşıma Qt sistem taşıma işleviyle yapılır. Üstte Güncellemeler denetimi ve
indirme yüzdesi görünür. Test verisi dizinleri mutlak yola dönüştürülür.

## 1.1.0 kullanım geliştirmeleri

Tarz araması tüm 293 seçeneği kapsar. 16 hızlı seçimden biri Fikre göre seçeneğidir.
`music_direction.py`, seçilen türe uygun müzikal varsayımları ve otomatik tempoyu
çözer; `arrangement_styles.py` farklı türler için bölüm akışlarını hazırlar.
Sürgüler `slider_plan` içinde sayısal kontroller olarak döner; eski `sliders`
metin alanı uyumluluk için korunur. Masaüstü köprüsü ayar planını proje dosyasına
kaydeder. Sürgüler Suno hesabına API ile uygulanmaz; kullanıcı değerleri kopyalar.
Kalite denetimi: `python -m unittest test_prompt_quality test_server`.
