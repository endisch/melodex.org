"""Deterministic, editable Suno prompt construction. Lyrics are never rewritten."""

from __future__ import annotations

import re

from craft_options import dynamics_text, energy_phrase
from sliders import recommend_sliders, recommend_slider_plan
from music_direction import forbidden_instruments, filter_instruments, scrub_excluded, is_blocked

STYLE_LIMIT = 1000
LYRICS_LIMIT = 5000

METER_SPECS = {
    "Türk Aksağı / 5-8 (2+3)": ("5/8", "2+3", "1,3"),
    "Devr-i Hindi / 7-8 (3+2+2)": ("7/8", "3+2+2", "1,4,6"),
    "Aksak / 9-8 (2+2+2+3)": ("9/8", "2+2+2+3", "1,3,5,7"),
    "Roman / Karşılama / 9-8 (2+2+2+3)": ("9/8", "2+2+2+3", "1,3,5,7"),
    "Zeybek / 9-8 (2+2+2+3)": ("9/8", "2+2+2+3", "1,3,5,7"),
    "Curcuna / 10-8 (3+2+2+3)": ("10/8", "3+2+2+3", "1,4,6,8"),
    "Semai / 6-8 (3+3)": ("6/8", "3+3", "1,4"),
    "Slow / 6-8": ("6/8", "3+3", "1,4"),
    "Vals / 3-4": ("3/4", "3", "1"),
    "Blues Shuffle / 12-8": ("12/8", "3+3+3+3", "1,4,7,10"),
    "Halay / 2-4": ("2/4", "2", "1"),
}


def meter_directives(rhythm: str) -> tuple[str, str]:
    spec = METER_SPECS.get(rhythm)
    if not spec:
        return "", ""
    meter, grouping, accents = spec
    style = f"STRICT {meter} TIME SIGNATURE throughout; asymmetric grouping {grouping}; accent beats {accents}; lock every section to {meter}"
    lyrics = f"METER LOCK: {meter}; subdivision {grouping}; accents {accents}; maintain this pulse throughout"
    return style, lyrics


def meter_only_directives(meter: str) -> tuple[str, str]:
    meter = clean(meter).replace("-", "/")
    if not re.fullmatch(r"\d+\s*/\s*\d+", meter):
        return "", ""
    meter = re.sub(r"\s+", "", meter)
    style = (f"STRICT {meter} TIME SIGNATURE throughout; use the meter only for pulse, accents and phrasing; "
             "preserve the selected primary genre and fusion identity")
    lyrics = f"METER LOCK: {meter}; keep the selected genre character unchanged"
    return style, lyrics

RHYTHM_TAGS = {
    "Pop / 4-4": "steady 4/4 pop groove", "Rock / 4-4": "driving rock backbeat",
    "Soft Rock / 4-4": "laid-back natural soft-rock backbeat",
    "Rock Ballad / 4-4": "slow rock-ballad groove with restrained acoustic drums",
    "Indie Rock / 4-4": "organic indie-rock backbeat with humanized dynamics",
    "Acoustic Pop / 4-4": "light acoustic-pop groove with brushes and soft kick",
    "Turkish Pop / 4-4": "modern Turkish-pop groove with organic percussion",
    "Arabesk / 4-4": "dramatic Turkish arabesque pulse with darbuka accents",
    "Fantezi / 4-4": "flowing Turkish fantezi groove with orchestral phrasing",
    "Halay / 2-4": "driving Turkish halay 2/4 pulse with davul accents",
    "Oyun Havası / 4-4": "lively Turkish oyun havasi dance groove",
    "Lo-fi / 4-4": "relaxed lo-fi pocket with behind-the-beat snare",
    "Synthwave / 4-4": "steady retro synthwave pulse with gated snare",
    "Drum & Bass / 4-4": "fast syncopated drum-and-bass breakbeat",
    "Elektronik / House / 4-4": "four-on-the-floor house groove",
    "Disco / Funk / 4-4": "syncopated disco-funk groove with a steady four-on-the-floor kick",
    "Hip-hop / Boom bap / 4-4": "boom-bap groove",
    "Trap / Half-time / 4-4": "half-time trap groove",
    "R&B / Soul / 4-4": "laid-back R&B groove",
    "Jazz / Swing / 4-4": "swung jazz groove",
    "Reggae / 4-4": "offbeat reggae groove",
    "Latin / Bossa Nova / 4-4": "syncopated bossa nova groove",
    "Vals / 3-4": "flowing waltz in 3/4 meter",
    "Slow / 6-8": "slow compound 6/8 pulse",
    "Blues Shuffle / 12-8": "triplet-based blues shuffle in 12/8",
    "Türkü / Düz 4-4": "organic Turkish folk pulse",
    "Anadolu Rock / 4-4": "Anatolian rock groove",
    "Elektronik / House": "four-on-the-floor house groove", "Hip-hop / Boom bap": "boom-bap groove",
    "Trap / Half-time": "half-time trap groove", "R&B / Soul": "laid-back R&B groove",
    "Jazz / Swing": "swung jazz groove", "Reggae": "offbeat reggae groove",
    "Latin / Bossa Nova": "syncopated bossa nova groove", "Folk / Türkü": "organic folk pulse",
    "Anadolu Rock": "Anatolian rock groove", "Ambient / Serbest": "spacious ambient pulse",
    "Türk Aksağı / 5-8 (2+3)": "Turkish aksak 5/8 meter grouped 2+3",
    "Devr-i Hindi / 7-8 (3+2+2)": "Turkish devr-i hindi 7/8 meter grouped 3+2+2",
    "Aksak / 9-8 (2+2+2+3)": "Turkish aksak 9/8 meter grouped 2+2+2+3",
    "Roman / Karşılama / 9-8 (2+2+2+3)": "Turkish Roman karsilama 9/8 groove grouped 2+2+2+3",
    "Zeybek / 9-8 (2+2+2+3)": "slow Turkish zeybek 9/8 pulse grouped 2+2+2+3",
    "Curcuna / 10-8 (3+2+2+3)": "Turkish curcuna 10/8 usul grouped 3+2+2+3",
    "Semai / 6-8 (3+3)": "Turkish semai 6/8 usul grouped 3+3",
    "Düyek / 8-8": "Turkish duyek 8/8 usul",
}

