"""Arrangement alternatives, song-form plans, and contextual instrumentation ideas."""

from __future__ import annotations
from arrangement_styles import tailor_arrangements
from music_direction import is_blocked, scrub_excluded

import re
import hashlib


STYLE_PALETTES = (
    (("roman", "karsilama", "karşılama"),
     (("clarinet", "Hızlı süslemeleri taşır ve dans vuruşunu zayıflatmadan zurnaya cevap verir."),
      ("kanun", "Vokal cümlelerinin arasına parlak mikrotonal geçişler ekler."),
      ("hand claps", "Aksak dans vurgularını belirginleştirir.")),
     (("baritone saxophone", "Zurnanın karşısında güçlü ve pes bir karşı melodi oluşturur."),
      ("analog synth drone", "Akustik topluluğun altına modern ve sürekli bir doku ekler."),
      ("vibraphone", "Köprü bölümüne beklenmedik, parlak bir melodik kanca kazandırır."))),
    (("soft rock", "rock ballad", "adult contemporary"),
     (("Hammond B3 organ", "Vokali kapatmadan orta frekansları doldurur ve nakaratı büyütür."),
      ("tambourine", "Backbeat'in üzerinde nakarata hareket ve parlaklık ekler."),
      ("cello", "Duygusal geçişleri odaklı bir pes melodiyle destekler.")),
     (("muted trumpet", "Ana vokale kısa ve sinematik cevaplar verir."),
      ("Mellotron choir", "Vintage genişlik ve beklenmedik rüya benzeri bir renk ekler."),
      ("subtle electronic pulse", "Canlı grup hissini korurken kıtaları modernleştirir."))),
    (("arabesque", "arabesk", "fantezi"),
     (("qanun", "Net ve mikrotonal cevap cümleleri ekler."),
      ("oud", "Kısa süslemelerle akustik omurgayı güçlendirir."),
      ("solo violin", "Nakarata uzanan dramatik karşı melodileri taşır.")),
     (("bass clarinet", "Yaylıların altına koyu ve ahşap karakterli bir karşı ses ekler."),
      ("granular vocal texture", "Modern ve atmosferik bir geçiş dokusu oluşturur."),
      ("electric guitar volume swells", "Orkestra melodisiyle yarışmadan stereo genişlik sağlar."))),
    (("folk", "anatolian", "türkü", "turkish"),
     (("kaval", "Nefesli cevap melodileri ve pastoral bir boşluk hissi ekler."),
      ("frame drum", "Organik pes vurgularla ana ritmi destekler."),
      ("bowed strings", "Cümle sonlarını uzatır ve duygusal hareketi güçlendirir.")),
     (("prepared piano", "Perküsyon karakterli armonik vurgular ekler."),
      ("modular synth drone", "Geleneksel tınıların altında çağdaş bir zemin oluşturur."),
      ("bass clarinet", "Güçlü akustik karaktere sahip koyu bir karşı melodi ekler."))),
    (("electronic", "house", "synthwave", "drum and bass"),
     (("analog arpeggiator", "İleri hareket ve armonik süreklilik sağlar."),
      ("layered hand percussion", "Programlanmış ritmin çevresine insani mikro zamanlama ekler."),
      ("processed electric guitar", "Organik ataklar ve stereo doku kazandırır.")),
     (("bowed cello harmonics", "Synth katmanının üzerinde akustik bir gerilim dokusu kurar."),
      ("bass clarinet", "Nefes karakterli koyu ve sıra dışı bir melodik kanca ekler."),
      ("prepared piano", "Düzensiz ve perküsif vurgular oluşturur."))),
    (("hip-hop", "trap", "boom bap", "r&b", "neo soul"),
     (("Rhodes piano", "Armoniyi sıcak ve kompakt bir orta frekansla destekler."),
      ("muted electric guitar", "Vokali maskelemeden senkoplu cevaplar ekler."),
      ("hand percussion", "Programlanmış davulların çevresine cep ve insani hareket ekler.")),
     (("string quartet stabs", "Melodik kancanın çevresinde dramatik vurgular oluşturur."),
      ("bass clarinet", "Sıra dışı ve koyu bir melodik katman ekler."),
      ("vibraphone", "Parlak ve akılda kalıcı bir karşı motif oluşturur."))),
)

