"""Musical defaults that follow the requested genre instead of a global pop preset."""
from __future__ import annotations
import re

EXTRA_PROFILES = (
    (('americana', 'country', 'bluegrass', 'celtic folk', 'contemporary folk', 'indie folk'), dict(genre='contemporary folk', instruments='steel-string acoustic guitar, upright bass, brushed drums, mandolin', production='organic acoustic interplay, clear storytelling vocals and natural ensemble dynamics')),
    (('latin pop',), dict(genre='Latin pop', instruments='nylon-string guitar, syncopated bass, acoustic and electronic percussion, melodic keys', production='danceable Latin-pop pocket, a clear vocal hook and concise instrumental responses')),
    (('amapiano',), dict(genre='Amapiano', instruments='log-drum bass, syncopated piano chords, shaker, atmospheric pads, electronic percussion', production='relaxed interlocking groove, spacious percussion and deep log-drum phrases')),
    (('electronica', 'electroacoustic', 'idm', 'experimental pop'), dict(genre='electronica', instruments='designed synthesizer textures, syncopated electronic percussion, sub bass, processed melodic samples', production='distinctive sound design, rhythmic contrast and a coherent recurring motif')),
    (('baroque pop', 'chamber pop'), dict(genre='baroque pop', instruments='chamber strings, harpsichord, melodic bass, restrained acoustic drums', production='chamber-pop arrangement with contrapuntal strings and a clear vocal center')),
    (('klasik', 'classical', 'neoclassical', 'neoklasik', 'orchestral', 'orkestral'), dict(genre='contemporary neoclassical', instruments='grand piano, chamber strings, cello, woodwinds', production='natural chamber acoustics, expressive phrasing, wide dynamics and a clear melodic theme', instrumental_default=True)),
    (('sinematik', 'cinematic', 'soundtrack', 'film score', 'game score', 'film müziği', 'film muzigi', 'dizi müziği', 'oyun müziği'), dict(genre='cinematic soundtrack', instruments='string ensemble, piano, low brass, orchestral percussion, evolving textures', production='thematic orchestration, deliberate tension and release, a gradual rise in ensemble density', instrumental_default=True)),
    (('türk sanat', 'turkish classical', 'tasavvuf', 'sufi', 'fasıl'), dict(genre='Turkish classical music', instruments='oud, qanun, ney, tanbur, bowed strings, hand percussion', production='idiomatic modal phrasing, restrained ornamentation and a balanced acoustic ensemble')),
    (('techno', 'tekno'), dict(genre='techno', instruments='electronic kick, sequenced synth bass, percussion loops, evolving synthesizer motif', production='precise rhythmic repetition, gradual filter movement, controlled sub bass and a spacious breakdown')),
    (('trance', 'psytrance'), dict(genre='trance', instruments='rolling synth bass, electronic kick, layered arpeggiators, atmospheric pads, melodic lead synth', production='long tension build, open breakdown, uplifting melodic return and a firm dance pulse')),
    (('uk garage', '2-step', 'future garage'), dict(genre='UK garage', instruments='syncopated electronic drums, rounded sub bass, chopped vocal texture, electric piano', production='swung two-step pocket, crisp percussion, short vocal fragments and clean bass separation')),
    (('dubstep', 'bass music'), dict(genre='bass music', instruments='half-time electronic drums, modulated bass, sub bass, sparse synth motifs', production='contrasting bass phrases, deliberate space around the snare and a defined drop')),
    (('afrobeat', 'afrobeats', 'amapiano', 'afro house'), dict(genre='Afrobeats', instruments='interlocking hand percussion, syncopated bass, clean guitar, warm keys, electronic drums', production='layered polyrhythmic pocket, light melodic hooks and a warm vocal-forward balance')),
    (('reggaeton', 'latin trap'), dict(genre='reggaeton', instruments='dembow drums, deep bass, nylon-string guitar, bright synth accents', production='clear dembow rhythm, concise melodic hooks, rhythmic vocal phrasing and a clean low end')),
    (('salsa', 'samba', 'cumbia'), dict(genre='Latin dance', instruments='hand percussion, piano montuno, acoustic bass, brass responses', production='interlocking acoustic rhythm, call-and-response arrangement and bright ensemble accents')),
    (('metal',), dict(genre='metal', instruments='distorted rhythm guitars, electric bass, powerful acoustic drum kit, lead guitar', production='tight guitar and kick articulation, deliberate riff development and contrasting dynamic sections')),
    (('blues',), dict(genre='blues', instruments='expressive electric guitar, electric bass, acoustic drum kit, piano', production='responsive band interplay, idiomatic bends, a spacious pocket and natural amplifier tone')),
    (('ambient', 'soundscape'), dict(genre='ambient', instruments='evolving synthesizer pads, processed piano, bowed textures, sparse percussion', production='slow textural development, long spatial tails, gentle transients and an unhurried dynamic arc', instrumental_default=True)),
)