# Creative recording references. Users can replace any model in the UI.
GEAR = (
    (("vocal", "voice", "vokal", "ses"), "Neumann U 87 Ai microphone → Neve 1073 preamp → Universal Audio LA-2A compressor"),
    (("fretless bass", "perdesiz bas"), "Fender Jazz Bass Fretless → Ampeg SVT-CL amplifier → Electro-Voice RE20 microphone"),
    (("bass", "bas gitar"), "Fender Precision Bass → Ampeg SVT-CL amplifier → Electro-Voice RE20 microphone"),
    (("steel-string acoustic guitar", "acoustic guitar", "akustik gitar"), "Martin D-28 → Neumann KM 184 microphone → Neve 1073 preamp"),
    (("electric guitar", "elektro gitar", "elektrik gitar"), "Fender Stratocaster → Fender '65 Twin Reverb amplifier → Shure SM57 microphone"),
    (("wurlitzer",), "Wurlitzer 200A → Radial J48 DI → Neve 1073 preamp"),
    (("rhodes", "electric piano"), "Fender Rhodes Stage 73 → Radial J48 DI → API 512c preamp"),
    (("drum", "davul", "darbuka", "bateri", "percussion", "perküs"), "Ludwig Supraphonic LM402 snare, AKG D112 kick mic, Shure SM57 snare mic, Neumann KM 184 overheads"),
    (("synth", "sentez"), "Roland Juno-106 synthesizer → Radial J48 DI → API 512c preamp"),
    (("piano", "piyano", "keys", "klavye"), "Yamaha C7 grand piano → matched Neumann KM 184 microphones → API 512c preamps"),
    (("string", "yaylı", "violin", "keman", "cello", "çello"), "Neumann U 87 Ai close mic + Neumann KM 184 room pair → Neve 1073 preamps"),
    (("guitar", "gitar"), "Fender Stratocaster → Fender '65 Twin Reverb amplifier → Shure SM57 microphone"),
    (("acoustic", "akustik", "bağlama", "saz", "oud", "ud"), "Neumann KM 184 close mic → Neve 1073 preamp"),
)


def clean(value: str) -> str:
    return " ".join(value.strip().split())


STAGE_TERMS = re.compile(
    r"\b(?:audience|crowd|concert|applause|cheering|clapping|seyirci|kalabalık|kalabalik|konser|alkış|alkis)\b",
    re.IGNORECASE,
)


def studio_safe(value: str) -> str:
    """Remove stage and spectator cues without placing negative keywords in Suno prompts."""
    value = re.sub(r"\blive\s+(?:acoustic\s+)?drum(?:s|\s+kit)\b", "acoustic drum kit", value, flags=re.IGNORECASE)
    value = re.sub(r"\blive[- ]band\b", "studio band", value, flags=re.IGNORECASE)
    value = re.sub(r"\blive\s+(?:ensemble|performance|recording|room)\b", "studio performance", value, flags=re.IGNORECASE)
    parts = re.split(r"\s*[,;\n]+\s*", value)
    return ", ".join(part.strip() for part in parts if part.strip() and not STAGE_TERMS.search(part))


def clip_words(value: str, limit: int) -> str:
    """Shorten a technical phrase without cutting through a word."""
    value = clean(value)
    if len(value) <= limit:
        return value
    if limit <= 1:
        return value[:max(0, limit)]
    clipped = value[:max(1, limit - 1)].rsplit(" ", 1)[0].rstrip(" ,;:-")
    return (clipped or value[:max(1, limit - 1)]).rstrip() + "…"


def join_limited(parts: list[tuple[str, int]], limit: int) -> str:
    """Join priority-ordered prompt parts inside an exact character limit."""
    result: list[str] = []
    used = 0
    for value, part_limit in parts:
        value = clip_words(value, part_limit)
        if not value:
            continue
        separator = 2 if result else 0
        remaining = limit - used - separator
        if remaining < 12:
            break
        value = clip_words(value, remaining)
        if value:
            result.append(value)
            used += separator + len(value)
    return ", ".join(result)[:limit]


def join_style_sections(parts, limit=STYLE_LIMIT):
    """Use spare room and shorten at clause boundaries, never mid-instruction."""
    values = [(clean(value), budget) for value, budget in parts if clean(value)]
    full = ', '.join(value for value, _ in values)
    if len(full) <= limit:
        return full
    result = []
    for value, budget in values:
        remaining = limit - len(', '.join(result)) - (2 if result else 0)
        target = min(budget, remaining)
        selected = []
        for clause in re.split(r'\s*[,;]\s*', value):
            candidate = ', '.join(selected + [clause])
            if len(candidate) > target:
                break
            selected.append(clause)
        if selected:
            result.append(', '.join(selected))
        elif len(value) <= remaining:
            result.append(value)
    return ', '.join(result)


def suggest_gear(instruments: str, vocals: str = "") -> str:
    items = [clean(x) for x in re.split(r"[,;\n]", instruments) if clean(x)]
    if clean(vocals) and not any(x in vocals.lower() for x in ("instrumental", "enstrümantal", "no vocal")):
        items.append("Lead vocal")
    lines = []
    for item in items:
        lower = item.casefold()
        chain = next((model for needles, model in GEAR if any(n in lower for n in needles)),
                     "Neumann U 87 Ai microphone → API 512c preamp")
        lines.append(f"{item}: {chain}")
    return "\n".join(lines)