DEFAULT_PALETTE = (
    (("piano", "Armoniyi netleştirir ve bölümler arası geçişleri destekler."),
     ("subtle string ensemble", "İlerleyen bölümlerde duygusal genişlik oluşturur."),
     ("hand percussion", "Ana ritmi değiştirmeden insani hareket ekler.")),
    (("bass clarinet", "Beklenmedik ve koyu bir karşı melodi ekler."),
     ("vibraphone", "Parçaya ayırt edici bir tını imzası kazandırır."),
     ("analog synth drone", "Derinlik ve uzun süreli gerilim oluşturur.")),
)


TEMPO_PROFILES = (
    (("roman", "karsilama"), (132, 124, 142, "Roman / Karşılama / 9-8 (2+2+2+3)"),
     ((116, "Aksak / 9-8 (2+2+2+3)"), (124, "Oyun Havası / 4-4"))),
    (("soft rock", "adult contemporary"), (88, 78, 98, "Soft Rock / 4-4"),
     ((72, "Rock Ballad / 4-4"), (72, "Slow / 6-8"))),
    (("rock ballad",), (74, 66, 84, "Rock Ballad / 4-4"),
     ((88, "Soft Rock / 4-4"), (72, "Slow / 6-8"))),
    (("arabesque", "arabesk", "fantezi"), (78, 68, 90, "Arabesk / 4-4"),
     ((74, "Fantezi / 4-4"), (72, "Slow / 6-8"))),
    (("anatolian rock",), (108, 94, 118, "Anadolu Rock / 4-4"),
     ((88, "Soft Rock / 4-4"), (108, "Türk Aksağı / 5-8 (2+3)"))),
    (("folk", "anatolian", "turkish"), (92, 80, 108, "Türkü / Düz 4-4"),
     ((88, "Semai / 6-8 (3+3)"), (108, "Türk Aksağı / 5-8 (2+3)"))),
    (("house", "electronic"), (124, 116, 130, "Elektronik / House / 4-4"),
     ((116, "Disco / Funk / 4-4"), (110, "Synthwave / 4-4"))),
    (("hip-hop", "boom bap"), (88, 78, 98, "Hip-hop / Boom bap / 4-4"),
     ((76, "Lo-fi / 4-4"), (82, "R&B / Soul / 4-4"))),
    (("trap",), (140, 128, 152, "Trap / Half-time / 4-4"),
     ((88, "Hip-hop / Boom bap / 4-4"), (82, "R&B / Soul / 4-4"))),
    (("r&b", "neo soul"), (82, 72, 94, "R&B / Soul / 4-4"),
     ((76, "Lo-fi / 4-4"), (88, "Hip-hop / Boom bap / 4-4"))),
)