def _matches(alias, text):
    return re.search(r'(?<!\w)' + re.escape(alias.casefold()) + r'(?!\w)', text) is not None


def select_profile(brief, rhythm, profiles, genre_hint=''):
    candidates = EXTRA_PROFILES + tuple(profiles)
    def pick(text):
        text = text.casefold()
        matches = []
        for order, (aliases, profile) in enumerate(candidates):
            for alias in aliases:
                if alias == 'modern':
                    continue
                if _matches(alias, text):
                    # Vocal/no-vocal is independent from the musical genre.
                    neutral = alias in ('enstrümantal', 'instrumental', 'vokalsiz')
                    matches.append((not neutral, len(alias), -order, profile))
        return max(matches, key=lambda item: item[:3])[3] if matches else None
    primary = str(genre_hint).split(';', 1)[0]
    chosen = (pick(primary.split(',', 1)[0]) or pick(primary)) if primary.strip() else None
    chosen = chosen or pick(brief) or pick(rhythm) or profiles[-1][1]
    result = dict(chosen)
    if primary.strip():
        result['genre'] = primary.strip()
    return result


RHYTHM_DEFAULTS = (
    (('drum & bass', 'drum and bass', 'dnb'), 'Drum & Bass / 4-4', 172),
    (('boom bap',), 'Hip-hop / Boom bap / 4-4', 88),
    (('trap',), 'Trap / Half-time / 4-4', 140),
    (('hip-hop', 'hip hop', 'rap'), 'Hip-hop / Boom bap / 4-4', 92),
    (('jazz', 'swing'), 'Jazz / Swing / 4-4', 110),
    (('blues',), 'Blues Shuffle / 12-8', 86),
    (('bossa',), 'Latin / Bossa Nova / 4-4', 96),
    (('synthwave',), 'Synthwave / 4-4', 100),
    (('soft rock', 'yumuşak rock'), 'Soft Rock / 4-4', 88),
    (('anadolu rock', 'anatolian rock'), 'Anadolu Rock / 4-4', 104),
    (('rock', 'metal'), 'Rock / 4-4', 120),
    (('arabesk', 'arabesque'), 'Arabesk / 4-4', 84),
    (('fantezi',), 'Fantezi / 4-4', 90),
    (('reggae',), 'Reggae / 4-4', 78),
    (('r&b', 'soul'), 'R&B / Soul / 4-4', 84),
    (('lo-fi', 'lofi'), 'Lo-fi / 4-4', 78),
    (('akustik', 'acoustic', 'folk'), 'Acoustic Pop / 4-4', 90),
    (('ambient', 'classical', 'neoclassical', 'klasik', 'cinematic', 'sinematik'), 'Ambient / Serbest', 76),
    (('techno', 'house', 'trance', 'elektronik', 'electronic', 'edm'), 'Elektronik / House / 4-4', 124),
)


