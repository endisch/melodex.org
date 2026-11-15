"""Turn a plain-language song idea into production-ready technical fields."""

from __future__ import annotations
import re

from prompts import suggest_gear, texture_family
from music_direction import (select_profile, forbidden_instruments, mood_direction, filter_instruments,
                             excluded_for_choice, apply_instrument_choice)


PROFILES = (
    (("karadeniz", "horon"), {
        "genre": "Turkish Black Sea folk, Karadeniz music, horon influence",
        "instruments": "Black Sea kemenche, tulum, davul, zurna, acoustic guitar, fretless bass",
        "production": "energetic close-miked studio ensemble, agile horon pulse, bright bowed lead, punchy acoustic percussion",
    }),
    (("enstrümantal", "instrumental", "vokalsiz"), {
        "genre": "instrumental composition, melodic lead instruments",
        "instruments": "piano, acoustic guitar, expressive lead instrument, warm bass, acoustic drums, subtle strings",
        "production": "detailed studio instrumental production, clear melodic foreground, dynamic ensemble interplay, controlled ambience",
    }),
    (("akustik", "unplugged"), {
        "genre": "acoustic music, organic unplugged arrangement",
        "instruments": "steel-string acoustic guitar, piano, upright bass, brushed acoustic drums, subtle strings",
        "production": "intimate close-miked acoustic studio production, natural transients, warm detailed dynamics",
    }),
    (("roman havası", "roman havasi", "karşılama", "karsilama"), {
        "genre": "Turkish Roman dance, contemporary karsilama, festive folk dance",
        "instruments": "Turkish double-headed davul, zurna, darbuka, acoustic guitar, electric guitar, acoustic drum kit, fretless bass",
        "production": "energetic close-miked studio ensemble, punchy organic percussion, bright zurna presence, rhythmic guitar interplay, warm controlled low end",
    }),
    (("rock ballad", "rock balad"), {
        "genre": "rock ballad, melodic soft rock",
        "instruments": "warm electric guitars, acoustic guitar, melodic bass, acoustic drums, piano, subtle strings",
        "production": "wide emotional rock production, restrained verses, expanding choruses, warm analog dynamics",
    }),
    (("acoustic pop", "akustik pop"), {
        "genre": "acoustic pop, singer-songwriter",
        "instruments": "steel-string acoustic guitar, piano, warm bass, brushed acoustic drums, subtle strings",
        "production": "intimate organic production, clear vocal foreground, natural transients, warm room ambience",
    }),
    (("boom bap", "boom-bap"), {
        "genre": "classic boom bap hip-hop",
        "instruments": "sampled drum break, deep bass, chopped soul sample, electric piano, turntable textures",
        "production": "hard kick and snare pocket, dusty sample texture, centered dry vocal, controlled low end",
    }),
    (("slow / 6-8", "slow 6/8", "yavaş balad", "slow ballad"), {
        "genre": "emotional 6/8 pop ballad",
        "instruments": "piano, acoustic guitar, warm bass, restrained acoustic drums, cinematic strings",
        "production": "slow-building emotional production, intimate verses, broad chorus dynamics, warm plate ambience",
    }),
    (("türk pop", "turkish pop"), {
        "genre": "contemporary Turkish pop",
        "instruments": "acoustic drums, electric bass, acoustic guitar, clean electric guitar, piano, modern synth layers",
        "production": "polished Turkish pop production, vocal-forward balance, punchy organic rhythm section, wide melodic layers",
    }),
    (("halay", "oyun havası", "oyun havasi"), {
        "genre": "festive Anatolian folk dance",
        "instruments": "davul, zurna, bağlama, darbuka, clarinet, electric bass",
        "production": "energetic close-miked folk ensemble, strong dance accents, bright acoustic transients, controlled studio ambience",
    }),
    (("türk aksağı", "turk aksagi", "devr-i hindi", "aksak", "zeybek", "curcuna", "semai", "düyek", "duyek"), {
        "genre": "traditional Turkish rhythmic music, contemporary Anatolian folk",
        "instruments": "bağlama, clarinet, darbuka, davul, fretless bass, acoustic ensemble",
        "production": "organic Turkish ensemble recording, clear usul accents, natural room ambience, controlled modern low end",
    }),
    (("reggae",), {
        "genre": "roots reggae, contemporary reggae",
        "instruments": "one-drop drum kit, deep electric bass, skank guitar, Hammond organ, hand percussion",
        "production": "deep dub-informed low end, spring reverb, tape delay throws, spacious offbeat guitars",
    }),
    (("disco", "funk"), {
        "genre": "disco funk, dance soul",
        "instruments": "tight acoustic drums, syncopated electric bass, wah guitar, clavinet, brass section, string accents",
        "production": "punchy studio rhythm section, crisp transients, warm analog saturation, wide dance-floor mix",
    }),
    (("r&b", "soul"), {
        "genre": "contemporary R&B, neo soul",
        "instruments": "laid-back acoustic drums, warm electric bass, Rhodes piano, clean guitar, subtle analog pads",
        "production": "intimate vocal-forward mix, deep controlled low end, soft transients, warm plate ambience",
    }),
    (("bossa", "latin"), {
        "genre": "bossa nova, contemporary Latin jazz",
        "instruments": "nylon-string guitar, upright bass, brushed drums, piano, shaker, soft percussion",
        "production": "natural intimate room recording, gentle dynamics, warm acoustic detail, restrained stereo image",
    }),
    (("vals", "waltz"), {
        "genre": "contemporary waltz, orchestral pop",
        "instruments": "piano, acoustic guitar, string ensemble, upright bass, brushed drums",
        "production": "flowing three-beat phrasing, expressive dynamics, warm chamber ambience, clear lead vocal",
    }),
    (("synthwave",), {
        "genre": "retro synthwave, cinematic electronic pop",
        "instruments": "analog polysynths, sequenced synth bass, gated electronic drums, arpeggiator, electric guitar",
        "production": "1980s-inspired gated ambience, saturated synths, wide stereo image, punchy modern low end",
    }),
    (("drum & bass", "drum and bass", "dnb"), {
        "genre": "melodic drum and bass",
        "instruments": "chopped breakbeats, sub bass, atmospheric pads, piano motif, textured synthesizers",
        "production": "fast precise breakbeat editing, clean sub extension, wide atmospheres, controlled loud master",
    }),
    (("ambient", "serbest"), {
        "genre": "ambient, cinematic soundscape",
        "instruments": "evolving synthesizer pads, processed piano, bowed textures, sparse percussion, field ambience",
        "production": "deep spatial mix, long evolving reverbs, gentle transients, wide dynamic movement",
    }),
    (("soft rock", "yumuşak rock"), {
        "genre": "soft rock, adult contemporary",
        "instruments": "clean electric guitars, warm acoustic guitar, melodic electric bass, natural acoustic drum kit, subtle Hammond organ",
        "production": "warm analog soft-rock production, wide clean guitars, controlled drum transients, clear vocal-forward mix",
    }),
    (("anadolu rock",), {
        "genre": "Anatolian rock, psychedelic folk rock",
        "instruments": "overdriven electric guitar, bağlama, fretless bass, acoustic drum kit, vintage organ, microtonal strings",
        "production": "1970s-inspired analog saturation, organic room drums, present lead vocal, modern low-end control",
    }),
    (("arabesk", "fantezi"), {
        "genre": "Turkish arabesque, dramatic orchestral pop",
        "instruments": "microtonal string ensemble, bağlama, oud, qanun, fretless bass, darbuka, acoustic drums",
        "production": "lush cinematic strings, intimate vocal foreground, warm plate reverb, controlled dramatic crescendos",
    }),
    (("türkü", "halk müziği", "folk"), {
        "genre": "Anatolian folk, contemporary Turkish folk",
        "instruments": "bağlama, cura, kaval, acoustic percussion, warm fretless bass, subtle string ensemble",
        "production": "natural acoustic recording, woody transients, intimate room ambience, transparent dynamics",
    }),
    (("indie rock", "alternatif rock"), {
        "genre": "indie rock, alternative rock",
        "instruments": "jangly electric guitars, melodic bass guitar, acoustic drums, subtle analog synthesizer",
        "production": "organic band-in-a-room production, textured guitars, punchy dry drums, tasteful tape saturation",
    }),
    (("hard rock", "metal", "sert rock"), {
        "genre": "modern hard rock",
        "instruments": "double-tracked distorted guitars, picked electric bass, powerful acoustic drum kit, atmospheric synth layers",
        "production": "tight high-gain guitars, parallel drum compression, controlled sub bass, energetic modern master",
    }),
    (("rock",), {
        "genre": "contemporary rock",
        "instruments": "electric guitars, electric bass, acoustic drums, subtle organ",
        "production": "organic close-miked studio production, punchy drums, layered guitars, controlled modern master",
    }),
    (("jazz", "blues"), {
        "genre": "contemporary jazz, soul jazz",
        "instruments": "grand piano, upright bass, brushed acoustic drums, warm hollow-body guitar, tenor saxophone",
        "production": "natural studio recording, wide dynamic range, subtle tape saturation, short plate ambience",
    }),
    (("house", "elektronik", "dance", "edm"), {
        "genre": "melodic electronic pop, house",
        "instruments": "analog synthesizer, deep synth bass, four-on-the-floor electronic drums, atmospheric pads, rhythmic arpeggiator",
        "production": "sidechain-controlled low end, crisp transient design, wide stereo synths, polished club-ready mix",
    }),
    (("trap", "rap", "hip hop", "hip-hop"), {
        "genre": "modern hip-hop, melodic trap",
        "instruments": "deep 808 bass, tight kick, layered clap and snare, rapid hi-hats, dark piano, atmospheric pad",
        "production": "hard transient punch, clean sub extension, intimate dry lead vocal, selective delay throws",
    }),
    (("lo-fi", "lofi"), {
        "genre": "lo-fi soul, downtempo",
        "instruments": "dusty drum kit, Rhodes electric piano, mellow electric bass, muted guitar, vinyl texture",
        "production": "gentle tape wow and flutter, softened transients, narrow warm ambience, restrained loudness",
    }),
    (("pop", "modern"), {
        "genre": "contemporary pop",
        "instruments": "acoustic drum kit layered with electronic percussion, warm synth bass, clean electric guitar, piano, subtle string layers",
        "production": "radio-ready vocal-forward production, tight low end, controlled stereo width, clean modern master",
    }),
)