RHYTHM_ALTERNATIVES = {
    "Pop / 4-4": ((94, "Acoustic Pop / 4-4"), (106, "Turkish Pop / 4-4")),
    "Rock / 4-4": ((88, "Soft Rock / 4-4"), (104, "Indie Rock / 4-4")),
    "Soft Rock / 4-4": ((72, "Rock Ballad / 4-4"), (72, "Slow / 6-8")),
    "Rock Ballad / 4-4": ((88, "Soft Rock / 4-4"), (72, "Slow / 6-8")),
    "Indie Rock / 4-4": ((110, "Rock / 4-4"), (94, "Acoustic Pop / 4-4")),
    "Acoustic Pop / 4-4": ((88, "Soft Rock / 4-4"), (72, "Slow / 6-8")),
    "Turkish Pop / 4-4": ((100, "Pop / 4-4"), (96, "Düyek / 8-8")),
    "Arabesk / 4-4": ((74, "Fantezi / 4-4"), (72, "Slow / 6-8")),
    "Fantezi / 4-4": ((78, "Arabesk / 4-4"), (88, "Semai / 6-8 (3+3)")),
    "Anadolu Rock / 4-4": ((110, "Rock / 4-4"), (108, "Türk Aksağı / 5-8 (2+3)")),
    "Türkü / Düz 4-4": ((88, "Semai / 6-8 (3+3)"), (108, "Türk Aksağı / 5-8 (2+3)")),
    "Roman / Karşılama / 9-8 (2+2+2+3)": ((116, "Aksak / 9-8 (2+2+2+3)"), (124, "Oyun Havası / 4-4")),
    "Aksak / 9-8 (2+2+2+3)": ((132, "Roman / Karşılama / 9-8 (2+2+2+3)"), (84, "Zeybek / 9-8 (2+2+2+3)")),
    "Zeybek / 9-8 (2+2+2+3)": ((116, "Aksak / 9-8 (2+2+2+3)"), (88, "Semai / 6-8 (3+3)")),
    "Türk Aksağı / 5-8 (2+3)": ((112, "Devr-i Hindi / 7-8 (3+2+2)"), (116, "Aksak / 9-8 (2+2+2+3)")),
    "Devr-i Hindi / 7-8 (3+2+2)": ((108, "Türk Aksağı / 5-8 (2+3)"), (104, "Curcuna / 10-8 (3+2+2+3)")),
    "Curcuna / 10-8 (3+2+2+3)": ((116, "Aksak / 9-8 (2+2+2+3)"), (96, "Düyek / 8-8")),
    "Semai / 6-8 (3+3)": ((72, "Slow / 6-8"), (92, "Türkü / Düz 4-4")),
    "Düyek / 8-8": ((106, "Turkish Pop / 4-4"), (92, "Türkü / Düz 4-4")),
    "Elektronik / House / 4-4": ((116, "Disco / Funk / 4-4"), (110, "Synthwave / 4-4")),
    "Hip-hop / Boom bap / 4-4": ((76, "Lo-fi / 4-4"), (82, "R&B / Soul / 4-4")),
    "Trap / Half-time / 4-4": ((88, "Hip-hop / Boom bap / 4-4"), (82, "R&B / Soul / 4-4")),
    "R&B / Soul / 4-4": ((76, "Lo-fi / 4-4"), (88, "Hip-hop / Boom bap / 4-4")),
    "Disco / Funk / 4-4": ((124, "Elektronik / House / 4-4"), (106, "Turkish Pop / 4-4")),
    "Reggae / 4-4": ((82, "R&B / Soul / 4-4"), (100, "Pop / 4-4")),
    "Jazz / Swing / 4-4": ((84, "Blues Shuffle / 12-8"), (90, "Vals / 3-4")),
    "Latin / Bossa Nova / 4-4": ((112, "Jazz / Swing / 4-4"), (100, "Pop / 4-4")),
    "Lo-fi / 4-4": ((82, "R&B / Soul / 4-4"), (88, "Hip-hop / Boom bap / 4-4")),
    "Synthwave / 4-4": ((124, "Elektronik / House / 4-4"), (100, "Pop / 4-4")),
    "Drum & Bass / 4-4": ((140, "Trap / Half-time / 4-4"), (124, "Elektronik / House / 4-4")),
    "Ambient / Serbest": ((72, "Slow / 6-8"), (76, "Lo-fi / 4-4")),
}


def _lyric_density(lyrics: str) -> tuple[float, int]:
    lines = [line.strip() for line in lyrics.splitlines() if line.strip() and not line.lstrip().startswith("[")]
    if not lines:
        return 0.0, 0
    vowels = "aeıioöuüAEIİOÖUÜ"
    counts = [len(re.findall(f"[{vowels}]+", line)) for line in lines]
    return round(sum(counts) / len(counts), 1), len(lines)


def _meter_of(rhythm: str) -> str:
    match = re.search(r"(\d+)\s*[-/]\s*(\d+)", rhythm)
    return f"{match.group(1)}/{match.group(2)}" if match else "free"


def _source_equivalent(source_bpm: int, reference_bpm: int) -> int:
    candidates = {source_bpm}
    if source_bpm >= 80:
        candidates.add(round(source_bpm / 2))
    if source_bpm <= 120:
        candidates.add(source_bpm * 2)
    valid = [value for value in candidates if 40 <= value <= 240]
    return min(valid, key=lambda value: abs(value - reference_bpm))


