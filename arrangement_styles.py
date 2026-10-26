"""Different song forms for different musical jobs."""
from __future__ import annotations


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
    leading = [item.strip() for item in instruments.split(',') if item.strip()][:2]
    if leading:
        for item in arrangements:
            item['arrangement'] = 'Use ' + leading[0] + ' as a recognizable lead motif; ' + item['arrangement']
    return arrangements