def resolve_input_defaults(data):
    result = dict(data)
    primary = str(data.get('genre', '')).split(';', 1)[0]
    context = (primary or str(data.get('brief', ''))).casefold()
    rhythm, bpm = 'Pop / 4-4', 96
    for aliases, candidate, tempo in RHYTHM_DEFAULTS:
        if any(_matches(alias, context) for alias in aliases):
            rhythm, bpm = candidate, tempo
            break
    if data.get('auto_tempo'):
        explicit = re.search(r'(?<!\d)(\d{2,3})\s*bpm\b', str(data.get('brief', '')), re.I)
        if explicit:
            bpm = int(explicit.group(1))
        elif any(word in str(data.get('brief', '')).casefold() for word in ('yavaş', 'sakin', 'slow', 'dingin')):
            bpm = min(bpm, 84)
        result['target_bpm'] = bpm
    if data.get('auto_rhythm'):
        from audio_engine import RHYTHMS
        if rhythm not in RHYTHMS:
            rhythm = 'Pop / 4-4'
        preset = RHYTHMS[rhythm]
        result.update(rhythm=rhythm, kick=preset[1], snare=preset[2], hat=preset[3],
                      pattern_steps=preset[4] if len(preset) > 4 else 16)
    return result


# Instrument families a person can exclude ("davulsuz", "piyano olmasın", "no drums").
# key, words people write, pattern that recognises the instrument in generated text.
FAMILIES = (
    ('bass guitar', ('bas gitar', 'elektrik bas', 'bass guitar', 'electric bass'),
     r'(?:electric|fretless|picked|flatwound|melodic|warm|rounded)\s+(?:electric\s+)?bass\b|bass guitar|fretless'),
    ('double bass', ('kontrbas', 'kontrabas', 'contrabass', 'double bass', 'upright bass', 'akustik bas'),
     r'upright bass|double bass|contrabass|acoustic bass'),
    ('bass', ('bas', 'bass'), r'\bbass\b|\bbass\w*'),
    ('guitar', ('gitar', 'guitar'), r'(?<!bass )guitar\w*'),
    ('drum', ('davul', 'bateri', 'drums', 'drum'),
     r'drum\w*|davul|breakbeat\w*|dembow|\bkick\b|\bsnare\b|hi-?hats?|\bclaps?\b'),
    ('percussion', ('perküsyon', 'perkusyon', 'percussion'), r'percussion|darbuka|shaker|conga\w*|tambourine'),
    ('piano', ('piyano', 'piano'), r'piano|rhodes'),
    ('string', ('yaylı', 'yayli', 'strings', 'string'), r'(?<![-\w])string\w*|violin|viola|cello|bowed'),
    ('violin', ('keman', 'violin'), r'violin'),
    ('cello', ('çello', 'cello'), r'cello'),
    ('saxophone', ('saksafon', 'saxophone', 'sax'), r'saxophone|\bsax\b'),
    ('trumpet', ('trompet', 'trumpet'), r'trumpet'),
    ('brass', ('nefesli', 'brass'), r'brass|trumpet|trombone|horn'),
    ('flute', ('flüt', 'flut', 'flute'), r'flute'),
    ('synth', ('synth', 'sentezleyici', 'synthesizer'), r'synth\w*'),
    ('organ', ('org', 'organ', 'hammond'), r'organ\b|hammond'),
    ('accordion', ('akordeon', 'accordion'), r'accordion'),
    ('harp', ('arp', 'harp'), r'\bharp\b'),
    ('clarinet', ('klarnet', 'clarinet'), r'clarinet'),
    ('oud', ('ud', 'oud'), r'\boud\b'),
    ('ney', ('ney',), r'\bney\b'),
    ('baglama', ('bağlama', 'baglama', 'saz'), r'bağlama|baglama|\bsaz\b|cura'),
    ('kemenche', ('kemençe', 'kemence'), r'kemenche'),
    ('zurna', ('zurna',), r'zurna'),
    ('qanun', ('kanun', 'qanun'), r'qanun|kanun'),
    ('tanbur', ('tanbur',), r'tanbur'),
    ('mandolin', ('mandolin',), r'mandolin'),
    ('ukulele', ('ukulele', 'ukulel'), r'ukulele'),
    ('banjo', ('banjo',), r'banjo'),
    ('darbuka', ('darbuka',), r'darbuka'),
)
_FAMILY_PATTERN = {key: re.compile(pattern, re.I) for key, _aliases, pattern in FAMILIES}
_ALIAS_ORDER = sorted(((alias, key) for key, aliases, _p in FAMILIES for alias in aliases),
                      key=lambda item: -len(item[0]))
