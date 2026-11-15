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

Arayüz yazı tipleri (Cormorant Garamond, Space Grotesk, JetBrains Mono; SIL Open Font
License) `ui/assets/fonts` altında paketlenir ve derleme sırasında ağdan font indirilmez.
Lisans metinleri aynı klasördedir. Yerel açılışın "melodex" harfleri
`windows/assets/letters` ve `letter-metrics.json` içindeki önceden çizilmiş görsellerdir.

Aynı adımları tek komutla çalıştırmak ve güncelleme bildirimini imzalamak için
`windows/build.ps1`, bulut derlemesi için `.github/workflows/windows-build.yml` kullanılır.
Bulut derlemesi imzasız kurulum dosyası üretir; anahtar CI'ya konmaz.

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

**2.0.0 anahtar yenilemesi.** 2.0.0 ile imza anahtarı çifti yenilendi; yeni doğrulama
anahtarı `windows/update-public-key.hex` içindedir. 1.x uygulamaları eski anahtarı ve
eski güncelleme adresini bildiği için 2.0.0'ı otomatik almaz; kullanıcılar kurulum
dosyasını sitenin indirme bağlantısından bir kez elle yüklemelidir. 2.0.0'dan sonraki
tüm güncellemeler yeni anahtarla otomatik gelir.

```powershell
& work/desktop-venv/Scripts/python.exe outputs/melodex/windows/release_manifest.py --key "$env:LOCALAPPDATA/MelodexPublisher/update-key.pem" --installer outputs/melodex-windows/Melodex-Setup-1.1.0-x64.exe --version 1.1.0 --output outputs/melodex/ui/updates/windows.json
```

İmzalı `ui/updates/windows.json` dosyasını özel uygulama deposunun `main` dalında
yayınla. Railway bu dalı otomatik yayınlar. Uygulama açılıştan 15 saniye sonra ve
altı saatte bir kontrol yapar; daha yeni sürümü arka planda indirir. HTTPS, sabit
yayın adresi, Ed25519 imzası, boyut ve SHA-256 doğrulanır. Başarısız doğrulamada mevcut
sürüm korunur. Doğrulanmış kurulum, kullanıcı uygulamayı normal biçimde kapattıktan
sonra çalıştırılır; yeniden başlatma veya kullanıcı verilerinin silinmesi istenmez.

## Tek tıkla yayın hattı (2.1.0)

Yeni sürüm artık elle derlenip yüklenmez. Sürüm numarası `melodex_windows.py`, `version.txt`,
`Melodex.iss` ve `server.py` içinde birlikte artırılır; sürüm notları `windows/surum-notlari.txt`
dosyasına yazılır (UTF-8; ilk satır başlık gibi okunur, en çok 1800 karakter) ve hepsi tek bir
sürüm kaydı olarak `main` dalına gönderilir. **Sürüm numarasını yalnızca yayınlanmaya hazır
kayıtta artır:** `main` dalındaki sürüm, `endisch/melodex-releases` içinde henüz yayınlanmamışsa
yayın hattı onu derleyip yayınlar. (Bu oturumun ağ politikası etiket göndermeyi engelliyor; bu yüzden
tetikleyici etiket değil sürüm numarasıdır. Yayın bitince hat `vX.Y.Z` etiketini kaynak depoya kendisi ekler.)

Yayıncının bilgisayarında `windows/yayin-hatti/` içindeki betikler `work\melodex-yayin\`
klasörüne kopyalanır (`yayinla.py` ile birlikte). Tek seferlik `kur-yayin-hatti.bat` GitHub CLI'yi
kurar, kullanıcı kendi hesabıyla giriş yapar, hattın kendi `endisch/melodex` kopyasını indirir ve ön kontrol
yapar. Sonra `yayinla.bat` (veya isteğe bağlı 30 dakikalık zamanlanmış görev) şunları yapar:

1. `main` dalındaki sürümün yayınlanıp yayınlanmadığına bakar; yayınlanmışsa ve besleme güncelse hiçbir şey yapmaz.
2. Dosyalardaki sürüm numaralarının birbiriyle uyuştuğunu, PC'deki imza anahtarının `update-public-key.hex` ile eşleştiğini doğrular.
3. Görselleri hazırlar, kök ve masaüstü testlerini çalıştırır, PyInstaller ve Inno Setup ile paketler, paketlenen uygulamanın `--self-test` çıktısını sınar.
4. Güncelleme bildirimini sürüm notlarıyla imzalar ve imzayı kendisi doğrular.
5. Kurulum dosyasını `endisch/melodex-releases` içinde taslak sürüm olarak yükler, boyut ve SHA-256'yı GitHub'daki dosyayla karşılaştırır, sonra yayınlar ve herkese açık bağlantıyı sınar.
6. İmzalı `ui/updates/windows.json` dosyasını `main` dalına gönderir (sürüm düşürmez); Railway yeniden yayınlar.
7. Canlı `https://www.melodex.org/updates/windows.json` yeni sürümü gösterene kadar bekler; `vX.Y.Z` etiketini ekler ve sonucu `DURUM.txt` ile `rapor.json` dosyalarına yazar.

Zamanlanmış çalışmada başarısız bir kayıt iki denemeden sonra bırakılır (yeni bir kayıt gelince sayaç sıfırlanır);
elle `yayinla.bat` her zaman yeniden dener. Durdurmak için `yayin-durdur.bat`.

**Güven modeli.** İmza anahtarı yalnızca yayıncının bilgisayarında kalır. Ancak `endisch/melodex`
`main` dalına yazabilen biri, sürüm numarasını artırarak o bilgisayarın kodu derleyip imzalamasını tetikleyebilir.
GitHub hesabını iki aşamalı doğrulamayla koru; şüphe halinde `yayin-durdur.bat` çalıştır.
GitHub Actions bu hesapta faturalandırma nedeniyle kapalıdır, bu yüzden yayın hattı Actions'a değil
bilgisayara dayanır.

**Uygulama içi güncelleme.** Güncelleme hazır olduğunda üstteki "Güncelleme hazır" düğmesi sürüm notlarıyla birlikte
"Şimdi yeniden başlat" / "Sonra" seçeneğini sunar. "Şimdi" seçilirse kurulum `/RELAUNCH=1` ile çalışır ve
Melodex kurulum bitince kendiliğinden açılır. "Sonra" seçilirse veya kullanıcı uygulamayı normal kapatırsa
kurulum sessizce yapılır ve Melodex yeniden açılmaz. Yeniden açılma 2.1.0 ve sonrası içindir; 2.0.0 uygulamaları
eski kurulum argümanlarını kullandığı için 2.1.0'a geçişte yeniden açılmaz.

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

## 2.0.0 yeni arayüz

Arayüz sıfırdan MAİS tasarım diliyle yazıldı: #090B0E zemin, #FF543B terracotta gradyan,
cam yüzeyler, tam yuvarlak butonlar ve belirgin gölgeler. Üç tema (Stüdyo, Akış, İmza) yalnızca
renk değiştirir; yerleşim aynıdır ve masaüstü kabuğunun tema denetimi bunu doğrular.
Web açılışı: siyah ekran, düşen su damlası, logo, site logonun altından açılır. Masaüstünde
aynı sırayı yerel açılış penceresi oynatır. Motor, API sözleşmesi ve masaüstü köprüsü
(`window.melodexDesktop`) değişmedi.