def _varied_alternatives(alternatives, primary_rhythm: str, genre: str):
    used = {_meter_of(primary_rhythm)}
    varied = []
    pool = list(alternatives)
    genre_text = genre.casefold()
    if any(word in genre_text for word in ("turkish", "anatolian", "roman", "arabesque")):
        pool.extend(((88, "Semai / 6-8 (3+3)"), (108, "Türk Aksağı / 5-8 (2+3)"), (96, "Düyek / 8-8")))
    else:
        pool.extend(((72, "Slow / 6-8"), (84, "Blues Shuffle / 12-8"), (90, "Vals / 3-4")))
    for bpm, candidate_rhythm in pool:
        meter = _meter_of(candidate_rhythm)
        if meter not in used:
            varied.append((bpm, candidate_rhythm))
            used.add(meter)
        if len(varied) == 2:
            break
    return tuple(varied)


def _tempo_meter_suggestions(genre: str, mood: str, lyrics: str, rhythm: str, current_bpm: int,
                              source_bpm: int | None = None) -> dict:
    text = genre.casefold()
    profile = next(((primary, alternatives) for aliases, primary, alternatives in TEMPO_PROFILES
                    if any(alias in text for alias in aliases)), None)
    if rhythm:
        spread = 12 if current_bpm < 130 else 16
        primary = (current_bpm, max(40, current_bpm - spread), min(240, current_bpm + spread), rhythm)
        rhythm_alternatives = RHYTHM_ALTERNATIVES.get(
            rhythm, ((max(40, current_bpm - 12), rhythm), (min(240, current_bpm + 10), rhythm)),
        )
        alternatives = ((*profile[1], *rhythm_alternatives) if profile else rhythm_alternatives)
    elif profile:
        primary, alternatives = profile
    else:
        primary, alternatives = (100, 88, 116, "Pop / 4-4"), ((94, "Acoustic Pop / 4-4"), (72, "Slow / 6-8"))
    base, low, high, rhythm = primary
    alternatives = _varied_alternatives(alternatives, rhythm, genre)
    density, line_count = _lyric_density(lyrics)
    adjustment = -6 if density >= 12 else -3 if density >= 9 else 4 if 0 < density < 6 else 0
    mood_text = mood.casefold()
    if any(word in mood_text for word in ("melancholic", "restrained", "dark", "intimate")):
        adjustment -= 2
    elif any(word in mood_text for word in ("festive", "energetic", "propulsive", "playful")):
        adjustment += 3
    source_anchor = _source_equivalent(source_bpm, base) if source_bpm else base
    target = max(low, min(high, round(source_anchor * .7 + base * .3 + adjustment)))
    if line_count:
        analysis = f"{line_count} söz satırında satır başına ortalama {density} hece algılandı."
    else:
        analysis = "Söz girilmediği için öneri tür ve duygu profiline göre hazırlandı."
    density_reason = "Yoğun söz akışı için vokale daha fazla alan bırakır." if density >= 9 else "Sözlerin doğal akışını korurken ritmik hareket sağlar."
    if source_bpm:
        analysis += f" Kaynak ses {source_bpm} BPM; müzikal tempo karşılığı {source_anchor} BPM olarak değerlendirildi."
    suggestions = [{
        "label": "Ana öneri", "bpm": target, "rhythm": rhythm, "meter": _meter_of(rhythm),
        "reason": f"{density_reason} Seçilen tarzı korur ve kaynak kaydın doğal hızına yakın kalır." if source_bpm
                  else f"{density_reason} Türün karakteristik groove yapısını korur.",
    }]
    for index, (alt_bpm, alt_rhythm) in enumerate(alternatives):
        alt_source = _source_equivalent(source_bpm, alt_bpm) if source_bpm else alt_bpm
        adjusted_alt = max(40, min(240, round(alt_bpm * .65 + alt_source * .35 + adjustment * .35)))
        suggestions.append({
            "label": "Alternatif ölçü" if index == 0 else "Ters köşe ölçü",
            "bpm": adjusted_alt, "rhythm": alt_rhythm, "meter": _meter_of(alt_rhythm),
            "reason": (f"Kaynak temponun {alt_source} BPM karşılığını {_meter_of(alt_rhythm)} ölçüde yorumlar; "
                       + ("vokal cümlelerine daha geniş alan verir." if index == 0
                          else "şarkıya belirgin bir ritmik kontrast kazandırır.")
                       + " Ana tarz ve füzyon kimliği değişmez; yalnızca vuruş dağılımı ve ölçü etkilenir.") if source_bpm
                      else ("Vokal cümlelerine farklı bir ölçü içinde daha geniş alan verir." if index == 0
                            else "Aynı fikri farklı bir ölçü ve ritmik karakterle yeniden yorumlar.")
                           + " Ana tarz korunur; öneri yalnızca ölçü ve vuruş karakterini değiştirir.",
        })
    return {"analysis": analysis, "suggestions": suggestions}