_WORD_SUFFIX = r'(?:lar|ler|ları|leri|ın|in|un|ün|ı|i|u|ü|yı|yi|yu|yü)?'
_SIZ = r'(?:lar|ler)?(?:sız|siz|suz|süz)'
_TURKISH_NO = (r'(?:olmasın|olmasını|olmadan|olmaksızın|olmayacak|istemiyorum|istemiyoruz|istemem|yok|'
               r'kullanma|kullanmasın|çalma|çalmasın|bulunmasın|koyma|katma|hariç|dışında)')
_POSITIVE_BREAK = re.compile(r'(?<!\w)(?:olsun|olacak|istiyorum|çalsın|kullan|ekle|katıl|ile birlikte)(?!\w)')
_ENGLISH_NO = re.compile(r'(?<!\w)(?:no|without|avoid|exclude|skip|minus)\s+(.{0,70}?)(?=[.,;!?\n]|\bbut\b|\bwith\b|\bplus\b|\bjust\b|$)')


def _families_in(span, blanking=True):
    """Families written in a span; longer names win so "bas gitar" is not just "gitar"."""
    found = []
    for alias, key in _ALIAS_ORDER:
        pattern = r'(?<!\w)' + r'\s+'.join(re.escape(part) for part in alias.split()) + r'\w{0,6}'
        match = re.search(pattern, span)
        if match:
            if key not in found:
                found.append(key)
            span = span[:match.start()] + ' ' * (match.end() - match.start()) + span[match.end():]
    return found


def forbidden_instruments(brief):
    """Instrument families the brief asks to leave out, in Turkish or English."""
    text = ' '.join(str(brief).casefold().split())
    blocked = []
    def add(keys):
        for key in keys:
            if key not in blocked:
                blocked.append(key)
    # davulsuz, piyanosuz, gitarlarsız, drumless
    for alias, key in _ALIAS_ORDER:
        pattern = r'(?<!\w)' + r'\s+'.join(re.escape(part) for part in alias.split()) + _SIZ + r'(?!\w)'
        if re.search(pattern, text):
            add([key])
        if re.search(r'(?<!\w)' + re.escape(alias) + r'less(?!\w)', text):
            add([key])
    # "davul olmasın", "keman olmadan", "davul ve bas gitar istemiyorum"
    for marker in re.finditer(r'(?<!\w)(?:hiç\s+|kesinlikle\s+|asla\s+)?' + _TURKISH_NO + r'(?!\w)', text):
        before = text[:marker.start()]
        start = max([m.end() for m in re.finditer(r'[.,;!?:\n]', before)] + [m.end() for m in _POSITIVE_BREAK.finditer(before)] + [0])
        add(_families_in(before[start:]))
    # "no drums", "without drums or bass"
    for match in _ENGLISH_NO.finditer(text):
        add(_families_in(match.group(1)))
    # A specific exclusion already covers its broader sibling written the same way.
    if 'bass' in blocked and ('bass guitar' in blocked or 'double bass' in blocked):
        blocked = [key for key in blocked if key != 'bass']
    return blocked