def section_kind(heading: str) -> str:
    h = heading.casefold()
    if any(x in h for x in ("pre-chorus", "pre chorus", "ön nakarat")):
        return "pre"
    if any(x in h for x in ("chorus", "nakarat", "refrain")):
        return "chorus"
    if any(x in h for x in ("bridge", "köprü")):
        return "bridge"
    if any(x in h for x in ("outro", "final", "kapanış")):
        return "outro"
    if any(x in h for x in ("intro", "giriş")):
        return "intro"
    return "verse"


SECTION_CUES = {
    "intro": ("sparse instrumental pickup, establish motif, no full drums", "leave air before first vocal entry"),
    "verse": ("intimate lead vocal, low-register tessitura, restrained dynamics, close phrasing", "add subtle rhythmic lift and articulate consonants"),
    "pre": ("crescendo, rising register, tighter subdivision, gradually open the vocal tone", "short breath and drum fill into chorus"),
    "chorus": ("fuller arrangement, stronger downbeats, open-throated legato lead, controlled vibrato", "double the hook, widen harmonies, sustain the final phrase"),
    "bridge": ("harmonic contrast, reduced texture, rubato pickup, expressive dynamic swell", "rebuild tension toward the next section"),
    "outro": ("decrescendo, reprise main motif, lengthen final cadence", "allow the last note and room tail to decay"),
}

COMPACT_SECTION_CUES = {
    "intro": "sparse instrumental intro",
    "verse": "intimate verse; restrained dynamics",
    "pre": "rising pre-chorus; crescendo",
    "chorus": "full chorus; strong downbeats; open vocal",
    "bridge": "contrasting bridge; reduced texture",
    "outro": "decrescendo; resolved final cadence",
}


INSTRUMENT_DIRECTIONS = (
    (("steel-string acoustic guitar", "acoustic guitar"),
     "Martin D-28 acoustic guitar, hybrid-picked open-voicing arpeggios, natural pick transients"),
    (("electric guitar", "electric guitars"),
     "Fender Stratocaster electric guitar into a '65 Twin Reverb, double-tracked wide guitars"),
    (("fretless bass",),
     "Fender Jazz fretless bass, singing slides, warm fingerstyle attack"),
    (("electric bass", "bass guitar", "warm bass", "melodic bass"),
     "flatwound Fender Precision Bass, thumb-muted attack, centered low end"),
    (("brushed acoustic drums", "brushed drums"),
     "wire-brushed Ludwig Supraphonic snare, blanket-damped Gretsch kick"),
    (("acoustic drum kit", "acoustic drums", "drum kit", "drums"),
     "Ludwig Supraphonic and Gretsch acoustic drum kit, humanized shell dynamics"),
    (("wurlitzer",),
     "Wurlitzer 200A tremolo, sparse right-channel chord punctuations"),
    (("rhodes", "electric piano"),
     "Fender Rhodes Stage 73, soft tine attack, restrained tremolo"),
    (("piano", "grand piano"),
     "Yamaha C7 grand piano, felted low-register voicings, natural pedal detail"),
    (("microtonal string", "string ensemble", "strings"),
     "close-miked microtonal strings, expressive portamento, controlled divisi swells"),
    (("bağlama", "baglama", "saz"),
     "long-neck bağlama, articulated tezene strokes, idiomatic microtonal ornaments"),
    (("darbuka",),
     "natural-skin darbuka, dry dum-tek articulation, hand-played dynamics"),
    (("double-headed davul", "davul"),
     "Turkish double-headed davul, deep mallet pulse and crisp stick accents"),
    (("black sea kemenche", "kemenche", "kemençe"),
     "Black Sea kemenche, agile bow attacks, ornamented horon phrasing"),
    (("tulum",), "tulum with continuous drone pressure and piercing modal lead"),
    (("zurna",), "zurna with focused reed bite, controlled ornaments and short calls"),
    (("clarinet",), "warm G clarinet, breath-led ornaments and microtonal turns"),
    (("analog synthesizer", "synth"),
     "Roland Juno-106, restrained analog pad movement, filtered stereo width"),
    (("organ",), "Hammond B3 through Leslie 122, slow chorale swells"),
    (("cello",), "close-miked cello, legato counterline and restrained bow noise"),
    (("violin",), "close-miked violin, expressive portamento and controlled vibrato"),
)


def technical_instruments(instruments: str, max_items: int = 6) -> list[str]:
    """Translate instrument names into model, technique and placement directions."""
    items = [clean(item) for item in re.split(r"[,;\n]", instruments) if clean(item)]
    detailed = []
    for item in items:
        lower = item.casefold()
        direction = next((text for aliases, text in INSTRUMENT_DIRECTIONS if any(alias in lower for alias in aliases)), "")
        detailed.append(direction or f"{item}, close-miked natural performance with idiomatic articulation")
        if len(detailed) >= max_items:
            break
    return detailed


def _heading_text(heading: str) -> str:
    return heading.strip().strip("[]").strip()


def _stanza_signature(lines: list[str]) -> str:
    words = " ".join(line for line in lines if not line.lstrip().startswith("["))
    return re.sub(r"[^\wçğıöşü]+", " ", words.casefold()).strip()