# Longest aliases come first so "perdesiz bass" is not reduced to a generic bass.
INSTRUMENT_ALIASES = (
    (("karadeniz kemençesi", "karadeniz kemencesi", "kemençe", "kemence"), "Black Sea kemenche"),
    (("tulum",), "tulum"),
    (("kontrbas", "kontrabas", "contrabass", "double bass", "upright bass", "akustik bas"), "upright bass"),
    (("synth bas", "synth bass", "sentez bas"), "synth bass"),
    (("derin bas", "deep bass", "sub bas", "sub bass", "808"), "deep 808 bass"),
    (("elektrik piyano", "electric piano", "rhodes"), "Rhodes electric piano"),
    (("perküsyon", "perkusyon", "percussion"), "hand percussion"),
    (("trombon", "trombone"), "trombone"),
    (("obua", "oboe"), "oboe"),
    (("perdesiz bass", "perdesiz bas", "fretless bass"), "fretless bass"),
    (("asma davul",), "Turkish double-headed davul"),
    (("akustik gitar", "acoustic guitar"), "steel-string acoustic guitar"),
    (("elektro gitar", "elektrik gitar", "electric guitar"), "electric guitar"),
    (("darbuka",), "darbuka"),
    (("bateri", "drum kit"), "acoustic drum kit"),
    (("zurna",), "zurna"),
    (("bağlama", "saz"), "bağlama"),
    (("klarnet", "clarinet"), "clarinet"),
    (("kanun", "qanun"), "qanun"),
    (("kaval",), "kaval"),
    (("keman", "violin"), "violin"),
    (("çello", "cello"), "cello"),
    (("piyano", "piano"), "piano"),
    (("akordeon", "accordion"), "accordion"),
    (("saksafon", "saxophone"), "saxophone"),
    (("synth", "sentezleyici"), "analog synthesizer"),
    (("gitar", "guitar"), "guitar"),
    (("bas gitar", "bass guitar", "elektrik bas", "electric bass"), "electric bass"),
    (("davul", "drums"), "acoustic drums"),
    (("yaylı", "yayli", "string ensemble", "strings"), "string ensemble"),
    (("trompet", "trumpet"), "trumpet"),
    (("flüt", "flut", "flute"), "flute"),
    (("ney",), "ney"),
    (("ud", "oud"), "oud"),
    (("arp", "harp"), "harp"),
    (("viyola", "viola"), "viola"),
    (("vibrafon", "vibraphone"), "vibraphone"),
    (("marimba",), "marimba"),
    (("mandolin",), "mandolin"),
    (("org", "organ", "hammond"), "Hammond organ"),
)