def is_blocked(text, keys):
    return any(_FAMILY_PATTERN[key].search(text) for key in keys if key in _FAMILY_PATTERN)


def filter_instruments(instruments, keys):
    """Drop instrument items that belong to an excluded family."""
    if not keys:
        return instruments
    items = [item.strip() for item in str(instruments).split(',') if item.strip()]
    return ', '.join(item for item in items if not is_blocked(item, keys))


def scrub_excluded(text, keys, separator=';'):
    """Remove clauses naming an excluded instrument from generated style or section text."""
    if not keys or not text:
        return text
    parts = [part.strip() for part in re.split(r'\s*' + re.escape(separator) + r'\s*', text)]
    kept = []
    for part in parts:
        if not part:
            continue
        if separator == ';' and ',' in part:
            pieces = [piece.strip() for piece in part.split(',') if piece.strip()]
            pieces = [piece for piece in pieces if not is_blocked(piece, keys)]
            part = ', '.join(pieces)
        if part and not is_blocked(part, keys):
            kept.append(part)
    return (separator + ' ').join(kept)


# Instruments a person can pick in the interface: group, then (family key, Turkish label, prompt name).
INSTRUMENT_CATALOG = (
    ('Teller', (
        ('guitar', 'Gitar', 'warm acoustic guitar'),
        ('bass guitar', 'Bas gitar', 'warm electric bass'),
        ('double bass', 'Kontrbas', 'upright bass'),
        ('mandolin', 'Mandolin', 'mandolin'),
        ('ukulele', 'Ukulele', 'ukulele'),
        ('banjo', 'Banjo', 'banjo'),
        ('harp', 'Arp', 'harp'),
    )),
    ('Klavye ve elektronik', (
        ('piano', 'Piyano', 'expressive acoustic piano'),
        ('organ', 'Org', 'Hammond organ'),
        ('synth', 'Synth', 'warm analog synthesizer pads'),
        ('accordion', 'Akordeon', 'accordion'),
    )),
    ('Yaylılar', (
        ('string', 'Yaylı grubu', 'chamber string ensemble'),
        ('violin', 'Keman', 'expressive solo violin'),
        ('cello', 'Çello', 'warm cello'),
    )),
    ('Nefesliler', (
        ('saxophone', 'Saksafon', 'smooth saxophone'),
        ('trumpet', 'Trompet', 'muted trumpet'),
        ('brass', 'Bakır nefesliler', 'brass section'),
        ('flute', 'Flüt', 'airy flute'),
        ('clarinet', 'Klarnet', 'clarinet'),
    )),
    ('Ritim', (
        ('drum', 'Davul seti', 'acoustic drum kit'),
        ('percussion', 'Perküsyon', 'hand percussion'),
        ('darbuka', 'Darbuka', 'darbuka'),
    )),
    ('Anadolu ve Doğu', (
        ('baglama', 'Bağlama', 'bağlama'),
        ('oud', 'Ud', 'oud'),
        ('qanun', 'Kanun', 'qanun'),
        ('ney', 'Ney', 'ney'),
        ('kemenche', 'Kemençe', 'Black Sea kemenche'),
        ('zurna', 'Zurna', 'zurna'),
        ('tanbur', 'Tanbur', 'tanbur'),
    )),
)
_CATALOG = {key: (label, prompt) for _group, items in INSTRUMENT_CATALOG for key, label, prompt in items}
# Families that are not pickable on their own but must leave with everything else in "only these" mode.
_ONLY_EXTRA = ('bass',)


def instrument_catalog_public():
    return [{'id': group.casefold().replace(' ', '-'), 'label': group,
             'items': [{'id': key, 'label': label} for key, label, _prompt in items]}
            for group, items in INSTRUMENT_CATALOG]