# Section wording follows the kind of music, so a trap beat or an ambient piece is not
# described with the same "dry studio" language as an acoustic ballad.
TEXTURE_FAMILIES = (
    ("ambient", ("ambient", "soundscape", "drone")),
    ("rap", ("hip-hop", "hip hop", "rap", "trap", "boom bap")),
    ("electronic", ("house", "techno", "trance", "electronic", "electronica", "synthwave", "garage",
                    "drum and bass", "dubstep", "bass music", "lo-fi", "amapiano", "edm")),
    ("rock", ("metal", "hard rock", "rock", "punk", "grunge")),
    ("orchestral", ("cinematic", "soundtrack", "neoclassical", "classical", "orchestral", "chamber", "film score")),
    ("arabesk", ("arabesk", "arabesque", "fantezi")),
    ("folk", ("anatolian", "turkish folk", "türkü", "halay", "karadeniz", "black sea", "horon", "roman",
              "karsilama", "klasik türk", "turkish classical", "folk", "country", "bluegrass")),
    ("acoustic", ("acoustic", "akustik", "jazz", "blues", "bossa", "singer-songwriter", "unplugged")),
)

TEXTURE_TAILS = {
    "band": dict(intro="clean studio image, motif established with controlled dynamics",
                 verse="close vocal presence, natural breath detail",
                 chorus="hook doubled with controlled saturation",
                 keep="preserve natural breath and transient detail"),
    "acoustic": dict(intro="natural room image, motif established with unhurried dynamics",
                     verse="natural breath and instrument transients remain audible",
                     chorus="fuller ensemble with warm natural saturation",
                     keep="preserve natural breath and transient detail"),
    "folk": dict(intro="natural acoustic recording, modal motif stated plainly",
                 verse="woody transients, ornamented phrasing, restrained percussion",
                 chorus="ensemble answers the melody with clear rhythmic accents",
                 keep="keep ornaments clear and the pulse steady"),
    "arabesk": dict(intro="dramatic string-led introduction, modal motif stated with feeling",
                    verse="intimate vocal over sparse accompaniment",
                    chorus="lush strings swell around the vocal, controlled dramatic crescendo",
                    keep="keep ornamented phrasing and a warm vocal presence"),
    "rap": dict(intro="tight dry pocket, motif established with room for the flow",
                verse="dry forward vocal flow, crisp consonants, clear low end",
                chorus="hook widened with layered doubles and a firm low end",
                keep="keep the flow intelligible and the low end controlled"),
    "electronic": dict(intro="filtered motif introduction, controlled low end",
                       verse="restrained groove, centered vocal, tight sub bass",
                       chorus="wide synth layers, firm low end, driving pulse",
                       keep="keep the groove steady and the low end controlled"),
    "ambient": dict(intro="spacious evolving texture, motif introduced softly with long tails",
                    verse="slow textural movement, sparse phrasing, long spatial tails",
                    chorus="denser layers and wider space, a slow swell rather than a drop",
                    keep="let the texture evolve without abrupt changes"),
    "rock": dict(intro="tight band image, main riff established",
                 verse="restrained guitars, vocal forward, drums locked to the bass",
                 chorus="wide layered guitars, powerful drums, anthemic vocal",
                 keep="keep the band tight and the vocal forward"),
    "orchestral": dict(intro="natural hall depth, theme stated softly",
                       verse="chamber-scale texture, expressive phrasing",
                       chorus="full ensemble swell with wide natural dynamics",
                       keep="keep dynamics natural and phrasing expressive"),
}


def texture_family(genre: str = "", instruments: str = "", production: str = "") -> str:
    """Pick the wording family from the genre first, then the instruments and production notes."""
    for text in (genre, instruments, production):
        lower = clean(str(text)).casefold()
        if not lower:
            continue
        for family, needles in TEXTURE_FAMILIES:
            if any(re.search(r"(?<!\w)" + re.escape(needle) + r"(?!\w)", lower) for needle in needles):
                return family
    return "band"


TEXTURE_FILLS = {
    "band": "short breath and a snare fill",
    "acoustic": "short breath and a light percussion fill",
    "folk": "short breath and a hand-percussion fill",
    "arabesk": "dramatic string rise and a darbuka fill",
    "rap": "bar-ending drum stop and a one-beat vocal pickup",
    "electronic": "filtered riser and a snare roll",
    "ambient": "slow swell and a rising filter sweep",
    "rock": "short breath and a drum fill",
    "orchestral": "string crescendo and a timpani roll",
}

_BUILD = re.compile(r"\b(?:lift\w*|rise|rising|build\w*|crescendo|swell\w*)\b", re.I)
_LOUD = re.compile(r"\b(?:open\w*|anthem\w*|belt\w*|soar\w*|powerful|projection|full-voiced)\b", re.I)
_QUIET = re.compile(r"\b(?:intimate|restrained|soft\w*|breath\w*|close\w*|quiet|gentle|hushed|whisper\w*|sparse|airy)\b", re.I)


def _clause_list(text: str) -> list[str]:
    """Split a comma list and also an 'A and B' pair when both sides are phrases, not a single word."""
    out: list[str] = []
    for piece in re.split(r"\s*[,;]\s*", clean(text)):
        if not piece:
            continue
        left, sep, right = piece.partition(" and ")
        if sep and len(left.split()) >= 2 and len(right.split()) >= 2:
            out.extend((left.strip(), right.strip()))
        else:
            out.append(piece.removeprefix("and ").strip())
    return [item for item in out if item]


def _split_delivery(delivery: str) -> dict[str, list[str]]:
    """Sort vocal-delivery clauses so a chorus-only cue never lands in a verse tag, and the reverse."""
    buckets: dict[str, list[str]] = {"verse": [], "build": [], "chorus": [], "common": []}
    for clause in _clause_list(delivery):
        low = clause.casefold()
        if re.search(r"\b(?:chorus|hook)\b", low):
            key = "chorus"
        elif re.search(r"\bverse\b", low):
            key = "verse"
        elif _BUILD.search(low):
            key = "build"
        else:
            loud, quiet = bool(_LOUD.search(low)), bool(_QUIET.search(low))
            key = "chorus" if loud and not quiet else "verse" if quiet and not loud else "common"
        buckets[key].append(clause)
    return buckets