SEMANTIC_DIRECTIONS = (
    (("organik", "doğal", "dogal"),
     "organic studio performance, natural timing variation, realistic controlled room response"),
    (("modern", "güncel", "guncel"),
     "modern polished production, precise transient control, focused low end"),
    (("vintage", "retro", "eski kayıt", "eski kayit"),
     "vintage analog coloration, gentle tape saturation, period-authentic dynamics"),
    (("sıcak", "sicak"),
     "warm tonal balance, smooth upper mids, restrained high-frequency edge"),
    (("sinema", "sinematik", "epik"),
     "cinematic scale, broad dynamic arc, layered spatial depth"),
    (("dans", "oynak", "hareketli", "eğlenceli", "eglenceli"),
     "dance-forward momentum, immediate rhythmic hook, strong ensemble energy"),
    (("minimal", "sade", "yalın", "yalin"),
     "minimal arrangement, deliberate negative space, restrained layering"),
    (("akustik",),
     "acoustic-forward texture, natural transients, limited electronic layering"),
    (("davullar doğal", "davul doğal", "dogal davul", "doğal bateri", "dogal bateri"),
     "humanized acoustic drums, unquantized microtiming, natural shell resonance"),
    (("gitarlar sıcak", "gitar sıcak", "sicak gitar", "warm guitar"),
     "rounded guitar tone, smooth pick attack, warm tube-amplifier harmonics"),
)

