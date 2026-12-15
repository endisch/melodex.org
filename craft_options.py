"""Ayrıntılı seçenekler: makam, vokal tasarımı, füzyon oranı ve bölüm enerjisi.

Değerler istemciden geldiği için hepsi listeye göre doğrulanır; tanınmayan değer yok sayılır
ve hiçbir alan verilmezse üretim eskisiyle birebir aynı kalır."""
from __future__ import annotations

import math

# id, görünen ad, arayüz notu, Suno'ya giden ipucu (ASCII yazım, mevcut tür etiketleriyle uyumlu)
MAKAMS = (
    ('huseyni', 'Hüseyni', 'İçli, halk ezgisine yakın',
     'Huseyni makam, folk-rooted modal melody with microtonal inflections'),
    ('hicaz', 'Hicaz', 'Dramatik, arabesk',
     'Hicaz makam, dramatic modal melody with augmented-second color and microtonal ornaments'),
    ('ussak', 'Uşşak', 'Yumuşak, hüzünlü',
     'Ussak makam, soft melancholic modal melody with gentle microtonal inflections'),
    ('rast', 'Rast', 'Dengeli, ferah',
     'Rast makam, bright balanced modal melody'),
    ('nihavend', 'Nihavend', 'Romantik, batıya yakın',
     'Nihavend makam, romantic minor-leaning modal melody'),
    ('segah', 'Segâh', 'Derin, durgun',
     'Segah makam, calm deep modal melody with quarter-tone color'),
)
# id, görünen ad, cinsiyet (arayüz vokal seçimini buna göre ayarlar), Suno ifadesi
REGISTERS = (
    ('bariton', 'Bariton', 'male', 'baritone male lead vocal'),
    ('tenor', 'Tenor', 'male', 'tenor male lead vocal'),
    ('alto', 'Alto', 'female', 'alto female lead vocal'),
    ('soprano', 'Soprano', 'female', 'soprano female lead vocal'),
)
BACKINGS = (
    ('yok', 'Yok', 'solo lead vocal without backing vocals'),
    ('duet', 'Düet', 'subtle duet harmony backing'),
    ('koro', 'Koro', 'group choir backing vocals'),
)
# prompts.section_kind() ile aynı anahtarlar; ikinci ad Style'daki kısa etiket
SECTIONS = (
    ('intro', 'Giriş', 'intro'),
    ('verse', 'Kıta', 'verse'),
    ('pre', 'Ön nakarat', 'pre-chorus'),
    ('chorus', 'Nakarat', 'chorus'),
    ('bridge', 'Köprü', 'bridge'),
    ('outro', 'Çıkış', 'outro'),
)
# Enstrüman adı içermez: kullanıcı bir enstrümanı yasakladıysa bu ifadeler onu geri getirmez.
ENERGY_BANDS = (
    (20, 'barely-there, minimal intensity', 'minimal'),
    (40, 'gentle low-energy restraint', 'gentle'),
    (60, 'moderate energy', 'moderate'),
    (80, 'high energy, driving intensity', 'high'),
    (101, 'peak intensity, maximum energy', 'peak'),
)


def public_catalog() -> dict:
    """Arayüzün çizdiği liste; Suno ifadeleri sunucuda kalır."""
    return {
        'makams': [{'id': i, 'label': label, 'hint': hint} for i, label, hint, _ in MAKAMS],
        'registers': [{'id': i, 'label': label, 'gender': gender} for i, label, gender, _ in REGISTERS],
        'backings': [{'id': i, 'label': label} for i, label, _ in BACKINGS],
        'sections': [{'id': i, 'label': label} for i, label, _ in SECTIONS],
    }


def _percent(value):
    if isinstance(value, bool) or value is None:
        return None
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    if not math.isfinite(number):
        return None
    return max(0, min(100, int(round(number))))


def _choice(value, allowed) -> str:
    value = str(value or '').strip().casefold()
    return value if value in allowed else ''


