# Melodex

Suno için aranjman planı, Style/Lyrics metni ve referans ses hazırlama stüdyosu.

## Yerel çalıştırma

Python 3.12 ile `python -m pip install -r requirements.txt`, ardından `python server.py`.
Adres: http://127.0.0.1:8765. Mikrofon internette HTTPS gerektirir.

## Yayın

Dockerfile ve railway.json yalnızca bu yeni Melodex servisi içindir. Bir süreç ve
bir replika kullanın: ses oturumları sunucunun belleğinde tutulur. Sesler ve geçici
referanslar 30 dakika hareketsizlikten sonra temizlenir; yeniden yayında oturumlar sıfırlanır.

`MELODEX_HOSTED=1`, `PORT` ve gerekirse `MELODEX_MAX_SESSIONS` ortam değişkenleri
kullanılır. Sağlık adresi `/api/health`.

Melodex bağımsız bir yardımcıdır; Suno hesabına otomatik bağlanmaz, şarkıyı Suno'da
oluşturmaz. Hazırlanan metinler Suno'ya kopyalanır, referans WAV ayrıca yüklenir.
Aranjman önerileri yerel kural tabanlı motorla hazırlanır.

MAİS Studio koruma talimatları için AGENTS.md dosyasına uyun. Hiçbir mevcut MAİS
Studio kaynağı bu proje için değiştirilmemelidir.
