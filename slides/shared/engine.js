(() => {
  const stage = document.getElementById('stage');
  let hint = document.getElementById('hint');
  if (!hint) {
    hint = document.createElement('div');
    hint.id = 'hint';
    document.body.appendChild(hint);
  }
  const params = new URLSearchParams(location.search);
  const TINH = params.get('tinh') === '1';
  if (TINH) document.body.classList.add('tinh');

  const ICON_F1 = '<svg viewBox="0 0 24 24"><path d="M3 16.5L7.5 8h13l-2.2 3.4H10l-1.2 2.1h6.8L13.8 16.5H3z"/></svg>';
  const ICON_CHECK = '<svg viewBox="0 0 24 24"><path d="M5 12.5 10 17.5 19 7"/></svg>';
  const el = (tag, cls, text) => {
    const e = document.createElement(tag);
    if (cls) e.className = cls;
    if (text != null) e.textContent = text;
    return e;
  };
  const nums = v => String(v || '').trim().split(/\s+/).filter(Boolean).map(Number);

  const PRESENTER_META = {
    phuc: { name: 'Nguyễn Hồng Phúc', short: 'NP', cls: 'p-phuc' },
    dung: { name: 'Dương Viết Dũng', short: 'DD', cls: 'p-dung' },
    loc:  { name: 'Lê Văn Lộc', short: 'LL', cls: 'p-loc' },
    truc: { name: 'Trần Lê Trung Trực', short: 'TT', cls: 'p-truc' },
  };

  const slides = [...stage.querySelectorAll('.slide')];
  const labels = slides.map(s => s.dataset.nhan || '');

  function topbar(s) {
    const bar = el('div', 'topbar');
    const brand = el('div', 'brand');
    const logo = el('span', 'logo'); logo.innerHTML = ICON_F1;
    brand.append(logo, el('b', null, 'Formula 1 BI'), el('span', 'sep', '/'), el('span', 'grp', 'Nhóm 7 · HCMUS'));

    const right = el('div', 'topbar-right');
    const pKey = (s.dataset.presenter || '').toLowerCase();
    const pMeta = PRESENTER_META[pKey];
    if (pMeta) {
      const pp = el('div', 'presenter-pill ' + pMeta.cls);
      pp.append(el('span', 'av', pMeta.short), el('small', null, 'Trình bày:'), el('span', null, pMeta.name));
      right.append(pp);
    }

    const pillText = s.dataset.pill || 'Slide thuyết trình';
    const pill = el('div', 'vpill' + (pillText.includes('Phần 2') || pillText.includes('Demo') ? ' p2' : ''));
    pill.append(el('i'), el('span', null, pillText));
    right.append(pill);

    bar.append(brand, right);
    return bar;
  }

  function progress(curIdx) {
    const nav = el('div', 'progress');
    labels.forEach((label, i) => {
      const state = i < curIdx ? 'done' : i === curIdx ? 'now' : 'todo';
      const step = el('div', 'step ' + state);
      const numLabel = slides[i].dataset.id || String(i + 1);
      step.title = `Slide ${numLabel}: ${label}`;
      step.addEventListener('click', ev => { ev.stopPropagation(); go(i, 0); });
      const badge = el('i');
      if (state === 'done') badge.innerHTML = ICON_CHECK;
      else badge.textContent = numLabel;
      step.append(badge);
      if (state === 'now') step.append(el('span', null, label));
      if (i) nav.append(el('span', 'noi' + (i <= curIdx ? ' done' : '')));
      nav.append(step);
    });
    return nav;
  }

  const info = slides.map((s, i) => {
    s.prepend(topbar(s));
    s.append(progress(i));
    let max = 0;
    s.querySelectorAll('[data-s],[data-o],[data-h]').forEach(e => {
      ['s', 'o', 'h'].forEach(k => {
        if (e.dataset[k] != null) max = Math.max(max, ...nums(e.dataset[k]));
      });
    });
    const title = s.querySelector('.hd h2') || s.querySelector('h1');
    const pMeta = PRESENTER_META[(s.dataset.presenter || '').toLowerCase()];
    return {
      max,
      id: s.dataset.id || String(i + 1),
      presenter: pMeta ? pMeta.name : '',
      title: title ? title.textContent.replace(/\s+/g, ' ').trim() : '',
      notes: [...s.querySelectorAll('aside.thoai p')]
    };
  });

  function apply(i, b, base) {
    const s = slides[i];
    const shown = [];
    s.querySelectorAll('[data-s],[data-o]').forEach(e => {
      const on = e.dataset.s != null ? b >= +e.dataset.s : nums(e.dataset.o).includes(b);
      if (on && !e.classList.contains('hien')) shown.push(e);
      if (!on) { e.style.transitionDelay = '0s'; e.classList.remove('hien'); }
    });
    const n = shown.length;
    const st = n > 1 ? Math.min(.07, .48 / (n - 1)) : 0;
    shown.forEach((e, k) => {
      e.style.transitionDelay = (base + k * st).toFixed(3) + 's';
      e.classList.add('hien');
    });
    s.querySelectorAll('[data-h]').forEach(e => e.classList.toggle('hl', nums(e.dataset.h).includes(b)));
    s.querySelectorAll('.focus').forEach(f => f.classList.toggle('has-hl', !!f.querySelector('.hl')));
  }

  function fit() {
    stage.style.setProperty('--k', Math.min(innerWidth / 1920, innerHeight / 1080));
  }
  addEventListener('resize', fit);
  fit();

  let cur = -1, step = 0;
  function go(i, b, replay) {
    i = Math.max(0, Math.min(slides.length - 1, i));
    b = Math.max(0, Math.min(info[i].max, b));
    if (i !== cur || replay) {
      if (cur >= 0) slides[cur].classList.remove('active');
      const s = slides[i];
      s.querySelectorAll('.hien').forEach(e => { e.style.transitionDelay = '0s'; e.classList.remove('hien'); });
      s.classList.remove('active'); void s.offsetWidth; s.classList.add('active');
      cur = i; step = b;
      apply(i, b, TINH ? 0 : .22);
    } else {
      step = b;
      apply(i, b, 0);
    }
    params.set('s', info[cur].id);
    params.set('b', step);
    try { history.replaceState(null, '', '?' + params.toString()); } catch (e) {}
    if (hint.classList.contains('show')) showHint();
    renderNotes();
  }

  const next = () => { if (step < info[cur].max) go(cur, step + 1); else if (cur < slides.length - 1) go(cur + 1, 0); };
  const prev = () => { if (step > 0) go(cur, step - 1); else if (cur > 0) go(cur - 1, info[cur - 1].max); };

  function showHint() {
    const f = info[cur];
    hint.innerHTML = `<b>Slide ${f.id}</b> (${cur + 1}/${slides.length}) · bước ${step}/${f.max}`
      + (f.presenter ? ` · <b>${f.presenter}</b>` : '')
      + '<span class="k">→ / Space</span>bước sau<span class="k">←</span>bước trước<span class="k">↓ ↑</span>đổi slide'
      + '<span class="k">R</span>chạy lại<span class="k">N</span>lời thoại<span class="k">F</span>toàn màn hình<span class="k">H</span>ẩn';
    hint.classList.add('show');
  }

  /* ================= SPEAKER NOTES TELEPROMPTER (N KEY) ================= */
  const NOTES_CSS = `body{margin:0;font:24px/1.55 'Segoe UI',system-ui,sans-serif;background:#EDF2F8;color:#141923}
    header{position:sticky;top:0;background:#0B2A5B;color:#8CC4FF;padding:14px 24px;font-size:17px;display:flex;justify-content:space-between;align-items:center;gap:16px;border-bottom:4px solid #E10600}
    header b{color:#fff;font-weight:700}
    .who{display:inline-block;margin-right:10px;padding:3px 10px;border-radius:999px;background:#E10600;color:#fff;font-size:14px;font-weight:700}
    main{padding:18px 28px 40vh}
    p{margin:0 0 14px;padding:14px 18px;border-radius:14px;background:#fff;color:#7A869A;border:1px solid #D8E2EF}
    p.now{background:#E6F0FB;color:#0B2A5B;border:2px solid #1F6FEB;font-weight:500;box-shadow:0 4px 14px rgba(31,111,235,.15)}
    p.now::before{content:'ĐANG NÓI · ';font-weight:800;color:#E10600;font-size:16px}
    p.sau{color:#4A5568}
    .nav{font-size:14px;color:#CBD6E8;white-space:nowrap}`;
  let notesWin = null;

  function openNotes() {
    if (notesWin && !notesWin.closed) { notesWin.focus(); renderNotes(); return; }
    notesWin = open('', 'f1_bi_nhom7_notes', 'width=800,height=660');
    if (!notesWin) return;
    notesWin.document.write(`<!DOCTYPE html><html lang="vi"><head><meta charset="UTF-8"><title>Lời thoại — F1 BI Nhóm 7</title><style>${NOTES_CSS}</style></head><body><header><div id="t"></div><span class="nav" id="p"></span></header><main id="m"></main></body></html>`);
    notesWin.document.close();
    notesWin.addEventListener('keydown', onKey);
    renderNotes();
  }

  function renderNotes() {
    if (!notesWin || notesWin.closed) return;
    const d = notesWin.document, f = info[cur];
    const t = d.getElementById('t');
    t.innerHTML = '';
    if (f.presenter) {
      const w = d.createElement('span');
      w.className = 'who'; w.textContent = f.presenter;
      t.append(w);
    }
    const bTitle = d.createElement('b');
    bTitle.textContent = `Slide ${f.id} — ${f.title}`;
    t.append(bTitle);

    d.getElementById('p').textContent = `Bước ${step}/${f.max} · bấm → để chuyển`;
    const m = d.getElementById('m');
    m.innerHTML = '';
    let activeEl = null;
    f.notes.forEach(p => {
      const b = +p.dataset.b;
      const c = d.createElement('p');
      c.textContent = p.textContent;
      if (b === step) { c.className = 'now'; activeEl = c; }
      else if (b > step) c.className = 'sau';
      m.append(c);
    });
    if (activeEl) activeEl.scrollIntoView({ block: 'center', behavior: 'smooth' });
  }

  function onKey(e) {
    const k = e.key;
    if (['ArrowRight', ' ', 'PageDown', 'Enter'].includes(k)) { e.preventDefault(); next(); }
    else if (['ArrowLeft', 'PageUp', 'Backspace'].includes(k)) { e.preventDefault(); prev(); }
    else if (k === 'ArrowDown') { e.preventDefault(); go(cur + 1, 0); }
    else if (k === 'ArrowUp') { e.preventDefault(); go(cur - 1, 0); }
    else if (k === 'Home') { e.preventDefault(); go(0, 0); }
    else if (k === 'End') { e.preventDefault(); go(slides.length - 1, info[slides.length - 1].max); }
    else if (k === 'r' || k === 'R') go(cur, 0, true);
    else if (k === 'f' || k === 'F') {
      document.fullscreenElement ? document.exitFullscreen() : document.documentElement.requestFullscreen();
    }
    else if (k === 'h' || k === 'H') {
      hint.classList.contains('show') ? hint.classList.remove('show') : showHint();
    }
    else if (k === 'n' || k === 'N') openNotes();
    else if (/^[1-9]$/.test(k) && +k <= slides.length) go(+k - 1, 0);
  }

  document.addEventListener('keydown', onKey);
  stage.addEventListener('click', e => {
    if (e.target.closest('.progress') || getSelection().toString()) return;
    next();
  });

  let idleT = 0;
  const idle = () => { clearTimeout(idleT); idleT = setTimeout(() => document.body.classList.add('idle'), 2000); };
  document.addEventListener('mousemove', () => { document.body.classList.remove('idle'); idle(); });
  idle();

  const startSlide = Math.max(0, info.findIndex(f => f.id === params.get('s')));
  const startBeat = +(params.get('b') || 0);
  (document.fonts ? document.fonts.ready : Promise.resolve()).then(() => go(startSlide, startBeat), () => go(startSlide, startBeat));
})();