def _window(items: list[str], start: int, count: int) -> list[str]:
    """`count` items beginning at `start`, wrapping around, so repeated sections show different details."""
    if not items:
        return []
    count = min(count, len(items))
    return [items[(start + i) % len(items)] for i in range(count)]


def _compose(parts: list[tuple[str, bool]], cap: int = 360) -> str:
    """Join clauses; when over `cap`, drop optional clauses from the end first."""
    items = [(clean(text), required) for text, required in parts if clean(text)]
    while len("; ".join(text for text, _ in items)) > cap:
        for index in range(len(items) - 1, -1, -1):
            if not items[index][1]:
                del items[index]
                break
        else:
            break
    return "; ".join(text for text, _ in items)


def _ordinal(number: int) -> str:
    return {1: "first", 2: "second", 3: "third", 4: "fourth"}.get(number, f"{number}th")


# Where a genre family does not take a "burst with strong downbeats" chorus, these replace the wording.
FAMILY_CHORUS = {
    "ambient": dict(head="Slow bloom; denser layers and wider space", extra="gentle pulse, no hard downbeat",
                    final="Final bloom, the fullest layering and widest space", final_extra="slow-swelling vocal layers on the last phrase",
                    bridge_vocal="near-whispered phrasing in open space"),
    "rap": dict(head="Hook section; wider doubles and a firm low end", extra="melodic top line over the beat",
                final="Final hook, the biggest moment; every layer in", final_extra="ad-libs and layered doubles on the last hook",
                bridge_vocal="stripped-back flow over a thin beat"),
    "orchestral": dict(head="Full ensemble swell", extra="theme stated in full with wide dynamics",
                       final="Final tutti climax, the biggest moment", final_extra="theme doubled in the upper strings",
                       bridge_vocal="exposed solo line over a thin texture"),
    "electronic": dict(head="Full-bandwidth lift; wide synth layers", extra="firm sub bass and a driving pulse",
                       final="Final peak, every layer open", final_extra="stacked vocal layers and an opening filter sweep",
                       bridge_vocal="filtered, intimate vocal over a stripped groove"),
}

_RHYTHMIC = re.compile(r"drum|percussion|kick|snare|hi-?hat|808|bass|cajón|cajon|darbuka|davul|def\b|bendir|beat|shaker|tambourine", re.I)


def _section_detail(kind: str, vocal_character: str, vocal_delivery: str,
                    instrument_cues: list[str], rhythm: str, bpm: int,
                    mood: str, arrangement: str, section_index: int, family: str = "band",
                    occurrence: int = 1, total: int = 1) -> str:
    tails = TEXTURE_TAILS.get(family, TEXTURE_TAILS["band"])
    fill = TEXTURE_FILLS.get(family, TEXTURE_FILLS["band"])
    cues = instrument_cues or []
    primary = cues[0] if cues else "sparse close-miked accompaniment"
    secondary = cues[1] if len(cues) > 1 else "restrained rhythm section"
    melodic = [cue for cue in cues if not _RHYTHMIC.search(cue)]
    contrast = melodic[1] if len(melodic) > 1 else (melodic[0] if melodic else "a single sustained voice")
    pulse = f"{clean(rhythm)} at {bpm} BPM" if bpm else clean(rhythm)
    character = _clause_list(vocal_character)
    delivery = _split_delivery(vocal_delivery)
    sung = "instrumental" not in f"{vocal_character} {vocal_delivery}".casefold() and "no sung vocals" not in vocal_delivery.casefold()
    later = occurrence > 1
    final = kind == "chorus" and total > 1 and occurrence == total
    if kind == "intro":
        return _compose([(pulse, True), (primary, True), (secondary, False), (tails["intro"], True)])
    if kind == "verse":
        vocal = ", ".join(character[:3] + _window(delivery["verse"] + delivery["common"], (occurrence - 1) * 2, 3))
        if not later:
            return _compose([("Restrained dynamics", True), (pulse, False), (mood, False), (vocal, True),
                             (f"{primary} up front, sparse backing", True), (tails["verse"], True)])
        others = [cue for cue in melodic if cue != primary] or melodic
        joiner = others[(occurrence - 2) % len(others)] if others else secondary
        return _compose([(f"{_ordinal(occurrence).capitalize()} verse, same groove with more presence", True),
                         (f"{joiner} joins as a light countermelody", True), (vocal, True),
                         (f"with {primary} underneath", False), (tails["verse"], True), (pulse, False)])
    if kind == "pre":
        vocal = ", ".join(["elastic vocal timing", "consonants forward"] + _window(delivery["build"] + delivery["common"], occurrence - 1, 1)) if sung else "melodic line rising"
        lift = "lifts higher and hints at the chorus harmony" if later else "enters gradually"
        return _compose([("Gradual crescendo; tighter subdivision and rising register", True),
                         (f"{secondary} {lift}", True), (vocal, True), (fill, True)])
    if kind == "chorus":
        lead = ", ".join(cues[:4 if final else 3]) or primary
        vocal = ", ".join(character[:2] + delivery["chorus"] + delivery["build"][:1] + _window(delivery["common"], occurrence - 1, 1)) if sung else "lead melody stated in full"
        special = FAMILY_CHORUS.get(family, {})
        if final:
            head = special.get("final", "Final chorus, the biggest moment; every layer in, widest stereo field")
            extra = (special.get("final_extra", "stacked harmonies and ad-libs on the last phrase") if sung
                     else "lead melody doubled an octave up")
        elif later:
            head = f"{_ordinal(occurrence).capitalize()} chorus, same hook, wider and fuller than the first"
            extra = "added harmony layer on the hook" if sung else "added counter-melody layer"
        else:
            head = special.get("head", "Dynamic burst; full-spectrum arrangement and wider stereo field")
            extra = special.get("extra", "strong downbeats, clear expressive lead phrasing")
        return _compose([(head, True), (lead, True), (vocal, False), (extra, True), (tails["chorus"], True)], cap=380)
    if kind == "bridge":
        vocal = FAMILY_CHORUS.get(family, {}).get("bridge_vocal", "intimate, exposed vocal with space around it") if sung else "exposed lead phrasing"
        answer = next((cue for cue in cues if cue != contrast), "")
        return _compose([("Contrasting break", True), (f"main motif carried by {contrast}", True),
                         (f"{answer} answers sparsely" if answer else "", False), ("reduced texture, harmonic tension", True),
                         (vocal, False), ("rebuild toward the final chorus", True)])
    return _compose([("Gradually reduce the arrangement", True), (f"strip back to {primary}", True),
                     ("final phrase sung softly" if sung else "final phrase played softly", False),
                     ("resolve the main motif and allow a natural final decay", True)])