# Used only when the brief says nothing about how the vocal should sound.
DEFAULT_DELIVERY = {
    "band": "clear diction, intimate verse phrasing, a more open chorus tone and controlled vibrato",
    "acoustic": "clear diction, intimate verse phrasing, a more open chorus tone and controlled vibrato",
    "rap": "rhythmic flow, crisp consonants, a tight pocket and a melodic hook section",
    "electronic": "clean centered phrasing, smooth legato lines and a lifted chorus tone",
    "ambient": "airy sustained phrasing, soft onsets and long breaths",
    "rock": "firm projection, controlled grit and an open anthemic chorus",
    "orchestral": "expressive legato phrasing with wide dynamic shaping",
    "folk": "plain expressive phrasing with idiomatic ornaments",
    "arabesk": "emotive ornamented phrasing with controlled vibrato",
}

ARRANGEMENT_DIRECTIONS = (
    (("sakin başla", "sakin basla", "yavaş başla", "yavas basla", "yumuşak başla", "yumusak basla"),
     "open with sparse instrumentation and restrained dynamics"),
    (("nakaratta yüksel", "nakaratta yuksel", "nakaratta açıl", "nakaratta acil", "güçlü nakarat", "guclu nakarat"),
     "expand into a high-impact chorus with wider voicing and stronger downbeats"),
    (("giderek yüksel", "giderek yuksel", "kademeli yüksel", "kademeli yuksel", "crescendo"),
     "build through a controlled long-form crescendo"),
    (("ani dur", "kesik", "staccato"),
     "use tight staccato stops and coordinated ensemble breaks"),
    (("solo",),
     "feature a concise melodic solo that develops the main motif"),
    (("köprü", "kopru", "bridge"),
     "use a harmonically contrasting bridge before the final chorus"),
)