def _palette(genre: str):
    text = genre.casefold()
    for aliases, compatible, surprise in STYLE_PALETTES:
        if any(alias in text for alias in aliases):
            return compatible, surprise
    return DEFAULT_PALETTE


def _song_profile(mood: str, lyrics: str, rhythm: str) -> str:
    text = f"{mood} {lyrics}".casefold()
    if any(word in text for word in ("hüzün", "melanch", "özlem", "yalnız", "acı")):
        emotion = "hüzünlü ve içe dönük anlatımı"
    elif any(word in text for word in ("energetic", "festive", "eğlenc", "dans", "coşku")):
        emotion = "hareketli ve dışa dönük enerjisi"
    elif any(word in text for word in ("dark", "karanlık", "gerilim")):
        emotion = "karanlık ve gerilimli atmosferi"
    else:
        emotion = "duygusal akışı"
    density, lines = _lyric_density(lyrics)
    flow = "yoğun söz yapısı" if density >= 9 else "ferah vokal cümleleri" if lines else "enstrümantal alanı"
    return f"Bu şarkının {emotion}, {flow} ve {_meter_of(rhythm)} ölçü akışı için"


def _personalized_items(items, fallback, instruments: str, context: str, profile: str, limit: int = 3):
    existing = instruments.casefold()
    digest = int(hashlib.sha256(context.encode("utf-8")).hexdigest()[:12], 16)
    primary = list(items)
    extra = list(fallback)
    if primary:
        offset = digest % len(primary)
        primary = primary[offset:] + primary[:offset]
    if extra:
        offset = (digest // 7) % len(extra)
        extra = extra[offset:] + extra[:offset]
    pool = [*primary[:2], *extra, *primary[2:]]
    result = []
    seen = set()
    for name, reason in pool:
        key = name.casefold()
        if key in existing or key in seen:
            continue
        result.append({"name": name, "reason": f"{profile} {reason[0].lower() + reason[1:]}", "prompt": name})
        seen.add(key)
        if len(result) == limit:
            break
    return result


def _meter_note(rhythm: str) -> str:
    if any(mark in rhythm for mark in ("5-8", "7-8", "9-8", "10-8", "6-8", "12-8", "3-4", "2-4")):
        return "Keep the selected meter and subdivision unchanged in every section"
    return "Preserve the selected groove while varying density between sections"


def _without_excluded(items, excluded):
    return [item for item in items if not is_blocked(f"{item['name']} {item['prompt']}", excluded)]


def build_creative_plan(genre: str, instruments: str, mood: str, rhythm: str, bpm: int,
                        lyrics: str = "", source_bpm: int | None = None, excluded=(), only_selected: bool = False) -> dict:
    meter_note = _meter_note(rhythm)
    compatible, surprise = _palette(genre)
    context = f"{genre}|{mood}|{lyrics}|{rhythm}|{bpm}"
    profile = _song_profile(mood, lyrics, rhythm)
    arrangements = [
        {
            "id": "hook",
            "title": "Kanca odaklı",
            "description": "Nakaratı erken duyurur; kısa ve tekrar dinlenebilir bir akış kurar.",
            "arrangement": (
                "cold-open with a two-bar hook fragment; compact verse with reduced bass; "
                "eight-bar pre-chorus crescendo; full chorus with doubled hook and wider harmony; "
                "short post-chorus instrumental answer; second verse with added counterline; "
                f"final double chorus with controlled ad-libs; {meter_note}"
            ),
            "song_traffic": (
                "Hook intro 2 bars > Verse 1 12 bars > Pre-Chorus 8 bars > Chorus 8 bars > "
                "Post-Chorus 4 bars > Verse 2 12 bars > Pre-Chorus 4 bars > Chorus 8 bars > "
                "Bridge 8 bars > Final Chorus 16 bars > Outro 4 bars"
            ),
        },
        {
            "id": "dynamic",
            "title": "Katman katman yükselen",
            "description": "Sade başlar, her bölümde yeni bir katman ekleyerek büyük finale ulaşır.",
            "arrangement": (
                "sparse motif-led intro; first verse led by vocal and one harmonic instrument; "
                "introduce bass halfway through the verse; add restrained percussion in the pre-chorus; "
                "first chorus at medium density; second verse with rhythmic counterpoint; textural bridge with a brief drop; "
                f"largest ensemble reserved for the final chorus; {meter_note}"
            ),
            "song_traffic": (
                "Intro 8 bars > Verse 1 16 bars > Pre-Chorus 8 bars > Chorus 8 bars > "
                "Verse 2 16 bars > Pre-Chorus 8 bars > Chorus 8 bars > Breakdown Bridge 8 bars > "
                "Final Chorus 16 bars > Instrumental Outro 8 bars"
            ),
        },
        {
            "id": "surprise",
            "title": "Ters köşe",
            "description": "Beklenmeyen boşluklar, doku değişimi ve kontrast bir köprü kullanır.",
            "arrangement": (
                "begin with an exposed unexpected timbre; enter the first verse without full drums; "
                "use a one-bar ensemble stop before the chorus; contrast the hook with a stripped response; "
                "replace the expected second pre-chorus with an instrumental turn; shift the bridge to half-density; "
                f"return to the final chorus with the surprise instrument as counter melody; {meter_note}"
            ),
            "song_traffic": (
                "Texture Intro 4 bars > Verse 1 16 bars > Stop 1 bar > Chorus 8 bars > "
                "Stripped Hook Response 4 bars > Verse 2 12 bars > Instrumental Turn 8 bars > "
                "Chorus 8 bars > Half-Density Bridge 8 bars > Final Chorus 16 bars > Hard Ending"
            ),
        },
    ]
    arrangements = tailor_arrangements(genre, instruments, lyrics, arrangements)
    if only_selected:
        # Seçilen enstrümanların dışında sürpriz bir ses önerilmez.
        for item in arrangements:
            item["arrangement"] = (item["arrangement"]
                                   .replace("an exposed unexpected timbre", "an exposed solo of the lead instrument")
                                   .replace("the surprise instrument as counter melody", "a solo instrument carrying the counter melody"))
    compatible_items = _personalized_items(compatible, DEFAULT_PALETTE[0], instruments, context + "|compatible", profile)
    surprise_items = _personalized_items(surprise, DEFAULT_PALETTE[1], instruments, context + "|surprise", profile)
    if excluded:
        for item in arrangements:
            item["arrangement"] = scrub_excluded(item["arrangement"], excluded)
            item["song_traffic"] = " > ".join(step for step in re.split(r"\s*>\s*", item["song_traffic"]) if not is_blocked(step, excluded))
        compatible_items = _without_excluded(_personalized_items(compatible, DEFAULT_PALETTE[0], instruments, context + "|compatible", profile, 12), excluded)[:3]
        surprise_items = _without_excluded(_personalized_items(surprise, DEFAULT_PALETTE[1], instruments, context + "|surprise", profile, 12), excluded)[:3]
    if only_selected:
        compatible_items, surprise_items = [], []
    return {
        "arrangements": arrangements,
        "compatible": compatible_items,
        "surprise": surprise_items,
        "only_selected": only_selected,
        "tempo_meter": _tempo_meter_suggestions(genre, mood, lyrics, rhythm, bpm, source_bpm),
        "context": f"{genre}; {mood}; {bpm} BPM; {rhythm}",
    }
