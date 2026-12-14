/* Melodex 2.1 — ayrıntılı ayarlar: makam, usul, vokal tasarımı, füzyon oranı, bölüm enerjisi,
   profiller, deneme günlüğü ve "Yenilikler" kutusu. main.js bu dosyayı önce yüklenmiş bulur ve şu kancaları çağırır:
   init (bootstrap sonrası), fields (form gönderilirken), refresh (ekran güncellenince), recorded (metin hazır olunca). */
(() => {
  'use strict';
  const KEYS = {profiles: 'melodex-profiles-v1', journal: 'melodex-journal-v1', seen: 'melodex-whatsnew-v1'};
  const VERSION = '2.1';
  const MAX_PROFILES = 12, MAX_JOURNAL = 20;
  const USULS = [['Düyek', 'Düyek / 8-8'], ['Semai', 'Semai / 6-8 (3+3)'], ['Türk aksağı', 'Türk Aksağı / 5-8 (2+3)'],
    ['Devr-i Hindi', 'Devr-i Hindi / 7-8 (3+2+2)'], ['Aksak', 'Aksak / 9-8 (2+2+2+3)'], ['Zeybek', 'Zeybek / 9-8 (2+2+2+3)'],
    ['Curcuna', 'Curcuna / 10-8 (3+2+2+3)'], ['Karşılama', 'Roman / Karşılama / 9-8 (2+2+2+3)'], ['Halay', 'Halay / 2-4']];
  const ENERGY_WORDS = ['çok sakin', 'sakin', 'orta', 'güçlü', 'zirve'];
  const blank = () => ({makam: '', register: '', backing: '', timbre: null, ornament: null, ratio: null, energy: {}});
  let craft = blank();
  let catalog = {makams: [], registers: [], backings: [], sections: []};
  let studio = null, view = null;
  const repaint = [];
  let usulButtons = [], ratioControl = null, ratioNote = null, vocalNote = null;
  const expanded = new Set();
  let onlyStarred = false;

  const load = key => { try { const value = JSON.parse(localStorage.getItem(key) || '[]'); return Array.isArray(value) ? value : []; } catch (_) { return []; } };
  const store = (key, list) => { try { localStorage.setItem(key, JSON.stringify(list)); return true; } catch (_) { return false; } };
  const percent = value => (value === null || value === undefined || value === '' || !Number.isFinite(Number(value))) ? null : Math.max(0, Math.min(100, Math.round(Number(value))));
  function el(tag, attrs = {}, ...kids) {
    const node = document.createElement(tag);
    for (const [name, value] of Object.entries(attrs)) {
      if (value === false || value === null || value === undefined) continue;
      if (name === 'text') node.textContent = value; else node.setAttribute(name, value === true ? '' : String(value));
    }
    node.append(...kids.filter(Boolean));
    return node;
  }
  const labelOf = (list, id) => (catalog[list].find(item => item.id === id) || {}).label || id;
  const instrumentLabel = id => { for (const group of studio.state.instrumentGroups) { const item = group.items.find(i => i.id === id); if (item) return item.label; } return id; };
  const changed = () => studio.invalidate(view);
  const say = (message, error = false) => studio.feedback(view, message, error);

  /* ───────── Sunucuya giden alanlar: yalnızca dokunulanlar gönderilir ───────── */
  function fields(w) {
    const out = {};
    if (craft.makam) out.makam = craft.makam;
    if (craft.register) out.vocal_register = craft.register;
    if (craft.backing) out.vocal_backing = craft.backing;
    if (craft.timbre !== null) out.vocal_timbre = craft.timbre;
    if (craft.ornament !== null) out.vocal_ornament = craft.ornament;
    if (craft.ratio !== null && w?.querySelector('[data-fusion]')?.value) out.fusion_ratio = craft.ratio;
    if (Object.keys(craft.energy).length) out.section_energy = {...craft.energy};
    return out;
  }

  function cleanCraft(input = {}) {
    const known = list => new Set(list.map(item => item.id));
    const out = blank();
    if (known(catalog.makams).has(input.makam)) out.makam = input.makam;
    if (known(catalog.registers).has(input.register)) out.register = input.register;
    if (known(catalog.backings).has(input.backing)) out.backing = input.backing;
    out.timbre = percent(input.timbre); out.ornament = percent(input.ornament); out.ratio = percent(input.ratio);
    const sections = known(catalog.sections);
    for (const [key, value] of Object.entries(input.energy || {})) { const n = percent(value); if (sections.has(key) && n !== null) out.energy[key] = n; }
    return out;
  }

  /* ───────── Ayar paneli bileşenleri ───────── */
  function heading(title, hint) { return el('div', {class: 'mx-field-title'}, el('span', {text: title}), hint && el('span', {class: 'mx-small', text: hint})); }

  function chipRow(items, key, onPick) {
    const row = el('div', {class: 'mx-chips', role: 'group'});
    const buttons = items.map(item => {
      const button = el('button', {type: 'button', class: 'mx-chip', 'aria-pressed': 'false', title: item.hint || '', text: item.label});
      button.addEventListener('click', () => { craft[key] = craft[key] === item.id ? '' : item.id; paint(); if (craft[key] && onPick) onPick(item); changed(); });
      row.appendChild(button);
      return [button, item];
    });
    const paint = () => buttons.forEach(([button, item]) => button.setAttribute('aria-pressed', String(craft[key] === item.id)));
    repaint.push(paint); paint();
    return row;
  }

  function slider({id, title, ends, words, get, set, start = 50}) {
    const input = el('input', {type: 'range', id: 'craft-' + id, min: 0, max: 100, step: 1, value: start});
    const output = el('output', {for: 'craft-' + id});
    const reset = el('button', {type: 'button', class: 'mx-quiet', text: 'Otomatiğe bırak'});
    const label = el('label', {for: 'craft-' + id, text: title}, ends && el('span', {text: ends}));
    const node = el('div', {class: 'mx-craft-slider'}, el('div', {class: 'mx-slider-title'}, label, output), input, reset);
    const paint = () => {
      const value = get();
      node.classList.toggle('mx-unset', value === null);
      output.textContent = value === null ? 'Otomatik' : value + ' · ' + words(value);
      reset.classList.toggle('mx-off', value === null);
      input.value = String(value === null ? start : value);
    };
    input.addEventListener('input', () => { set(percent(input.value)); paint(); changed(); });
    reset.addEventListener('click', () => { set(null); paint(); changed(); });
    repaint.push(paint); paint();
    return {node, input};
  }

  function selectVocal(item) {
    const vocal = view.querySelector('[data-vocal]');
    const wanted = item.gender === 'male' ? 'Erkek vokal' : 'Kadın vokal';
    if (vocal && vocal.value !== wanted) { vocal.value = wanted; vocal.dispatchEvent(new Event('change', {bubbles: true})); }
  }

  function build(body) {
    repaint.length = 0;
    const usul = el('div', {class: 'mx-chips', role: 'group', 'aria-label': 'Usul'});
    usulButtons = USULS.filter(([, preset]) => studio.state.presets[preset]).map(([name, preset]) => {
      const button = el('button', {type: 'button', class: 'mx-chip', 'aria-pressed': 'false', title: preset, text: name});
      button.addEventListener('click', () => {
        const rhythm = view.querySelector('[data-rhythm]');
        rhythm.value = preset; rhythm.dispatchEvent(new Event('change', {bubbles: true}));
      });
      usul.appendChild(button);
      return [button, preset];
    });
    vocalNote = el('p', {class: 'mx-small mx-craft-note', hidden: true, text: 'Enstrümantal seçili olduğu için vokal ayarları kullanılmaz.'});
    ratioControl = slider({id: 'ratio', title: 'Karışım oranı', ends: 'ikinci tarz ↔ ana tarz', start: 75,
      words: v => v >= 85 ? 'ana tarza hafif dokunuş' : v >= 60 ? 'kontrollü füzyon' : v >= 40 ? 'eşit karışım' : v >= 15 ? 'ikinci tarz önde' : 'çoğunlukla ikinci tarz',
      get: () => craft.ratio, set: v => { craft.ratio = v; }});
    ratioNote = el('p', {class: 'mx-small mx-craft-note', text: 'Karışım oranı için önce “Tempo ve vokali kendim seçeyim” bölümünden ikinci bir tarz seç.'});
    const energy = el('div', {class: 'mx-craft-grid'}, ...catalog.sections.map(section => slider({id: 'energy-' + section.id, title: section.label,
      words: v => ENERGY_WORDS[Math.min(4, Math.floor(v / 20))], get: () => craft.energy[section.id] ?? null,
      set: v => { if (v === null) delete craft.energy[section.id]; else craft.energy[section.id] = v; }}).node));
    const profileName = el('input', {type: 'text', maxlength: 40, placeholder: 'Profil adı, örneğin Gece popu', 'aria-label': 'Profil adı', class: 'mx-craft-input'});
    const profileSave = el('button', {type: 'button', class: 'mx-secondary', text: 'Ayarları kaydet'});
    profileSave.addEventListener('click', () => saveProfile(profileName));
    profileName.addEventListener('keydown', event => { if (event.key === 'Enter') { event.preventDefault(); saveProfile(profileName); } });
    const reset = el('button', {type: 'button', class: 'mx-quiet', text: 'Bu paneldeki seçimleri sıfırla'});
    reset.addEventListener('click', () => { craft = blank(); paintAll(); changed(); say('Ayrıntılı ayarlar sıfırlandı.'); });
    body.replaceChildren(
      heading('Makam', 'Suno’ya ipucu olarak gider'), chipRow(catalog.makams, 'makam'),
      heading('Usul', 'Ritim ve tempoyu birlikte ayarlar'), usul,
      heading('Vokal tasarımı', 'İsteğe bağlı'),
      chipRow(catalog.registers, 'register', selectVocal),
      el('div', {class: 'mx-craft-grid'},
        slider({id: 'timbre', title: 'Ses tınısı', ends: 'sıcak ↔ parlak', words: v => v < 34 ? 'sıcak, koyu' : v < 67 ? 'dengeli' : 'parlak, havadar', get: () => craft.timbre, set: v => { craft.timbre = v; }}).node,
        slider({id: 'ornament', title: 'Süsleme', ends: 'sade ↔ zengin', words: v => v < 25 ? 'sade' : v < 60 ? 'hafif süslü' : 'zengin süslü', get: () => craft.ornament, set: v => { craft.ornament = v; }}).node),
      el('div', {class: 'mx-field-title'}, el('span', {text: 'Arka vokal'})), chipRow(catalog.backings, 'backing'), vocalNote,
      heading('Füzyon oranı', 'İki tarzı karıştırırken'), ratioControl.node, ratioNote,
      heading('Bölüm planı', 'Her bölümün enerjisi'), energy,
      heading('Profillerim', 'Ayarlarını isimle sakla'),
      el('div', {class: 'mx-craft-save'}, profileName, profileSave),
      el('div', {class: 'mx-profile-list', 'data-profiles': true}),
      el('p', {class: 'mx-small mx-craft-note', text: 'Profil; tarz, tempo, ritim, vokal, enstrüman ve bu paneldeki ayarları saklar. Fikrini ve sözlerini saklamaz.'}),
      el('div', {class: 'mx-actions'}, reset));
    paintAll(); renderProfiles(); refresh();
  }
  const paintAll = () => repaint.forEach(paint => paint());

  /* ───────── Anlık görüntü: profiller ve günlük aynı yapıyı kullanır ───────── */
  function snapshot(withContent) {
    const q = selector => view.querySelector(selector);
    const snap = {
      chip: q('[data-genres] [aria-pressed=true]')?.textContent.trim() || '', other: q('[data-other-genre]')?.value || '',
      fusion: q('[data-fusion]')?.value || '', rhythm: q('[data-rhythm]')?.value || '', tempo: Number(q('[data-tempo]').value),
      vocal: q('[data-vocal]')?.value || '', use: [...studio.state.instrumentUse], avoid: [...studio.state.instrumentAvoid],
      only: Boolean(q('[data-instruments-only]')?.checked), tempoEdited: view.dataset.tempoEdited === 'true', rhythmEdited: view.dataset.rhythmEdited === 'true',
      craft: JSON.parse(JSON.stringify(craft))};
    if (withContent) { snap.brief = q('[data-brief]').value; snap.lyrics = q('[id$="-lyrics"]')?.value || ''; }
    return snap;
  }

  function pick(select, value) {
    if (!select) return;
    select.value = value && [...select.options].some(option => option.value === value) ? value : '';
  }

  function apply(snap) {
    if (!snap || typeof snap !== 'object') return;
    const q = selector => view.querySelector(selector);
    const text = value => typeof value === 'string' ? value : '';
    if (typeof snap.brief === 'string' || typeof snap.lyrics === 'string') {
      const current = q('[data-mode][aria-pressed=true]')?.dataset.mode;
      if (['idea', 'lyrics'].includes(current)) q('[data-mode="' + (snap.lyrics ? 'lyrics' : 'idea') + '"]')?.click();
      q('[data-brief]').value = text(snap.brief); const lyrics = q('[id$="-lyrics"]'); if (lyrics) lyrics.value = text(snap.lyrics);
    }
    [...view.querySelectorAll('[data-genres] button')].find(button => button.textContent.trim() === snap.chip)?.click();
    pick(q('[data-other-genre]'), text(snap.other)); pick(q('[data-fusion]'), text(snap.fusion));
    pick(q('[data-rhythm]'), text(snap.rhythm)); pick(q('[data-vocal]'), text(snap.vocal));
    const tempo = percentTempo(snap.tempo); if (tempo) q('[data-tempo]').value = tempo;
    if (snap.tempoEdited) view.dataset.tempoEdited = 'true'; else delete view.dataset.tempoEdited;
    if (snap.rhythmEdited) view.dataset.rhythmEdited = 'true'; else delete view.dataset.rhythmEdited;
    const use = studio.state.instrumentUse, avoid = studio.state.instrumentAvoid;
    use.clear(); avoid.clear();
    (Array.isArray(snap.use) ? snap.use : []).forEach(id => use.add(String(id)));
    (Array.isArray(snap.avoid) ? snap.avoid : []).forEach(id => { if (!use.has(String(id))) avoid.add(String(id)); });
    studio.syncInstruments(view);
    const only = q('[data-instruments-only]'); if (only) only.checked = Boolean(snap.only) && use.size > 0;
    craft = cleanCraft(snap.craft || {}); paintAll();
    studio.update(view); changed();
  }
  const percentTempo = value => { const n = Math.round(Number(value)); return n >= 40 && n <= 240 ? n : 0; };

  /* ───────── Profiller ───────── */
  function saveProfile(input) {
    const name = input.value.trim().slice(0, 40);
    if (!name) return say('Profile bir ad ver.', true);
    const list = load(KEYS.profiles);
    const index = list.findIndex(item => String(item.name).toLocaleLowerCase('tr') === name.toLocaleLowerCase('tr'));
    if (index < 0 && list.length >= MAX_PROFILES) return say('En fazla ' + MAX_PROFILES + ' profil saklanır. Birini silip yeniden dene.', true);
    const entry = {name, snap: snapshot(false)};
    if (index >= 0) list[index] = entry; else list.push(entry);
    if (!store(KEYS.profiles, list)) return say('Tarayıcı profili saklayamadı. Depolama dolu veya kapalı olabilir.', true);
    input.value = ''; renderProfiles(); say('“' + name + '” profili kaydedildi.');
  }
  function renderProfiles() {
    const host = view.querySelector('[data-profiles]'); if (!host) return;
    const list = load(KEYS.profiles);
    host.replaceChildren(...(list.length ? list.map((item, index) => {
      const use = el('button', {type: 'button', class: 'mx-chip', text: String(item.name)});
      use.addEventListener('click', () => { apply(item.snap); say('“' + item.name + '” profili uygulandı. İstersen ayarları değiştirebilirsin.'); });
      const del = el('button', {type: 'button', class: 'mx-profile-del', 'aria-label': item.name + ' profilini sil', title: 'Profili sil', text: '×'});
      del.addEventListener('click', () => { const next = load(KEYS.profiles); next.splice(index, 1); store(KEYS.profiles, next); renderProfiles(); });
      return el('span', {class: 'mx-profile'}, use, del);
    }) : [el('p', {class: 'mx-small', text: 'Henüz profilin yok.'})]));
  }

  /* ───────── Deneme günlüğü ───────── */
  const dash = value => value === '' || value === null || value === undefined ? '—' : value;
  const when = t => new Date(t).toLocaleString('tr-TR', new Date(t).toDateString() === new Date().toDateString() ? {hour: '2-digit', minute: '2-digit'} : {day: 'numeric', month: 'short', hour: '2-digit', minute: '2-digit'});
  function diffLines(older, newer) {
    const lines = [];
    const add = (label, a, b) => { if (JSON.stringify(a) !== JSON.stringify(b)) lines.push(label + ': ' + dash(a) + ' → ' + dash(b)); };
    add('Tarz', older.other || older.chip, newer.other || newer.chip); add('İkinci tarz', older.fusion, newer.fusion);
    add('Ritim', older.rhythm, newer.rhythm); add('Tempo', older.tempo, newer.tempo); add('Vokal', older.vocal, newer.vocal);
    const names = ids => (ids || []).map(instrumentLabel).join(', ');
    add('Enstrüman', names(older.use), names(newer.use)); add('Olmasın', names(older.avoid), names(newer.avoid));
    const a = older.craft || blank(), b = newer.craft || blank();
    add('Makam', a.makam && labelOf('makams', a.makam), b.makam && labelOf('makams', b.makam));
    add('Ses aralığı', a.register && labelOf('registers', a.register), b.register && labelOf('registers', b.register));
    add('Arka vokal', a.backing && labelOf('backings', a.backing), b.backing && labelOf('backings', b.backing));
    add('Tını', a.timbre, b.timbre); add('Süsleme', a.ornament, b.ornament); add('Karışım oranı', a.ratio, b.ratio);
    catalog.sections.forEach(section => add(section.label + ' enerjisi', (a.energy || {})[section.id], (b.energy || {})[section.id]));
    if (older.brief !== newer.brief) lines.push('Fikir: değişti');
    if (older.lyrics !== newer.lyrics) lines.push('Sözler: değişti');
    return lines;
  }
  function lastUnstarred(list) { for (let i = list.length - 1; i >= 0; i--) if (!list[i].star) return i; return -1; }
  function persist(list) {
    while (list.length > MAX_JOURNAL) list.splice(lastUnstarred(list) >= 0 ? lastUnstarred(list) : list.length - 1, 1);
    for (let tries = 0; tries < 6 && !store(KEYS.journal, list); tries++) { const i = lastUnstarred(list); if (i < 0 || list.length <= 1) break; list.splice(i, 1); }
  }
  function recorded(w, info) {
    try {
      if (!studio) return;
      const snap = snapshot(true), style = String(info?.style || '').slice(0, 1000), list = load(KEYS.journal);
      if (list[0] && JSON.stringify(list[0].snap) === JSON.stringify(snap) && list[0].style === style) return;
      list.unshift({id: Date.now().toString(36) + Math.random().toString(36).slice(2, 6), t: Date.now(), star: false,
        label: [info?.title, snap.other || snap.chip || 'Fikre göre', snap.tempo + ' BPM'].filter(Boolean).join(' · '), snap, style});
      persist(list); renderJournal();
    } catch (_) { /* Günlük yardımcıdır; yazılamazsa üretimi etkilemez. */ }
  }
  function renderJournal() {
    const host = document.querySelector('[data-journal-body]'); if (!host) return;
    const all = load(KEYS.journal), shown = all.filter(entry => !onlyStarred || entry.star);
    const items = shown.map(entry => {
      const older = all[all.indexOf(entry) + 1];
      const star = el('button', {type: 'button', class: 'mx-star', 'aria-pressed': String(Boolean(entry.star)), 'aria-label': 'Yıldızla', title: 'Yıldızla', text: entry.star ? '★' : '☆'});
      star.addEventListener('click', () => { entry.star = !entry.star; persist(all); renderJournal(); });
      const restore = el('button', {type: 'button', class: 'mx-quiet', text: 'Bu ayarlara dön'});
      restore.addEventListener('click', () => { apply(entry.snap); say('Ayarlar geri yüklendi. Aranjman önerilerini yeniden hazırlayabilirsin.'); });
      const diff = el('button', {type: 'button', class: 'mx-quiet', 'aria-expanded': String(expanded.has(entry.id)), text: 'Önceki ile fark'});
      diff.addEventListener('click', () => { if (expanded.has(entry.id)) expanded.delete(entry.id); else expanded.add(entry.id); renderJournal(); });
      const copy = el('button', {type: 'button', class: 'mx-quiet', text: 'Style’ı kopyala'});
      copy.addEventListener('click', async () => { try { await navigator.clipboard.writeText(entry.style || ''); say('Style metni kopyalandı.'); } catch (_) { say('Kopyalama izni verilemedi.', true); } });
      const lines = !older ? ['İlk deneme'] : [...diffLines(older.snap, entry.snap), older.style === entry.style ? 'Style metni aynı' : 'Style metni değişti'];
      return el('li', {class: 'mx-journal-item'}, el('div', {class: 'mx-journal-top'}, star, el('div', {}, el('b', {text: entry.label}), el('span', {class: 'mx-small', text: when(entry.t)}))),
        el('div', {class: 'mx-actions'}, restore, diff, entry.style && copy),
        expanded.has(entry.id) && el('ul', {class: 'mx-journal-diff'}, ...lines.map(line => el('li', {text: line}))));
    });
    const filter = el('button', {type: 'button', class: 'mx-quiet', 'aria-pressed': String(onlyStarred), text: onlyStarred ? 'Tümünü göster' : 'Yalnızca yıldızlılar'});
    filter.addEventListener('click', () => { onlyStarred = !onlyStarred; renderJournal(); });
    const clear = el('button', {type: 'button', class: 'mx-quiet', text: 'Günlüğü temizle'});
    clear.addEventListener('click', () => { if (!all.length || !confirm('Günlükteki tüm denemeler silinsin mi? Yıldızlılar da silinir.')) return; store(KEYS.journal, []); expanded.clear(); renderJournal(); });
    host.replaceChildren(...[
      all.length ? el('ul', {class: 'mx-journal-list'}, ...(items.length ? items : [el('li', {class: 'mx-small', text: 'Yıldızlı deneme yok.'})])) : el('p', {class: 'mx-summary-note', text: 'Aranjman hazırladıkça denemelerin burada birikir. Yıldızla, karşılaştır, istediğin ayara geri dön.'}),
      all.length ? el('div', {class: 'mx-actions mx-journal-foot'}, filter, clear) : null].filter(Boolean));
  }

  /* ───────── Yenilikler kutusu ───────── */
  function wireWhatsNew() {
    const dialog = document.querySelector('[data-whatsnew]'), open = document.querySelector('[data-whatsnew-open]'), badge = document.querySelector('[data-whatsnew-badge]');
    if (!dialog || !open) return;
    const seen = () => { try { return localStorage.getItem(KEYS.seen) === VERSION; } catch (_) { return true; } };
    if (badge) badge.hidden = seen();
    open.addEventListener('click', () => {
      if (typeof dialog.showModal === 'function') dialog.showModal(); else dialog.setAttribute('open', '');
      try { localStorage.setItem(KEYS.seen, VERSION); } catch (_) { /* Rozet bir sonraki açılışta yeniden görünebilir. */ }
      if (badge) badge.hidden = true;
    });
    dialog.addEventListener('click', event => { if (event.target === dialog && dialog.close) dialog.close(); });
  }

  function refresh() {
    if (!studio || !view) return;
    const rhythm = view.querySelector('[data-rhythm]')?.value;
    usulButtons.forEach(([button, preset]) => button.setAttribute('aria-pressed', String(preset === rhythm)));
    const hasFusion = Boolean(view.querySelector('[data-fusion]')?.value);
    if (ratioControl) { ratioControl.input.disabled = !hasFusion; ratioControl.node.classList.toggle('mx-disabled', !hasFusion); }
    if (ratioNote) ratioNote.hidden = hasFusion;
    if (vocalNote) vocalNote.hidden = view.querySelector('[data-vocal]')?.value !== 'Enstrümantal';
  }

  function init(publicCatalog, api) {
    if (studio || !api?.view) return;
    studio = api; view = api.view;
    catalog = {makams: [], registers: [], backings: [], sections: [], ...(publicCatalog || {})};
    const body = view.querySelector('[data-craft-body]');
    if (body && catalog.makams.length) build(body); else view.querySelector('[data-craft]')?.setAttribute('hidden', '');
    renderJournal();
  }

  /* Yenilikler kutusunun işaretlemesi bu betikten sonra geldiği için sayfa bitince bağlanır. */
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', wireWhatsNew); else wireWhatsNew();
  window.melodexCraft = {init, fields, refresh, recorded};
})();