VOCAL_CHARACTER_DIRECTIONS = (
    (("boğuk", "boguk", "dumanlı", "dumanli", "smoky"), "smoky timbre, dark upper harmonics"),
    (("çatallı", "catalli", "raspy", "pürüzlü", "puruzlu"), "controlled rasp, textured upper midrange"),
    (("ince", "tiz"), "light upper-register focus, agile head resonance"),
    (("kalın", "kalin", "pes", "bariton", "baritone"), "low tessitura, full chest resonance"),
    (("parlak", "bright"), "bright forward resonance, crisp articulation"),
    (("nefesli", "breathy"), "audible breath texture, soft onset, intimate proximity"),
)

VOCAL_DELIVERY_DIRECTIONS = (
    (("fısılt", "fisilt", "whisper"), "close-mic near-whisper verses, controlled breath noise"),
    (("güçlü", "guclu", "sert", "powerful"), "firm chest-dominant projection, controlled chorus belt"),
    (("sakin", "yumuşak", "yumusak", "soft"), "restrained legato phrasing, soft consonants, gradual dynamic lift"),
    (("duygusal", "hüzün", "huzun", "özlem", "ozlem"), "emotionally weighted phrasing, measured vibrato, deliberate breath placement"),
    (("konuşur gibi", "konusur gibi", "spoken"), "speech-led phrasing, precise rhythmic placement, minimal vibrato"),
)


def _matched_directions(text: str, rules) -> list[str]:
    return [technical for aliases, technical in rules if any(alias in text for alias in aliases)]


def _unique_join(values: list[str], separator: str = ", ") -> str:
    unique = []
    seen = set()
    for value in values:
        value = value.strip(" ,;")
        key = value.casefold()
        if value and key not in seen:
            unique.append(value)
            seen.add(key)
    return separator.join(unique)


def extract_instruments(text: str) -> str:
    """Return instruments explicitly requested in a plain-language description."""
    found = []
    for aliases, technical_name in INSTRUMENT_ALIASES:
        for alias in aliases:
            pattern = r'(?<!\w)' + re.escape(alias) + r'(?:lar|ler|ları|leri|larla|lerle|ın|in|un|ün|ı|i|u|ü|yla|yle|da|de|ta|te|ya|ye|s)?(?!\w)'
            match = re.search(pattern, text)
            if match:
                found.append((match.start(), match.end(), technical_name))
    # A specific name such as acoustic guitar or fretless bass wins over its substring.
    accepted = []
    for item in sorted(found, key=lambda item: (-(item[1] - item[0]), item[0])):
        if not any(item[0] < other[1] and other[0] < item[1] for other in accepted):
            accepted.append(item)
    accepted.sort(key=lambda item: item[0])
    ordered = []
    for _, _, name in accepted:
        if name not in ordered:
            ordered.append(name)
    return ", ".join(ordered)


