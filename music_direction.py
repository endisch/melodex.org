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
    (('sinematik', 'cinematic', 'soundtrack', 'film score', 'game score'), dict(genre='cinematic soundtrack', instruments='string ensemble, piano, low brass, orchestral percussion, evolving textures', production='thematic orchestration, deliberate tension and release, a gradual rise in ensemble density', instrumental_default=True)),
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


def forbidden_instruments(brief):
    text = brief.casefold()
    blocked = []
    for aliases, canonical in [(('gitar', 'guitar'), 'guitar'), (('davul', 'bateri', 'drum'), 'drum'),
                               (('piyano', 'piano'), 'piano'), (('yaylı', 'strings'), 'string')]:
        for alias in aliases:
            if re.search(r'(?:no |without )' + re.escape(alias), text) or re.search(re.escape(alias) + r'(?:sız|siz|\w*\s+(?:olmasın|istemiyorum|olmadan))', text):
                blocked.append(canonical)
                break
    return blocked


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
