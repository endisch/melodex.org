(() => {
  'use strict';
  // Alt tür, "Mutlaka olsun" ve "Hariç kalsın" seçimleri üç ayrı sayfada yaşar.
  // Açılır liste yok: her şey sayfa içi düğmelerdir, bu yüzden uygulama içi tarayıcıda da açılır.
  const views = new WeakMap();
  const PAGES = ['sub', 'use', 'avoid'];
  const PAGE_NAME = {use: 'Mutlaka olsun', avoid: 'Hariç kalsın'};
  const fold = value => String(value ?? '').toLocaleLowerCase('tr').replace(/ı/g, 'i').normalize('NFD').replace(/[̀-ͯ]/g, '');
  const q = (w, selector) => w.querySelector(selector);
  const qa = (w, selector) => [...w.querySelectorAll(selector)];

  function init(w, api) {
    const s = {api, page: 'sub', family: '', query: '', lock: null};
    views.set(w, s);
    wireTabs(w, s);
    renderFamilies(w, s);
    renderSubList(w, s);
    renderInstruments(w, s);
    q(w, '[data-sub-search]')?.addEventListener('input', event => {s.query = event.target.value; renderSubList(w, s);});
    q(w, '[data-sub-families]')?.addEventListener('click', event => {
      const button = event.target.closest('[data-family]');
      if (!button) return;
      s.family = button.dataset.family;
      renderFamilies(w, s);
      renderSubList(w, s);
    });
    q(w, '[data-sub-list]')?.addEventListener('click', event => {
      const button = event.target.closest('[data-sub-label]');
      if (button) toggleSub(w, s, button.dataset.subLabel);
    });
    q(w, '[data-sub-clear]')?.addEventListener('click', () => toggleSub(w, s, ''));
    qa(w, '[data-instrument-groups]').forEach(host => host.addEventListener('click', event => {
      const move = event.target.closest('[data-pick-move]');
      if (move) return moveInstrument(w, s, move.dataset.pickMove, host.dataset.instrumentGroups);
      const button = event.target.closest('[data-instrument-id]');
      if (button) pickInstrument(w, s, button.dataset.instrumentId, host.dataset.instrumentGroups);
    }));
    qa(w, '[data-pick-note]').forEach(note => note.addEventListener('click', event => {
      const move = event.target.closest('[data-pick-move]');
      if (move) moveInstrument(w, s, move.dataset.pickMove, note.dataset.pickNote);
    }));
    setPage(w, 'sub');
    paint(w);
  }

  function setPage(w, page) {
    const s = views.get(w);
    if (!s || !PAGES.includes(page)) return;
    s.page = page;
    qa(w, '[data-pick-tab]').forEach(tab => {
      const active = tab.dataset.pickTab === page;
      tab.setAttribute('aria-selected', String(active));
      tab.tabIndex = active ? 0 : -1;
    });
    qa(w, '[data-pick-page]').forEach(panel => {panel.hidden = panel.dataset.pickPage !== page;});
  }

  function wireTabs(w, s) {
    const tabs = qa(w, '[data-pick-tab]');
    tabs.forEach((tab, index) => {
      tab.addEventListener('click', () => setPage(w, tab.dataset.pickTab));
      tab.addEventListener('keydown', event => {
        const last = tabs.length - 1;
        const next = {ArrowRight: index === last ? 0 : index + 1, ArrowLeft: index === 0 ? last : index - 1, Home: 0, End: last}[event.key];
        if (next === undefined) return;
        event.preventDefault();
        setPage(w, tabs[next].dataset.pickTab);
        tabs[next].focus();
      });
    });
  }

  // ---- Alt türler ----
  function subItems(w, s) {
    const {state} = s.api;
    const group = state.genreGroups?.find(item => item.id === s.family);
    const all = group ? group.styles : (state.allGenres || []);
    const query = fold(s.query);
    return query ? all.filter(item => fold(item.label + ' ' + item.prompt).includes(query)) : all;
  }

  function renderFamilies(w, s) {
    const host = q(w, '[data-sub-families]');
    if (!host) return;
    const {state} = s.api;
    host.replaceChildren();
    const make = (id, label, count) => {
      const button = document.createElement('button');
      button.type = 'button';
      button.className = 'mx-chip';
      button.dataset.family = id;
      button.setAttribute('aria-pressed', String(s.family === id));
      button.textContent = label + ' ';
      const small = document.createElement('small');
      small.textContent = count;
      button.appendChild(small);
      host.appendChild(button);
    };
    make('', 'Tümü', (state.allGenres || []).length);
    (state.genreGroups || []).forEach(group => make(group.id, group.label, group.styles.length));
  }

  function renderSubList(w, s) {
    const host = q(w, '[data-sub-list]');
    if (!host) return;
    const items = subItems(w, s);
    const chosen = q(w, '[data-other-genre]')?.value || '';
    host.replaceChildren();
    items.forEach(item => {
      const button = document.createElement('button');
      button.type = 'button';
      button.className = 'mx-chip';
      button.dataset.subLabel = item.label;
      button.setAttribute('aria-pressed', String(item.label === chosen));
      button.textContent = item.label;
      host.appendChild(button);
    });
    if (!items.length) {
      const empty = document.createElement('p');
      empty.className = 'mx-small mx-sub-empty';
      empty.textContent = 'Bu aramayla eşleşen alt tür yok. Başka bir kelime deneyebilir veya tür ailesini Tümü yapabilirsin.';
      host.appendChild(empty);
    }
    const count = q(w, '[data-sub-count]');
    if (count) {
      const group = s.api.state.genreGroups?.find(item => item.id === s.family);
      count.textContent = items.length + ' alt tür' + (group ? ' ' + group.label + ' ailesinde' : '') + (s.query.trim() ? ' aramanla eşleşiyor.' : '.');
    }
  }

  function toggleSub(w, s, label) {
    const select = q(w, '[data-other-genre]');
    if (!select) return;
    select.value = label && select.value !== label ? label : '';
    // main.js bu değişikliği dinler: sonucu sıfırlar ve özeti günceller.
    select.dispatchEvent(new Event('change', {bubbles: true}));
  }

  function paintSub(w, s) {
    const chosen = q(w, '[data-other-genre]')?.value || '';
    qa(w, '[data-sub-label]').forEach(button => button.setAttribute('aria-pressed', String(button.dataset.subLabel === chosen)));
    const box = q(w, '[data-sub-selected]');
    if (box) {
      box.hidden = !chosen;
      const text = q(box, '[data-sub-selected-text]');
      if (text) text.textContent = chosen ? 'Seçili alt tür: ' + chosen : '';
    }
  }

  // ---- Enstrümanlar ----
  function renderInstruments(w, s) {
    const {state} = s.api;
    ['use', 'avoid'].forEach(page => {
      const host = q(w, '[data-instrument-groups="' + page + '"]');
      if (!host) return;
      host.replaceChildren();
      (state.instrumentGroups || []).forEach(group => {
        const box = document.createElement('div');
        box.className = 'mx-instrument-group';
        box.setAttribute('role', 'group');
        box.setAttribute('aria-label', group.label);
        const title = document.createElement('h3');
        title.textContent = group.label;
        const row = document.createElement('div');
        row.className = 'mx-chips';
        group.items.forEach(item => {
          const button = document.createElement('button');
          button.type = 'button';
          button.className = 'mx-chip';
          button.dataset.instrumentId = item.id;
          button.dataset.label = item.label;
          button.dataset.pickMode = page;
          button.setAttribute('aria-pressed', 'false');
          const text = document.createElement('span');
          text.className = 'mx-chip-text';
          text.textContent = item.label;
          button.appendChild(text);
          row.appendChild(button);
        });
        box.append(title, row);
        host.appendChild(box);
      });
    });
  }

  const setsFor = (state, page) => page === 'use'
    ? {own: state.instrumentUse, other: state.instrumentAvoid, otherPage: 'avoid'}
    : {own: state.instrumentAvoid, other: state.instrumentUse, otherPage: 'use'};

  function pickInstrument(w, s, id, page) {
    const {state, invalidate, update} = s.api;
    const {own, other} = setsFor(state, page);
    if (other.has(id)) {
      // Başka sayfada seçili: sessizce karıştırma, nerede olduğunu söyle.
      s.lock = {id, page};
      paint(w);
      return;
    }
    s.lock = null;
    if (own.has(id)) own.delete(id); else own.add(id);
    invalidate(w);
    update(w);
  }

  function moveInstrument(w, s, id, page) {
    const {state, invalidate, update} = s.api;
    const {own, other} = setsFor(state, page);
    other.delete(id);
    own.add(id);
    s.lock = null;
    invalidate(w);
    update(w);
  }

  const labelOf = (state, id) => {
    for (const group of state.instrumentGroups || []) {
      const item = group.items.find(entry => entry.id === id);
      if (item) return item.label;
    }
    return id;
  };

  function paintNote(w, s, page) {
    const note = q(w, '[data-pick-note="' + page + '"]');
    if (!note) return;
    const {state} = s.api;
    const {own, other, otherPage} = setsFor(state, page);
    note.replaceChildren();
    if (s.lock && s.lock.page === page && other.has(s.lock.id)) {
      const label = labelOf(state, s.lock.id);
      note.append(label + ', "' + PAGE_NAME[otherPage] + '" sayfasında seçili. ');
      const move = document.createElement('button');
      move.type = 'button';
      move.className = 'mx-quiet';
      move.dataset.pickMove = s.lock.id;
      move.textContent = 'Buraya taşı';
      note.appendChild(move);
      return;
    }
    s.lock = s.lock && s.lock.page === page ? null : s.lock;
    if (page === 'use') {
      const only = q(w, '[data-instruments-only]');
      note.textContent = own.size
        ? own.size + ' enstrüman mutlaka kullanılacak' + (only && only.checked ? '. Başka enstrüman eklenmez.' : '.')
        : 'Henüz seçim yok. Boş bırakırsan enstrümanları biz öneririz.';
    } else {
      note.textContent = own.size ? own.size + ' enstrüman hiçbir bölümde kullanılmayacak.' : 'Henüz seçim yok.';
    }
  }

  function paint(w) {
    const s = views.get(w);
    if (!s) return;
    const {state} = s.api;
    qa(w, '[data-instrument-id]').forEach(button => {
      const page = button.dataset.pickMode;
      const id = button.dataset.instrumentId;
      const {own, other, otherPage} = setsFor(state, page);
      if (own.has(id)) button.dataset.state = page; else delete button.dataset.state;
      if (other.has(id)) button.dataset.locked = otherPage; else delete button.dataset.locked;
      button.setAttribute('aria-pressed', String(own.has(id)));
      const name = button.dataset.label;
      button.setAttribute('aria-label', name + (own.has(id) ? (page === 'use' ? ', mutlaka olsun' : ', hariç kalsın') : other.has(id) ? ', "' + PAGE_NAME[otherPage] + '" sayfasında seçili' : ''));
    });
    const only = q(w, '[data-instruments-only]');
    if (only) {
      only.disabled = state.instrumentUse.size === 0;
      if (only.disabled) only.checked = false;
    }
    const clear = q(w, '[data-instruments-clear]');
    if (clear) clear.hidden = !state.instrumentUse.size && !state.instrumentAvoid.size;
    const chosen = q(w, '[data-other-genre]')?.value || '';
    const counts = {sub: chosen ? 1 : 0, use: state.instrumentUse.size, avoid: state.instrumentAvoid.size};
    PAGES.forEach(page => {
      const badge = q(w, '[data-pick-count="' + page + '"]');
      if (!badge) return;
      badge.hidden = !counts[page];
      badge.textContent = counts[page];
    });
    paintNote(w, s, 'use');
    paintNote(w, s, 'avoid');
    paintSub(w, s);
    const recap = q(w, '[data-pick-recap]');
    if (recap) {
      const parts = [];
      if (chosen) parts.push('Alt tür: ' + chosen);
      if (state.instrumentUse.size) parts.push('Olsun: ' + [...state.instrumentUse].map(id => labelOf(state, id)).join(', '));
      if (state.instrumentAvoid.size) parts.push('Hariç: ' + [...state.instrumentAvoid].map(id => labelOf(state, id)).join(', '));
      recap.textContent = parts.length ? 'Seçimlerin: ' + parts.join(' · ') : 'Henüz bir seçim yok. İstersen hepsini bize bırakabilirsin.';
    }
  }

  window.melodexPicker = {init, paint, setPage};
})();