MID_CUES = {
    "intro": ("{inst} states the motif alone", "air before the first vocal entry"),
    "verse": ("{inst} answers the vocal phrase", "vocal stays close, pulse steady", "{inst} adds a light counter-phrase"),
    "pre": ("{inst} starts to rise", "consonants tighten, volume creeps up"),
    "chorus": ("{inst} lifts the hook", "vocal doubled on the hook line", "harmony opens under the lead"),
    "bridge": ("{inst} holds one sustained line", "space opens around the vocal"),
    "outro": ("{inst} plays the motif once more", "vocal fades into the room"),
}

_TRANSITIONS = {
    ("intro", "verse"): "settle into the first verse",
    ("verse", "chorus"): "tension lifts into the chorus",
    ("verse", "pre"): "rhythm tightens into the pre-chorus",
    ("verse", "verse"): "short instrumental turnaround, same groove",
    ("verse", "bridge"): "pull back for the bridge",
    ("pre", "chorus"): "land the chorus downbeat together",
    ("chorus", "verse"): "hook echoes fade, drop back to the verse groove",
    ("chorus", "chorus"): "hold the energy with a one-beat stop before the repeat",
    ("chorus", "bridge"): "strip down to the motif for the bridge",
    ("chorus", "outro"): "let the final chord ring into the outro",
    ("chorus", "pre"): "drop back and tighten into the next pre-chorus",
    ("bridge", "chorus"): "rebuild tension, {fill}, then land the final chorus",
    ("bridge", "verse"): "return to the verse groove with a clear break",
    ("verse", "outro"): "resolve the last phrase into the outro",
    ("bridge", "outro"): "resolve the motif into the outro",
    ("pre", "verse"): "release the tension back into the verse",
}
_TRANSITION_DEFAULT = {
    "intro": "settle into the first verse", "verse": "add subtle rhythmic lift", "pre": "{fill}",
    "chorus": "double the hook and sustain the final phrase", "bridge": "rebuild tension toward the next section",
    "outro": "allow the last note and room tail to decay",
}


def _transition(kind: str, next_kind: str, family: str) -> str:
    fill = TEXTURE_FILLS.get(family, TEXTURE_FILLS["band"])
    text = _TRANSITIONS.get((kind, next_kind)) or _TRANSITION_DEFAULT.get(kind, "")
    return text.format(fill=fill)


def scrub_excluded_tag(line: str, excluded) -> str:
    """Drop clauses that name an excluded instrument from a generated [Section: ...] tag."""
    stripped = line.strip()
    match = re.fullmatch(r"\[([^:\]]+):\s*(.*)\]", stripped)
    if not match:
        if re.fullmatch(r"\[[^]]+\]", stripped) and is_blocked(stripped, excluded):
            cleaned = scrub_excluded(stripped[1:-1], excluded)
            return f"[{cleaned}]" if cleaned else ""
        return line
    head, body = match.groups()
    cleaned = scrub_excluded(body, excluded)
    return f"[{head}: {cleaned}]" if cleaned else f"[{head}]"


def _with_energy(details: str, kind: str, section_energy) -> str:
    value = (section_energy or {}).get(kind)
    return details if value is None else f"{details}; {energy_phrase(value)}"


