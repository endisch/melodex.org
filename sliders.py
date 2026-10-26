"""Editable starting points for Suno's creative controls."""
from __future__ import annotations

PROFILES = {
    'Talimatlara sadık': {'variety': 0, 'weirdness': 25, 'style_influence': 85},
    'Dengeli': {'variety': 20, 'weirdness': 50, 'style_influence': 75},
    'Deneysel': {'variety': 55, 'weirdness': 70, 'style_influence': 55},
}

def recommend_slider_plan(has_audio, preserve='Dengeli', creativity='Dengeli', rhythm_reference=False):
    selected = creativity if creativity in PROFILES else 'Dengeli'
    audio = 80 if rhythm_reference else {'Melodiyi koru': 80, 'Dengeli': 55, 'Tarza öncelik ver': 30}.get(preserve, 55)
    definitions = [
        ('variety', 'Çeşitlilik', 'Variety', 'Düşük değer yazdığın stil tarifini korur. Yükselttikçe Suno daha fazla farklılık dener.'),
        ('weirdness', 'Deneysellik', 'Weirdness', 'Daha güvenli bir yorumdan alışılmadık sonuçlara geçişi ayarlar. Suno’da bu alan görünüyorsa kullan.'),
        ('style_influence', 'Stile bağlılık', 'Style Influence', 'Tarz ve prodüksiyon tarifine ne kadar bağlı kalınacağını ayarlar. Suno’da bu alan görünüyorsa kullan.'),
        ('audio_influence', 'Referansa bağlılık', 'Audio Influence', 'Eklediğin melodi veya ritim referansına bağlılığı ayarlar.' if has_audio else 'Bir ses veya ritim referansı eklediğinde kullanılabilir.'),
    ]
    values = {**PROFILES[selected], 'audio_influence': audio}
    return {'preset': selected,
            'controls': [dict(id=k, label=label, suno_name=name, description=description,
                              value=values[k], recommended=values[k], min=0, max=100,
                              enabled=k != 'audio_influence' or has_audio)
                         for k, label, name, description in definitions],
            'presets': {name: {**profile, 'audio_influence': audio} for name, profile in PROFILES.items()},
            'instruction': 'Değerleri Suno’daki aynı isimli alanlara gir. Buradaki ayarlar Suno hesabını kendiliğinden değiştirmez.',
            'sources': ['https://help.suno.com/en/articles/13924481', 'https://help.suno.com/en/articles/6141377']}

def recommend_sliders(has_audio, preserve, creativity, rhythm_reference=False):
    plan = recommend_slider_plan(has_audio, preserve, creativity, rhythm_reference)
    lines = [f"Yaratıcı yaklaşım: {plan['preset']}"]
    for control in plan['controls']:
        lines.append(f"{control['suno_name']}: %{control['value']}" if control['enabled'] else f"{control['suno_name']}: referans ses yok")
    lines += [plan['instruction'], 'Bunlar ilk deneme için öneridir. Sonraki denemede tek bir değeri değiştirip sonucu karşılaştırabilirsin.']
    return '\n'.join(lines)