def _choice_keys(value):
    if isinstance(value, str):
        value = value.split(',')
    if not isinstance(value, (list, tuple)):
        return []
    keys = []
    for item in value:
        key = str(item).strip()
        if key in _CATALOG and key not in keys:
            keys.append(key)
    return keys


def parse_instrument_choice(data):
    """(use, avoid, only) as validated family keys; a family can not be both used and avoided."""
    use = _choice_keys(data.get('instruments_use', []))
    avoid = _choice_keys(data.get('instruments_avoid', []))
    use = [key for key in use if key not in avoid]
    return use, avoid, bool(data.get('instruments_only')) and bool(use)


def _blocking_family(text, keys):
    return next((key for key in keys if key in _FAMILY_PATTERN and _FAMILY_PATTERN[key].search(text)), None)


def excluded_for_choice(brief, use, avoid, only):
    """Families to keep out: the brief's own exclusions, the picked "olmasın" ones and,
    in "only these" mode, everything the person did not pick."""
    blocked = list(forbidden_instruments(brief))
    for key in avoid:
        if key not in blocked:
            blocked.append(key)
    if only:
        picked = [_CATALOG[key][1] for key in use]
        for key in list(_CATALOG) + list(_ONLY_EXTRA):
            if key in use or key in blocked:
                continue
            if _blocking_family(' '.join(picked), (key,)):
                continue  # its words also name a picked instrument ("string" covers "violin")
            blocked.append(key)
    if 'bass' in blocked and ('bass guitar' in blocked or 'double bass' in blocked) and not only:
        blocked = [key for key in blocked if key != 'bass']
    return blocked


def apply_instrument_choice(base, use, only, excluded, keep=''):
    """Put the picked instruments first. `base` is the genre's own list, `keep` what the brief named.
    Returns (instrument list, notes for the person)."""
    notes = []
    base_items = [item.strip() for item in str(base).split(',') if item.strip()]
    keep_items = [item.strip() for item in str(keep).split(',') if item.strip()]
    chosen = []
    for key in use:
        label, prompt = _CATALOG[key]
        item = next((candidate for candidate in base_items
                     if _FAMILY_PATTERN[key].search(candidate) and not is_blocked(candidate, excluded)), prompt)
        clash = _blocking_family(item, [k for k in excluded if k != key])
        if clash:
            notes.append(f'{label}, {_CATALOG[clash][0] if clash in _CATALOG else clash} kısıtıyla çeliştiği için eklenmedi.')
            continue
        if item.casefold() not in {c.casefold() for c in chosen}:
            chosen.append(item)
    if only and chosen:
        items = chosen + [item for item in keep_items if item.casefold() not in {c.casefold() for c in chosen}]
    else:
        seen = {c.casefold() for c in chosen}
        items = chosen + [item for item in base_items if item.casefold() not in seen and not is_blocked(item, excluded)]
    return ', '.join(items), notes


def mood_direction(brief):
    text = brief.casefold()
    sad = any(word in text for word in ('hüzün', 'melankol', 'özlem', 'melanch', 'sad', 'duygusal'))
    hopeful = any(word in text for word in ('umut', 'hope', 'aydınlık'))
    if sad and hopeful:
        return 'bittersweet and intimate, with a hopeful emotional resolution'
    if sad:
        return 'melancholic and intimate, emotionally restrained with a gradual dynamic rise'
    if any(word in text for word in ('neşeli', 'enerjik', 'hareketli', 'coşku', 'dans', 'energetic', 'upbeat')):
        return 'bright and energetic, rhythmically propulsive with a clear melodic hook'
    if any(word in text for word in ('karanlık', 'gerilim', 'kasvet', 'dark', 'tense')):
        return 'dark and tense, spacious and controlled in intensity'
    if any(word in text for word in ('sakin', 'dingin', 'huzur', 'calm', 'peaceful')):
        return 'calm and spacious, with gentle dynamics and unhurried phrasing'
    return 'warm and expressive, with natural contrast between sections'
