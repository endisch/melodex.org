"""Transparent starting-point recommendations for Suno controls."""

from __future__ import annotations


def recommend_sliders(has_audio: bool, preserve: str, creativity: str, rhythm_reference: bool = False) -> str:
    profiles = {
        "Talimatlara sadık": (5, 30, 85),
        "Dengeli": (20, 50, 75),
        "Deneysel": (50, 70, 55),
    }
    variety, weirdness, style = profiles.get(creativity, profiles["Dengeli"])
    lines = [
        f"Yaratıcı hedef: {creativity}",
        "Önerilen model: v6 (hesabınızda varsa).",
        f"Variety: %{variety} — ayrıntılı stil ve ekipman talimatlarını korumak için başlangıç değeri.",
        f"Weirdness: %{weirdness} — bu sürgü arayüzünüzde görünüyorsa kullanın.",
        f"Style Influence: %{style} — bu sürgü arayüzünüzde görünüyorsa kullanın.",
    ]
    if has_audio:
        if rhythm_reference:
            lines.append("Audio Influence: %80 — üretilen ritim referansındaki aksak ölçüyü güçlü biçimde izletmek için başlangıç değeri.")
            lines.append("Ölçü 4/4'e kayarsa Audio Influence değerini %90'a yükseltin.")
        else:
            audio = {"Melodiyi koru": 80, "Dengeli": 55, "Tarza öncelik ver": 30}.get(preserve, 55)
            lines.append(f"Audio Influence: %{audio} — yüklenen referans melodiyi ne kadar izlemek istediğinize göre başlangıç değeri.")
            lines.append("Melodi kaybolursa Audio Influence değerini 10 puan yükseltin; yeni tarz yeterince duyulmuyorsa 10 puan düşürün.")
    else:
        lines.append("Audio Influence: uygulanmaz; ses yüklenmediyse bu sürgü görünmez.")
    lines.append("Prompt fazla serbest yorumlanırsa Variety/Weirdness'ı 10 puan düşürün ve Style Influence'ı 10 puan yükseltin.")
    lines.append("Bu yüzdeler Suno'nun resmî optimum ayarları değildir; önerilen ilk denemedir. Her üretimde bir sürgüyü değiştirerek karşılaştırın.")
    return "\n".join(lines)