def expand_brief(brief: str, rhythm: str, bpm: int, genre_hint: str = "", has_lyrics: bool = False,
                 use=(), avoid=(), only: bool = False) -> dict[str, str]:
    text = " ".join(str(brief).strip().split())
    lower = text.casefold()
    result = select_profile(text, rhythm, PROFILES, genre_hint)
    chosen = bool(use or avoid)
    blocked = excluded_for_choice(text, list(use), list(avoid), only) if chosen else forbidden_instruments(text)
    requested_instruments = filter_instruments(extract_instruments(lower), blocked)
    if requested_instruments:
        result["instruments"] = requested_instruments
    elif blocked:
        result["instruments"] = filter_instruments(result["instruments"], blocked)
        if not result["instruments"]:
            result["instruments"] = "warm synthesizer chords" if "piano" in blocked else "piano"
    result["instrument_notes"] = []
    if chosen:
        base = requested_instruments or result["instruments"]
        listed, notes = apply_instrument_choice(base, list(use), only, blocked, keep=requested_instruments)
        result["instrument_notes"] = notes
        if listed:
            result["instruments"] = listed
        elif only:
            result["instruments"] = "warm natural acoustic ensemble"
    result["excluded"] = blocked
    mood = mood_direction(text)

    female_voice = re.search(r"(?<!\w)(?:kadın\w*|kız\w*|female|soprano|alto|mezzo)(?!\w)", lower)
    male_voice = re.search(r"(?<!\w)(?:erkek\w*|male|tenor|bariton\w*|baritone)(?!\w)", lower)
    if re.search(r"(?<!\w)(?:düet\w*|duet\w*)(?!\w)", lower) or (female_voice and male_voice):
        vocal = "contrasting male and female duet vocals"
    elif female_voice:
        vocal = "expressive female lead vocal"
    elif male_voice:
        vocal = "expressive male lead vocal"
    elif any(word in lower for word in ("enstrümantal", "instrumental", "vokalsiz")):
        vocal = "instrumental, no lead vocal"
    elif result.get("instrumental_default") and not has_lyrics:
        vocal = "instrumental, no vocals"
    else:
        vocal = "warm expressive lead vocal"

    delivery_parts = _matched_directions(lower, VOCAL_DELIVERY_DIRECTIONS)
    delivery = _unique_join(delivery_parts) if delivery_parts else DEFAULT_DELIVERY.get(
        texture_family(result.get("genre", ""), result.get("instruments", "")), DEFAULT_DELIVERY["band"])

    if any(word in lower for word in ('ingilizce', 'english')):
        delivery += ', clear English diction'
    elif any(word in lower for word in ('türkçe', 'turkish')):
        delivery += ', clear Turkish diction'
    if 'instrumental' in vocal:
        delivery = 'expressive instrumental phrasing and clear melodic development'

    character_parts = ["focused midrange", "natural breath texture", "stable pitch center"]
    character_parts.extend(_matched_directions(lower, VOCAL_CHARACTER_DIRECTIONS))
    vocal_character = _unique_join(character_parts)

    requested_arrangement = _matched_directions(lower, ARRANGEMENT_DIRECTIONS)
    arrangement_parts = list(requested_arrangement)
    arrangement_parts.extend((
        f"clear sectional arc at {bpm} BPM",
        "bass and percussion locked to the selected meter and subdivision",
    ))
    if not requested_arrangement:
        arrangement_parts.extend((
            "restrained verse texture",
            "progressive pre-chorus lift",
            "full chorus",
            "contrasting bridge",
            "resolved final cadence",
        ))
    arrangement = _unique_join(arrangement_parts, "; ")

    semantic_parts = _matched_directions(lower, SEMANTIC_DIRECTIONS)
    creative_direction = _unique_join(semantic_parts, "; ") or (
        "coherent arrangement, memorable melodic motif, natural musical dynamics"
    )
    if semantic_parts:
        result["production"] = _unique_join([result["production"], *semantic_parts])

    result.update({
        "mood": mood,
        "vocals": vocal,
        "vocal_character": vocal_character,
        "vocal_delivery": delivery,
        "arrangement": arrangement,
        "mix_chain": "balanced low end, clear melodic foreground, controlled transients and natural dynamic contrast",
        "extra": "Creative direction: " + creative_direction,
    })
    result["gear"] = suggest_gear(result["instruments"], vocal)
    return result
