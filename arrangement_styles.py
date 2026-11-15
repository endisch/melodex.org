"""Different song forms for different musical jobs."""
from __future__ import annotations
import re

from music_direction import is_blocked


def tailor_arrangements(genre, instruments, lyrics, arrangements):
    lower = genre.casefold()
    kind = 'song'
    if not lyrics.strip() and any(word in lower for word in ('ambient', 'soundscape', 'drone')):
        kind = 'ambient'
    elif not lyrics.strip() and any(word in lower for word in ('classical', 'neoclassical', 'klasik', 'cinematic', 'soundtrack')):
        kind = 'score'
    elif any(word in lower for word in ('hip-hop', 'hip hop', 'rap', 'trap')):
        kind = 'rap'
    elif any(word in lower for word in ('house', 'techno', 'trance', 'drum and bass', 'drum & bass', 'dubstep', 'garage')):
        kind = 'electronic'
    elif any(word in lower for word in ('arabesk', 'arabesque', 'fantezi')):
        kind = 'arabesk'
    elif any(word in lower for word in ('metal', 'hard rock', 'punk', 'grunge')) or (
            re.search(r'(?<!\w)rock(?!\w)', lower) and 'soft' not in lower and 'ballad' not in lower):
        kind = 'rock'
    elif any(word in lower for word in ('anatolian', 'türkü', 'turkish folk', 'halay', 'karadeniz', 'black sea', 'horon', 'karsilama', 'roman', 'folk')):
        kind = 'folk'
    elif 'jazz' in lower:
        kind = 'jazz'

    templates = {
        'ambient': [
            ('Motif etrafında', 'Kısa bir motifi yavaşça geliştirir; şarkıyı kalabalıklaştırmadan tanınır kılar.', 'establish a short melodic motif; evolve its harmony and timbre gradually; leave silence between phrases; return to the original motif at the end', 'Motif introduction > Textural development > Harmonic contrast > Motif return > Long decay'),
            ('Dokudan derinliğe', 'İnce bir dokuyla açılır ve katmanları acele etmeden ekler.', 'begin with one sustained texture; introduce a distant melodic line; build density slowly; reserve the widest sound for the late climax; dissolve into the opening texture', 'Sparse texture > Melodic entry > Slow density rise > Late climax > Dissolving coda'),
            ('Boşluk ve karşıtlık', 'Yoğun bölümlerle geniş boşlukları karşılaştırır.', 'contrast a dense evolving passage with near-silence; introduce a new timbre at the midpoint; reconnect it to the main motif; finish with a spacious decay', 'Opening space > Dense passage > Near-silence > New timbre > Motif connection > Decay'),
        ],
        'score': [
            ('Tema ve dönüş', 'Ana temayı tanıtır, geliştirir ve finalde yeniden duyurur.', 'introduce a concise main theme; develop it through changing orchestral colors; contrast the middle section; return to the theme with a clear resolution', 'Theme A > Development > Contrasting Theme B > Theme A return > Coda'),
            ('Sinematik yükseliş', 'Küçük bir motifi, kontrollü bir yükselişle büyük bir finale taşır.', 'begin with a quiet solo motif; layer harmonic support; introduce low rhythmic weight; build toward one late orchestral peak; resolve with a reduced ensemble', 'Solo motif > Harmonic support > Rhythmic foundation > Orchestral peak > Resolution'),
            ('Oda müziği yaklaşımı', 'Enstrümanlar arasında soru ve cevaplarla daha yakın bir anlatım kurar.', 'use a small chamber ensemble; pass the motif between lead instruments; contrast registers and articulation; bring the voices together for a restrained final statement', 'Solo statement > Instrumental answer > Register contrast > Ensemble dialogue > Final statement'),
        ],
        'electronic': [
            ('Kısa ve doğrudan', 'Ana motifi erken duyurur; yükseliş ve drop bölümlerini kısa tutar.', 'reveal the main motif early; build tension with percussion and filtering; deliver a concise drop; use a short contrasting breakdown; return to the motif with a stronger final drop', 'Motif intro 8 bars > Build 8 > Drop 16 > Breakdown 8 > Build 8 > Final drop 16 > Outro 8'),
            ('Uzun yükseliş', 'Dans akışını korurken katmanları bölüm bölüm geliştirir.', 'begin with a mix-friendly rhythmic intro; introduce bass and motif separately; build gradually; open a spacious breakdown; return with a full arrangement and controlled low end', 'DJ intro 16 bars > Bass entry 16 > Motif build 16 > Breakdown 16 > Main drop 32 > DJ outro 16'),
            ('Ritim ve doku', 'Ana ritmi, beklenmeyen boşluklar ve farklı dokularla karşılaştırır.', 'use a distinctive rhythmic motif; interrupt the expected drop with one short stop; alternate full bass sections with stripped rhythmic responses; bring the lead motif back in the final section', 'Rhythmic intro > First drop > Stripped response > Stop > Contrasting breakdown > Final drop > Ending'),
        ],
        'rock': [
            ('Riff ve nakarat', 'Tanınır bir riffle açılır; nakaratı gitar katmanlarıyla büyütür.', 'open with a recognizable guitar riff; keep the verse tight with bass and drums; lift the pre-chorus with rising guitar harmony; open the chorus with doubled guitars and a wide vocal; place a concise guitar solo before the final chorus', 'Riff intro 4 bars > Verse 1 16 > Pre-Chorus 8 > Chorus 8 > Verse 2 16 > Chorus 8 > Guitar solo 8 > Final Chorus 16 > Outro 4'),
            ('Yükselen gerilim', 'Sade bir başlangıçtan her bölümde biraz daha fazla enerjiye ilerler.', 'begin with a clean guitar and lead vocal; bring in the rhythm section at the first chorus; add distortion in the second verse; reserve the largest guitar layer for the final chorus; end on a sustained chord', 'Clean intro 8 bars > Verse 1 16 > Chorus 8 > Verse 2 16 > Pre-Chorus 8 > Chorus 16 > Bridge 8 > Final Chorus 16 > Ring-out ending'),
            ('Köprüde kırılma', 'Akışı bir köprüde keskin biçimde değiştirip finale güçlü dönüş yapar.', 'keep verses driven by bass and drums; strip the bridge to one guitar and voice; rebuild with a drum fill into the final chorus; keep the main riff returning between sections', 'Riff intro 4 bars > Verse 1 16 > Chorus 8 > Verse 2 16 > Chorus 8 > Stripped Bridge 8 > Build 4 > Final Chorus 16 > Outro 4'),
        ],
        'folk': [
            ('Saz önde', 'Ezgiyi ana çalgı ve vokalle öne çıkarır; ritmi doğal tutar.', 'open with an unaccompanied lead instrument phrase; introduce the vocal with sparse percussion; let the refrain answer with ensemble accents; add a short instrumental interlude on the lead folk instrument; close by returning to the opening phrase', 'Solo intro > Verse 1 > Refrain > Instrumental interlude > Verse 2 > Refrain > Closing phrase'),
            ('Oyun havası ivmesi', 'Sabit bir oyun vuruşuyla başlar; her bölümde ritim katmanı ekleyerek coşar.', 'start on a steady dance pulse; add percussion layers with each verse; use call and response between the lead instrument and the vocal; give the final refrain the full ensemble', 'Dance intro 8 bars > Verse 1 > Refrain > Verse 2 > Instrumental call and response > Refrain > Final refrain with full ensemble'),
            ('Anlatı ve dönüş', 'Hikâyeyi sade bir eşlikle anlatır, nakaratta topluluğu açar.', 'tell the verses over a minimal accompaniment; open the refrain with ensemble harmony; contrast one verse with a solo instrumental line; return to the first verse texture for the ending', 'Intro > Verse 1 > Refrain > Verse 2 > Instrumental solo > Refrain > Verse 1 texture return'),
        ],
        'arabesk': [
            ('Dramatik giriş', 'Yaylı ya da saz taksimiyle açılır; vokali sade bir eşlikle öne alır.', 'open with a short string or saz improvisation; bring in the vocal over a sparse accompaniment; swell the strings in the refrain; add a measured instrumental answer between verses; resolve on a long final phrase', 'Taksim intro > Verse 1 > Refrain > Instrumental answer > Verse 2 > Refrain > Bridge > Final refrain > Closing phrase'),
            ('Yükselen dram', 'Sade bir bölümden başlar, nakaratlarda yaylıları büyüterek zirveye çıkar.', 'begin with solo vocal and one melodic instrument; add rhythm and strings from the first refrain; widen the strings and backing vocals for the second refrain; keep the final refrain the largest', 'Sparse intro > Verse 1 > Refrain > Verse 2 > Wider Refrain > Bridge > Final Refrain > Fade of strings'),
            ('Sade ve içli', 'Az enstrümanla duygusal anlatımı ön planda tutar.', 'keep the arrangement intimate; let the vocal carry the melody over saz and soft strings; use one brief instrumental response; end without a large climax', 'Short intro > Verse 1 > Refrain > Verse 2 > Instrumental response > Refrain > Quiet ending'),
        ],
        'jazz': [
            ('Tema ve solo', 'Ana melodiyi bir solo alanı ve tema dönüşüyle tamamlar.', 'state a clear melodic head; leave room for a focused instrumental solo; keep accompaniment responsive; return to the head with a concise ensemble ending', 'Intro > Head > Solo chorus > Head return > Tag ending'),
            ('Küçük topluluk', 'Enstrümanların birbirini dinlediği ferah bir düzen kurar.', 'begin with sparse accompaniment; introduce the melody intimately; let bass and drums interact with the soloist; build intensity through phrasing rather than layers; end with a quiet reprise', 'Sparse intro > Melody > Ensemble dialogue > Dynamic peak > Quiet reprise'),
            ('Soru ve cevap', 'Melodi ve ritim bölümü arasında kısa karşılıklar kullanır.', 'alternate short melodic phrases with ensemble responses; use a contrasting middle passage; allow brief traded solo phrases; reunite the ensemble for the final head', 'Head > Call and response > Contrasting bridge > Traded phrases > Final head'),
        ],
        'rap': [
            ('Hook odaklı', 'Ana cümleyi erken duyurur; verse ve hook arasında net fark bırakır.', 'introduce a brief hook fragment; keep the verse pocket spacious for consonants and flow; make the hook wider and more melodic; return with a more focused second verse and final hook', 'Hook intro 4 bars > Verse 16 > Hook 8 > Verse 16 > Hook 8 > Outro 4'),
            ('Verse boyunca gelişen', 'Ritmi kalabalıklaştırmadan sözlerin enerjisine eşlik eder.', 'start with drums and a minimal motif; add bass under the first verse; introduce small rhythmic changes every four bars; open the hook with supporting harmony; keep the lead vocal in front', 'Intro 4 bars > Verse 16 > Hook 8 > Verse 16 > Breakdown 4 > Final hook 8'),
            ('Kontrastlı beat', 'Aynı şarkı kimliğini koruyarak ikinci bölümde ritmik bir karşıtlık kurar.', 'keep a recognizable melodic motif across both sections; contrast a full first-verse groove with a stripped second-verse pocket; use a short beat switch before the final hook; preserve vocal intelligibility', 'Motif intro > Verse A > Hook > Stripped Verse B > Beat switch > Final hook > Ending'),
        ],
    }
    if kind in templates:
        for item, values in zip(arrangements, templates[kind]):
            item['title'], item['description'], item['arrangement'], item['song_traffic'] = values
    listed = [item.strip() for item in instruments.split(',') if item.strip()]
    # The lead motif belongs to a melodic instrument, not to the drum kit or the bass.
    melodic = [item for item in listed if not is_blocked(item, ('drum', 'percussion', 'darbuka', 'bass', 'bass guitar', 'double bass'))]
    leading = (melodic or listed)[:2]
    if leading:
        for item in arrangements:
            item['arrangement'] = 'Use ' + leading[0] + ' as a recognizable lead motif; ' + item['arrangement']
    return arrangements