def normalize(data: dict) -> dict:
    raw = data.get('section_energy')
    energy = {}
    if isinstance(raw, dict):
        for kind, _, _ in SECTIONS:
            value = _percent(raw.get(kind))
            if value is not None:
                energy[kind] = value
    return {
        'makam': _choice(data.get('makam'), {m[0] for m in MAKAMS}),
        'vocal_register': _choice(data.get('vocal_register'), {r[0] for r in REGISTERS}),
        'vocal_backing': _choice(data.get('vocal_backing'), {b[0] for b in BACKINGS}),
        'vocal_timbre': _percent(data.get('vocal_timbre')),
        'vocal_ornament': _percent(data.get('vocal_ornament')),
        'fusion_ratio': _percent(data.get('fusion_ratio')),
        'section_energy': energy,
    }


def tradition_text(clean: dict) -> str:
    return next((text for i, _, _, text in MAKAMS if i == clean['makam']), '')


def vocal_design(clean: dict) -> str:
    """Ses aralığı, tını, süsleme ve arka vokalden tek bir ifade; hiçbiri seçilmediyse boş."""
    timbre, ornament = clean['vocal_timbre'], clean['vocal_ornament']
    tone = '' if timbre is None or 34 <= timbre < 67 else 'warm dark' if timbre < 34 else 'bright airy'
    register = next((text for i, _, _, text in REGISTERS if i == clean['vocal_register']), '')
    lead = ' '.join(x for x in (tone, register) if x) or (f'{tone} vocal timbre' if tone else '')
    style = '' if ornament is None else ('plain unornamented delivery' if ornament < 25
                                          else 'light melismatic ornaments' if ornament < 60
                                          else 'rich melismatic ornamentation')
    backing = next((text for i, _, text in BACKINGS if i == clean['vocal_backing']), '')
    return ', '.join(x for x in (lead, style, backing) if x)


def vocals_with_design(base: str, clean: dict) -> str:
    """Seçilen ses aralığı, cinsiyet içeren varsayılanın yerine geçer; diğerleri üstüne eklenir."""
    design = vocal_design(clean)
    if not design or any(term in base.casefold() for term in ('instrumental', 'no vocal')):
        return base
    if clean['vocal_register'] or not base.strip():
        return design
    return f'{base}, {design}'


def _band(value: int):
    return next(band for band in ENERGY_BANDS if value < band[0])


def energy_phrase(value: int) -> str:
    return _band(value)[1]


def dynamics_text(energy: dict) -> str:
    parts = [f'{short} {_band(energy[kind])[2]}' for kind, _, short in SECTIONS if kind in energy]
    return 'Dynamics: ' + ', '.join(parts) if parts else ''


def _clauses(text) -> list[str]:
    return [c.strip() for c in str(text or '').split(',') if c.strip()]


def _fit(text, spare, budget=145) -> str:
    """Birinci cümleciği (türün adı) her zaman tutar; ayrıntıları ikinci türe yer kalacak kadar ekler."""
    kept: list[str] = []
    for clause in _clauses(text):
        if kept and len(', '.join(kept + [clause])) + spare > budget:
            break
        kept.append(clause)
    return ', '.join(kept)


def fusion_genre(primary: str, fusion: str, ratio=None) -> str:
    """Birinci türün payı ratio (0-100). Pay verilmezse eski, kontrollü füzyon ifadesi kullanılır.

    Alt türlerin tarifleri uzun olduğu için ikinci türden yalnızca adı alınır; öncü türün tarifi
    ikinci türün cümlesine yer bırakacak kadar kısaltılır. Böylece füzyon, 145 karakterlik tür
    bölümünde kesilmez."""
    first, second = _clauses(primary)[:1] or [str(primary or '')], _clauses(fusion)[:1] or [str(fusion or '')]
    first, second = first[0], second[0]
    if ratio is None or 60 <= ratio < 85:
        tail = f'; controlled fusion with {second}; preserve the primary genre identity'
        return f'{_fit(primary, len(tail))}{tail}'
    if ratio >= 85:
        tail = f'; subtle touches of {second}; preserve the primary genre identity'
        return f'{_fit(primary, len(tail))}{tail}'
    if ratio >= 40:
        tail = f'; equal blend with {second}; give both genres equal weight'
        return f'{_fit(primary, len(tail))}{tail}'
    if ratio >= 15:
        tail = f' as the lead genre; {first} as a secondary flavor'
        return f'{_fit(fusion, len(tail))}{tail}'
    tail = f'; subtle touches of {first}'
    return f'{_fit(fusion, len(tail))}{tail}'