def build_lyrics_prompt(lyrics: str, vocal_character: str, vocal_delivery: str,
                        arrangement: str = "", line_cues: bool = True,
                        compact: bool = False, meter_cue: str = "",
                        song_traffic: str = "", instruments: str = "",
                        rhythm: str = "", bpm: int = 0, mood: str = "",
                        production: str = "", genre: str = "", section_energy=None) -> str:
    """Insert section and performance cues while preserving each lyric line exactly."""
    raw = lyrics.strip()
    if not raw:
        return ""
    family = texture_family(genre, instruments, production)
    keep_cue = TEXTURE_TAILS[family]["keep"]
    stanzas = re.split(r"\n\s*\n", raw)
    stanza_lines = [stanza.splitlines() for stanza in stanzas]
    signatures = [_stanza_signature(lines[1:] if lines and re.fullmatch(r"\[[^]]+\]", lines[0].strip()) else lines)
                  for lines in stanza_lines]
    repeated = {signature for signature in signatures if signature and signatures.count(signature) > 1}
    instrument_cues = [clean(item) for item in instruments.split(",") if clean(item)]

    # First pass: decide each stanza's heading and kind, so a section knows which one it is (2nd verse,
    # final chorus) and what follows it.
    plan = []
    verse_count = chorus_count = 0
    for stanza_index, lines in enumerate(stanza_lines):
        first = lines[0].strip()
        if re.fullmatch(r"\[[^]]+\]", first):
            heading, lyric_lines, kind = first, lines[1:], section_kind(first)
        elif signatures[stanza_index] in repeated:
            chorus_count += 1
            heading, lyric_lines, kind = f"[Chorus {chorus_count}]", lines, "chorus"
        else:
            verse_count += 1
            heading, lyric_lines, kind = f"[Verse {verse_count}]", lines, "verse"
        plan.append((heading, lyric_lines, kind))
    totals: dict[str, int] = {}
    for _, _, kind in plan:
        totals[kind] = totals.get(kind, 0) + 1

    out = []
    if meter_cue:
        out.extend((f"[{meter_cue}]", ""))
    if clean(song_traffic):
        out.extend((f"[SONG FORM: {clean(song_traffic)}]", ""))
    has_intro = any(kind == "intro" for _, _, kind in plan)
    if not compact and not has_intro:
        intro_detail = _section_detail("intro", vocal_character, vocal_delivery, instrument_cues,
                                       rhythm, bpm, mood, arrangement, 0, family)
        out.extend((f"[Intro: {_with_energy(intro_detail, 'intro', section_energy)}]", ""))
    seen: dict[str, int] = {}
    for stanza_index, (heading, lyric_lines, kind) in enumerate(plan):
        seen[kind] = occurrence = seen.get(kind, 0) + 1
        total = totals[kind]
        next_kind = plan[stanza_index + 1][2] if stanza_index + 1 < len(plan) else "outro"
        if compact:
            details = COMPACT_SECTION_CUES[kind]
            if kind == "verse" and occurrence > 1:
                details = "second verse; light countermelody" if occurrence == 2 else "later verse; fuller backing"
            elif kind == "chorus" and total > 1 and occurrence == total:
                details = "final chorus; biggest moment; stacked harmonies"
            elif kind == "chorus" and occurrence > 1:
                details = "full chorus; wider than the first; added harmony"
            if stanza_index == 0:
                vocal_cues = [clip_words(x, size) for x, size in ((vocal_character, 90), (vocal_delivery, 110)) if clean(x)]
                if vocal_cues:
                    details += "; " + "; ".join(vocal_cues)
        else:
            details = _section_detail(kind, vocal_character, vocal_delivery, instrument_cues,
                                      rhythm, bpm, mood, arrangement, stanza_index, family,
                                      occurrence=occurrence, total=total)
        out.append(f"[{_heading_text(heading)}: {_with_energy(details, kind, section_energy)}]")
        mids = MID_CUES.get(kind, MID_CUES["verse"])
        for index, line in enumerate(lyric_lines):
            if line_cues and not compact and index == max(2, len(lyric_lines) // 2) and not line.lstrip().startswith("["):
                cue_index = (stanza_index + 2) % len(instrument_cues) if instrument_cues else 0
                inst = instrument_cues[cue_index] if instrument_cues else "the lead"
                out.append(f"[{mids[(stanza_index + occurrence) % len(mids)].format(inst=inst)}]")
            out.append(line)
        if lyric_lines and not compact:
            closing = _transition(kind, next_kind if kind != "outro" else "", family)
            keep = keep_cue if stanza_index in (0, len(plan) - 1) else ""
            out.append(f"[{'; '.join(x for x in (closing, keep) if x)}]")
        out.append("")
    if not compact:
        outro_detail = _section_detail("outro", vocal_character, vocal_delivery, instrument_cues,
                                       rhythm, bpm, mood, arrangement, len(stanzas), family)
        out.extend((f"[Outro: {_with_energy(outro_detail, 'outro', section_energy)}]", "[End Track]"))
    return "\n".join(out).strip()


def build_prompts(genre: str, rhythm: str, bpm: int, instruments: str, mood: str,
                  vocals: str, production: str, extra: str, preserve: str,
                  lyrics: str = "", vocal_character: str = "", vocal_delivery: str = "",
                  gear: str = "", arrangement: str = "", line_cues: bool = True,
                  has_audio: bool = True, mix_chain: str = "", creativity: str = "Dengeli",
                  rhythm_reference: bool = False, song_traffic: str = "",
                  meter_override: str = "", brief: str = "", include_gear: bool = False,
                  excluded=None, only_selected: bool = False,
                  tradition: str = "", section_energy=None) -> dict:
    genre, instruments, mood, vocals, production, extra = (
        studio_safe(value) for value in (genre, instruments, mood, vocals, production, extra)
    )
    vocal_character, vocal_delivery, arrangement, mix_chain, song_traffic = (
        studio_safe(value) for value in (vocal_character, vocal_delivery, arrangement, mix_chain, song_traffic)
    )
    gear = "\n".join(studio_safe(line) for line in gear.splitlines() if studio_safe(line))
    excluded = list(dict.fromkeys([*forbidden_instruments(brief), *(excluded or ())]))
    if excluded:
        instruments = filter_instruments(instruments, excluded)
        # Alt tür tarifleri enstrüman sayar (ör. "808 bass, piano"); türün adı kalır, ayrıntılar süzülür.
        genre_parts = [part.strip() for part in genre.split(",") if part.strip()]
        if genre_parts:
            genre = ", ".join([genre_parts[0], *(part for part in genre_parts[1:] if not is_blocked(part, excluded))])
        production, extra, mix_chain = (scrub_excluded(value, excluded, ",") for value in (production, extra, mix_chain))
        arrangement = scrub_excluded(arrangement, excluded)
        if song_traffic:
            song_traffic = " > ".join(step for step in re.split(r"\s*>\s*", song_traffic) if not is_blocked(step, excluded))
        gear = "\n".join(line for line in gear.splitlines() if not is_blocked(line, excluded))
    if clean(meter_override):
        meter_style, meter_cue = meter_only_directives(meter_override)
        rhythm_prompt = f"{clean(meter_override)} meter with genre-consistent rhythmic articulation"
    else:
        meter_style, meter_cue = meter_directives(rhythm)
        rhythm_prompt = RHYTHM_TAGS.get(rhythm, clean(rhythm))
    if excluded and is_blocked(rhythm_prompt, excluded):
        # Ritim etiketi yasaklanan bir enstrümanı anıyorsa (ör. davulsuz isteğinde "brushes and soft kick") etiketi sadeleştir.
        trimmed = re.split(r"\s+with\s+", rhythm_prompt)[0]
        rhythm_prompt = trimmed if not is_blocked(trimmed, excluded) else (
            "gentle steady pulse carried by the selected instruments" if only_selected
            else "gentle steady pulse carried by plucked and strummed instruments")
        if is_blocked(rhythm_prompt, excluded):
            rhythm_prompt = "gentle steady pulse carried by the remaining instruments"
    instrumental = any(term in vocals.casefold() for term in ('instrumental', 'no vocals', 'no lead vocal'))
    if instrumental:
        arrangement = re.sub(r'\b(?:lead )?vocal\b', 'lead melody', arrangement, flags=re.I)
        arrangement = arrangement.replace('ad-libs', 'instrumental fills')
    rhythm_block = '; '.join(x for x in (f'{bpm} BPM', meter_style, rhythm_prompt, mood) if clean(x))
    specific_character = vocal_character.replace('focused midrange, natural breath texture, stable pitch center', '').strip(' ,;')
    vocal_block = 'Instrumental performance with a clear lead motif' if instrumental else '; '.join(x for x in (vocals, specific_character, vocal_delivery) if clean(x))
    parts = [(genre, 145), (clean(tradition), 110), (rhythm_block, 190),
             ('Instruments: ' + instruments, 230), (vocal_block, 175),
             ('Arrangement: ' + arrangement if clean(arrangement) else '', 190),
             ('Production: ' + production if clean(production) else '', 160),
             ('Song form: ' + clean(song_traffic) if clean(song_traffic) else '', 160),
             (dynamics_text(section_energy or {}), 100)]
    if include_gear:
        parts.append(('Recording detail: ' + clean(gear) + '; ' + mix_chain, 130))
    direction = clean(extra).removeprefix('Creative direction: ')
    if direction and direction != 'coherent arrangement, memorable melodic motif, natural musical dynamics' and direction not in production:
        parts.append((direction, 150))
    style = join_style_sections(parts, STYLE_LIMIT)
    structured = build_lyrics_prompt(lyrics, vocal_character, vocal_delivery, arrangement, line_cues,
                                     meter_cue=meter_cue, song_traffic=song_traffic,
                                     instruments=instruments, rhythm=rhythm_prompt, bpm=bpm,
                                     mood=mood, production=production, genre=genre, section_energy=section_energy)
    if len(structured) > LYRICS_LIMIT:
        structured = build_lyrics_prompt(lyrics, vocal_character, vocal_delivery, compact=True,
                                         meter_cue=meter_cue, song_traffic=song_traffic,
                                         instruments=instruments, rhythm=rhythm_prompt, bpm=bpm,
                                         mood=mood, production=production, genre=genre, section_energy=section_energy)
    if excluded:
        structured = "\n".join(scrub_excluded_tag(line, excluded) for line in structured.splitlines())
        structured = re.sub(r"\n{3,}", "\n\n", structured)
    if instrumental:
        structured = '[Instrumental]\n' + (f'[{meter_cue}]\n' if meter_cue else '') + '[Arrangement: ' + clip_words(arrangement or 'develop the main motif with contrasting sections', 350) + ']\n[End]'
    raw_lyrics = lyrics.strip()
    lyrics_truncated = False
    if len(structured) > LYRICS_LIMIT and len(raw_lyrics) <= LYRICS_LIMIT:
        meter_prefix = f"[{meter_cue}]\n\n" if meter_cue else ""
        structured = meter_prefix + raw_lyrics if len(meter_prefix) + len(raw_lyrics) <= LYRICS_LIMIT else raw_lyrics
    elif len(structured) > LYRICS_LIMIT:
        marker = "\n[Devam eden sözleri ayrı üretimde kullanın]"
        meter_prefix = f"[{meter_cue}]\n\n" if meter_cue else ""
        body_limit = LYRICS_LIMIT - len(marker) - len(meter_prefix)
        candidate = raw_lyrics[:body_limit]
        line_safe = candidate.rsplit("\n", 1)[0].rstrip() if "\n" in candidate else candidate.rstrip()
        structured = meter_prefix + line_safe + marker
        lyrics_truncated = True
    if has_audio:
        guide = "Referans WAV dosyasını Upload Audio ile yükleyin. "
    else:
        guide = "Ses yüklemesi gerekmez. "
    guide += "Custom modunda Style Prompt'u Styles alanına, Lyrics Prompt'u Lyrics alanına yapıştırın. Teknik ve ekipman tarifleri yaratıcı yönlendirmedir; Suno bunları birebir uygulamayabilir."
    guide += f" Çıktılar Style için {STYLE_LIMIT}, Lyrics için {LYRICS_LIMIT} karakter sınırına göre hazırlanmıştır."
    if "drum" in excluded and has_audio and rhythm_reference:
        guide += " Davulsuz istediğin için ritim referansı yalnızca tempoyu göstermek içindir; Suno'ya yüklemeden önce kısık tutman veya yalnızca Style metnini kullanman daha doğru olur."
    slider_plan = recommend_slider_plan(has_audio, preserve, creativity, rhythm_reference=rhythm_reference)
    sliders = recommend_sliders(has_audio, preserve, creativity, rhythm_reference=rhythm_reference)
    return {"style": style, "lyrics": structured, "sliders": sliders, "slider_plan": slider_plan, "guide": guide,
            "instrumental": instrumental,
            "style_limit": STYLE_LIMIT, "lyrics_limit": LYRICS_LIMIT,
            "lyrics_truncated": lyrics_truncated}
