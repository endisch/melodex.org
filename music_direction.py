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

# Katalogdaki alt türler için gerçek enstrüman dizilimleri. Bunlar olmadan 80'den fazla alt tür
# genel pop varsayılanına (davul seti + synth bas) düşüyordu; uzun ve özel takma adlar önce kazanır.
GENRE_PROFILES = (
    (('synthpop', 'retrowave'), dict(instruments='analog synthesizer leads and arpeggios, sequenced synth bass, drum machine, polysynth pads', production='gated-reverb drums, chorused synth layers, a tight sequenced pulse and a clear melodic hook')),
    (('new wave',), dict(instruments='angular clean electric guitar, pulsing synth bass, bright analog synth hooks, tight drum machine', production='dry angular band interplay, bright synth hooks and a cool, tight rhythmic pulse')),
    (('darkwave',), dict(instruments='cold analog synthesizers, chorused electric bass, post-punk drum machine, minor-key synth pads', production='cold wide reverb, brooding low register, steady mechanical pulse and gloomy minor-key melody')),
    (('dream pop', 'shoegaze'), dict(instruments='reverb-drenched electric guitars with delay and tremolo, soft synth pads, melodic bass, understated drums', production='wide reverb wash, layered guitar texture, a slightly buried vocal and slow floating dynamics')),
    (('indie pop', 'alternative pop', 'alt pop', 'teen pop'), dict(instruments='clean jangly electric guitar, bouncy bass, light synth layers, crisp pop drums, handclaps', production='bright intimate pop production, light handmade textures and a clear singalong hook')),
    (('electropop', 'hyperpop'), dict(instruments='punchy synth bass, bright synth leads, programmed electronic drums, chopped vocal-sample textures', production='sleek modern electronic-pop production, tight sidechain pulse and glossy synth hooks')),
    (('k-pop', 'j-pop'), dict(instruments='programmed dance drums, layered synthesizers, electric guitar accents, punchy bass, piano', production='glossy section-by-section production, tight stacked arrangement and a high-impact chorus')),
    (('city pop',), dict(instruments='slap bass, glossy electric piano, funk rhythm guitar, horn stabs, tight acoustic drums', production='breezy 1980s studio polish, smooth funk-pop pocket and bright horn punctuation')),
    (('art pop',), dict(instruments='layered synthesizers, piano, textured electric guitar, inventive percussion, strings', production='inventive layered production, unexpected harmonic turns and a theatrical dynamic arc')),
    (('grunge',), dict(instruments='down-tuned distorted electric guitars, fuzzy electric bass, heavy acoustic drums', production='raw heavy guitar sound, pronounced quiet-to-loud dynamic shifts and gritty live-room energy')),
    (('britpop',), dict(instruments='jangly electric guitars, acoustic guitar, melodic bass, driving acoustic drums, piano', production='bright guitar-led band sound, mid-tempo swagger and a big singalong chorus')),
    (('metalcore',), dict(instruments='down-tuned seven-string guitars, double-kick acoustic drums, heavy electric bass, atmospheric synth pads', production='tight low-end riffing, heavy breakdowns and a clean-sung melodic chorus')),
    (('singer-songwriter',), dict(instruments='fingerpicked acoustic guitar, piano, light upright bass, soft brushed percussion', production='intimate close-miked performance, sparse arrangement and a vocal-forward balance')),
    (('bozlak', 'uzun hava'), dict(instruments='long-neck bağlama, kaval, cura, sparse hand percussion', production='free-flowing modal phrasing, space for the ornamented sustained voice and a natural close-miked acoustic recording')),
    (('kırık hava', 'kirik hava'), dict(instruments='bağlama, cura, acoustic guitar, darbuka, bendir, fretless bass', production='lively measured folk pulse, ornamented bağlama lead and warm natural percussion')),
    (('semah',), dict(instruments='bağlama, kaval, bendir, davul, fretless bass', production='ritual circular rhythm, devotional modal melody and a meditative acoustic ensemble')),
    (('turkish modal composition', 'makamsal'), dict(instruments='oud, qanun, ney, string ensemble, piano, light percussion', production='makam-based melody with modern studio polish, subtle strings and a cinematic sense of space')),
    (('indian raga fusion', 'raga'), dict(instruments='sitar, tabla, tanpura, bansuri flute, acoustic bass', production='raga-based melody with a modern groove accompaniment, warm natural tone and open space')),
    (('anatolian psychedelic rock', 'anatolian rock'), dict(instruments='electric bağlama, fuzz electric guitar, electric bass, acoustic drums, Hammond organ, light darbuka', production='1970s analog warmth, heavy modal groove, spacey reverb and a raw band feel')),
    (('ilahi',), dict(instruments='ney, bendir, kudüm, oud, soft string pad', production='gentle devotional ensemble, warm choral-style harmonies and a calm sacred atmosphere')),
    (('arabesque', 'arabesk'), dict(instruments='string section with oriental runs, oud, bağlama, darbuka, electric bass, orchestral keyboards', production='dramatic ornamented melodic turns, a lush string bed and a heartfelt vocal-forward balance')),
    (('turkish arabesque pop', 'arabesk pop', 'arabesque pop'), dict(instruments='string section with oriental riffs, synth bass, dance-pop drums, bağlama, keyboards', production='polished radio-friendly dance-pop pulse, oriental string hooks and a dramatic vocal')),
    (('turkish arabesque rock', 'arabesk rock', 'arabesque rock'), dict(instruments='distorted electric guitars with oriental scale riffs, electric bass, acoustic drums, string pads', production='driving band sound, oriental melodic scale in the guitars and a raspy emotional vocal')),
    (('turkish arabesque trap', 'arabesk trap', 'arabesque trap'), dict(instruments='808 bass, hi-hat rolls, oriental melody samples, bağlama sample, dark synth pads', production='trap pulse under oriental melody, melancholic sparse space and clear bass control')),
    (('acoustic turkish arabesque', 'akustik arabesk', 'acoustic arabesque'), dict(instruments='bağlama, nylon-string guitar, soft darbuka, light strings', production='stripped intimate arrangement, plaintive ornamented melody and natural close-miked space')),
    (('orchestral turkish arabesque', 'orkestral arabesk', 'orchestral arabesque'), dict(instruments='full string section, brass, timpani, oud, darbuka, piano', production='grand orchestral arrangement, dramatic crescendos and a wide ornamented vocal stage')),
    (('arabesque ballad', 'arabesk ballad', 'damar'), dict(instruments='slow string section, sparse oud, piano, soft percussion', production='slow weeping string lines, sparse space for the voice and a melancholic emotional build')),
    (('drill', 'uk drill'), dict(instruments='sliding 808 bass, staccato hi-hats, punchy snare, dark minor piano or bell melody', production='cold sparse drill pocket, sliding sub bass and tense minimal melody')),
    (('phonk',), dict(instruments='distorted 808 bass, cowbell loop, hard kick, chopped Memphis-style vocal samples', production='lo-fi saturated drive, aggressive drifting groove and heavy distorted low end')),
    (('gospel',), dict(instruments='Hammond organ, piano, electric bass, acoustic drums, tambourine, handclaps', production='call-and-response energy, lifting choir-style harmonies and an uplifting dynamic climb')),
    (('bebop', 'hard bop'), dict(instruments='acoustic piano, upright bass, swinging ride-cymbal drums, tenor saxophone, trumpet', production='fast swinging acoustic ensemble, walking bass, crisp ride cymbal and room-recorded improvisation')),
    (('downtempo', 'chillout'), dict(instruments='warm sub bass, soft electronic and brushed drums, Rhodes electric piano, atmospheric pads, subtle acoustic guitar', production='relaxed laid-back groove, warm analog glow and spacious ambient texture')),
    (('trip-hop',), dict(instruments='dusty breakbeat drums, deep bass, turntable scratch textures, moody strings, Rhodes electric piano', production='smoky slow breakbeat, vinyl crackle and a hushed dark atmosphere')),
    (('chillwave', 'vaporwave'), dict(instruments='washed-out analog synthesizers, tape-saturated drum machine, soft bass, chopped sample textures', production='hazy tape-warped haze, wide chorus and a nostalgic faded sheen')),
    (('lounge',), dict(instruments='vibraphone, muted jazz guitar, upright bass, soft brushed drums, Rhodes electric piano', production='easygoing cocktail-bar elegance, relaxed bossa-style pulse and warm room ambience')),
    (('electro',), dict(instruments='robotic 808 drum machine, vocoder, sharp synth stabs, funk synth bass', production='mechanical funk groove, stripped drum machine pocket and futuristic synth stabs')),
    (('future bass',), dict(instruments='supersaw chord stacks, pitched vocal-chop textures, wobbling sub bass, punchy electronic drums', production='bright sidechained drops, emotive build and glossy wide synth layers')),
    (('neurofunk',), dict(instruments='dark reese bass, tight technical snare breakbeats, metallic synth stabs, sub bass', production='precise technical drums, twisted bass design and a tense cyberpunk atmosphere')),
    (('jungle',), dict(instruments='chopped Amen breaks, deep rolling sub bass, ragga vocal samples, pad stabs', production='fast syncopated breakbeats, heavy sub weight and 1990s rave energy')),
    (('uk bass', 'breakbeat', 'breaks', 'big beat', 'glitch hop'), dict(instruments='chopped breakbeat drums, rolling bass, sampled hits, electronic stabs', production='syncopated hard-hitting breakbeat, deep bass weight and an energetic rave-influenced groove')),
    (('bachata',), dict(instruments='bright electric guitar arpeggios, bongo, güira, electric bass, soft piano', production='romantic Dominican sway, clean guitar arpeggios and a warm vocal-forward balance')),
    (('tango',), dict(instruments='bandoneon, violins, staccato piano, double bass, nylon-string guitar', production='dramatic dynamic contrasts, passionate string phrasing and a smoky acoustic ensemble')),
    (('flamenco', 'flamenko'), dict(instruments='rasgueado nylon-string guitar, palmas handclaps, cajón, footwork percussion', production='fiery rhythmic compás, passionate cante-style melody and a close-miked acoustic ensemble')),
    (('bolero',), dict(instruments='soft nylon-string guitar, bongos, maracas, upright bass, light strings', production='slow sentimental Latin elegance, gentle percussion and a velvety romantic mood')),
    (('highlife', 'soukous', 'afro fusion'), dict(instruments='interlocking clean palm-wine style guitars, horn section, electric bass, congas, shakers', production='bright interlocking guitar lines, joyful dance groove and warm horn punctuation')),
    (('ska',), dict(instruments='offbeat electric guitar chops, walking bass, punchy horn section, organ, upbeat drums', production='fast danceable offbeat rhythm, bright horns and cheerful band energy')),
    (('dancehall',), dict(instruments='digital riddim drums, deep sub bass, synth stabs, hand percussion', production='syncopated riddim groove, heavy sub bass and sunny party energy')),
    (('soca',), dict(instruments='high-tempo drum machine, bright horn stabs, steel pan, percussion, electric bass', production='high-energy Caribbean carnival groove and bright horn punctuation')),
    (('calypso',), dict(instruments='steel pan, acoustic guitar, hand percussion, upright bass, light horns', production='sunny Trinidadian swing, steel pan melody and an upbeat acoustic ensemble')),
    (('solo piano',), dict(instruments='felted grand piano', production='intimate close-miked room sound, delicate dynamics and a simple lyrical melody', instrumental_default=True)),
    (('chamber music',), dict(instruments='string quartet, piano, woodwinds', production='natural acoustic space, intimate counterpoint and refined expressive phrasing', instrumental_default=True)),
    (('string quartet',), dict(instruments='two violins, viola, cello', production='intimate four-voice interplay, expressive vibrato and warm natural hall resonance', instrumental_default=True)),
    (('piano and strings',), dict(instruments='grand piano, violins, violas, cellos', production='lyrical piano lead over warm strings and an intimate chamber balance', instrumental_default=True)),
    (('documentary underscore',), dict(instruments='subtle piano, warm string pad, light pulsing synth, soft percussion', production='reflective non-intrusive underscore with gentle recurring motifs', instrumental_default=True)),
    (('choral music',), dict(instruments='layered mixed choir, soft pipe organ', production='reverberant sacred space, rich layered harmony and soaring sustained phrases')),
    (('middle eastern',), dict(instruments='oud, qanun, ney, darbuka, frame drum, acoustic bass', production='ornamented maqam melodies, warm hand-played groove and a close-miked acoustic ensemble')),
    (('anatolian world fusion',), dict(instruments='bağlama, ney, darbuka, electronic pulses, modern bass, strings', production='cross-cultural groove, cinematic modal melodies and a balanced acoustic-electronic mix')),
    (('flamenco fusion',), dict(instruments='rasgueado nylon-string guitar, cajón, palmas, modern bass, electronic touches', production='contemporary Andalusian fire with a modern low end and clear rhythmic compás')),
    (('portuguese fado', 'fado'), dict(instruments='Portuguese guitar, classical guitar, double bass, soft viola', production='intimate tavern-like space, melancholic longing and an expressive vocal-forward balance')),
    (('world music', 'dünya müziği'), dict(instruments='hand percussion, traditional plucked and bowed string instruments, acoustic bass, flute', production='organic cross-cultural groove, modal melodies and a warm acoustic ensemble')),
    (('avant-garde',), dict(instruments='prepared piano, extended-technique strings, found-sound textures, analog synthesizer', production='abrupt contrasts, unconventional harmony and boundary-pushing structure')),
    (('musique concrete', 'musique concrète'), dict(instruments='manipulated field recordings, tape splices, processed acoustic sources', production='abstract sound collage, found-sound textures and spatial sound design', instrumental_default=True)),
    (('glitch electronic', 'post-industrial'), dict(instruments='stuttering digital percussion, clipped micro-edits, harsh synth textures, mechanical rhythms', production='precise broken beats, abrasive metallic texture and clean clicky detail')),
    (('math pop',), dict(instruments='intricate clean electric guitar loops, tight interlocking drums, bright bass, light synth', production='shifting rhythms, playful off-kilter groove and tight band interplay')),
    (('spoken word',), dict(instruments='sparse ambient pads, subtle piano, soft textural drone', production='intimate close-miked voice, minimal music and expressive poetic space')),
    (('acoustic music',), dict(instruments='fingerpicked steel-string acoustic guitar, piano, upright bass, soft brushed drums', production='organic unplugged arrangement, natural room warmth and a close-miked vocal')),
)


def _matches(alias, text):
    return re.search(r'(?<!\w)' + re.escape(alias.casefold()) + r'(?!\w)', text) is not None


def select_profile(brief, rhythm, profiles, genre_hint=''):
    candidates = EXTRA_PROFILES + GENRE_PROFILES + tuple(profiles)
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
