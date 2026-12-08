// Automatic show with subtitles (owner 2026-12-08 20:52): the slides advance by themselves and the speaker notes of
// notes.md appear one short subtitle at a time, each for its reading time (150 words a minute, at least 2.2 s).
// Off by default: the deck works exactly as before (manual presenting). A or the small button top left = on / off;
// while on: Space = pause / play, right / left arrow = next / previous subtitle.
(function () {
  if (/presenter|preview/.test(location.search)) return;   // only in the deck window
  var WPM = 150, MIN = 2.2, GAP = 0.5;
  var css = document.createElement('style');
  css.textContent =
    "@import url('https://fonts.googleapis.com/css2?family=Vazirmatn:wght@400;700&display=swap');" +
    '#ap-cap{position:fixed;left:50%;bottom:12vh;transform:translateX(-50%);max-width:78vw;padding:.45em .9em;border-radius:.4em;' +
    'background:rgba(15,23,42,.82);color:#fff;font:400 clamp(15px,1.8vw,34px)/1.55 Vazirmatn,Tahoma,sans-serif;direction:rtl;' +
    'text-align:center;opacity:0;transition:opacity .35s;pointer-events:none;z-index:50}' +
    '#ap-cap.on{opacity:1}#ap-cap b{color:#ffd54f;font-weight:700}' +
    '#ap-go{position:fixed;left:1vw;top:1.2vh;z-index:60;font:700 13px Vazirmatn,Tahoma,sans-serif;direction:rtl;padding:5px 10px;border:0;' +
    'border-radius:6px;background:rgba(0,0,0,.45);color:#fff;cursor:pointer;transition:opacity .4s}body.idle #ap-go{opacity:0}' +
    '#ap-st{position:fixed;right:1.2vw;top:1.2vh;z-index:60;font:12px Arial,sans-serif;color:#fff;background:rgba(0,0,0,.45);padding:3px 8px;border-radius:4px;display:none}';
  document.head.appendChild(css);
  var cap = document.createElement('div'); cap.id = 'ap-cap'; document.body.appendChild(cap);
  var st = document.createElement('div'); st.id = 'ap-st'; document.body.appendChild(st);
  var goBtn = document.createElement('button'); goBtn.id = 'ap-go'; goBtn.textContent = 'نمایش خودکار: خاموش (A)'; goBtn.title = 'A';
  document.body.appendChild(goBtn);

  var notes = {}, on = false, paused = false, t = 0, slide = 1, k = 0;
  function cur() { var n = parseInt((location.hash || '#1').slice(1), 10); return isNaN(n) ? 1 : n; }
  function nSlides() { return document.getElementById('stage').children.length; }
  function key(k) { document.dispatchEvent(new KeyboardEvent('keydown', { key: k, bubbles: true })); }
  function deck(n) { var c = cur(), g = 0; while (c !== n && g++ < 200) { key(c < n ? 'PageDown' : 'PageUp'); c = cur(); } }

  function split(text) {
    var out = [];
    text.split('\n').forEach(function (l) {
      l = l.trim();
      if (!l || l.charAt(0) === '>' || l.indexOf('<!--') === 0) return;
      l = l.replace(/^- /, '');
      // a long line: one subtitle per sentence (. ؟ ? ! ; and a colon followed by more text)
      var parts = l.match(/[^.؟?!;:]+[.؟?!;:]*\s*/g) || [l], buf = '';
      parts.forEach(function (p) {
        buf += p;
        if (buf.split(/\s+/).length >= 6 || /[.؟?!]\s*$/.test(buf)) { out.push(buf.trim()); buf = ''; }
      });
      if (buf.trim()) { if (out.length && buf.split(/\s+/).length < 4) out[out.length - 1] += ' ' + buf.trim(); else out.push(buf.trim()); }
    });
    return out;
  }
  function html(s) { return s.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/\*\*(.+?)\*\*/g, '<b>$1</b>'); }
  function secs(s) { return Math.max(MIN, s.replace(/\*\*/g, '').split(/\s+/).length * 60 / WPM); }

  fetch('notes.md', { cache: 'no-store' }).then(function (r) { return r.text(); }).then(function (t) {
    t.split(/^## +/m).slice(1).forEach(function (b) { var i = b.indexOf('\n'); notes[b.slice(0, i).trim()] = split(b.slice(i + 1)); });
  });

  function status() { st.style.display = on ? 'block' : 'none'; st.textContent = (paused ? '❚❚ ' : '▶ ') + slide + ' / ' + nSlides(); }
  function clear() { clearTimeout(t); t = 0; }
  function showCap() {
    var list = notes[String(slide)] || [];
    if (k >= list.length) { nextSlide(); return; }
    cap.classList.remove('on');
    setTimeout(function () { cap.innerHTML = html(list[k]); cap.classList.add('on'); }, 120);
    status();
    if (!paused) t = setTimeout(function () { k++; showCap(); }, (secs(list[k]) + GAP) * 1000);
  }
  function nextSlide() {
    clear(); cap.classList.remove('on');
    if (slide >= nSlides()) { stop(); cap.innerHTML = 'پایان'; cap.classList.add('on'); setTimeout(function () { cap.classList.remove('on'); }, 3000); return; }
    slide++; k = 0; deck(slide);
    t = setTimeout(showCap, 900);           // let the slide's own animation start first
  }
  function start() { on = true; paused = false; goBtn.textContent = 'نمایش خودکار: روشن (A)'; slide = cur(); k = 0; deck(slide); clear(); t = setTimeout(showCap, 700); status(); }
  function stop() { on = false; clear(); cap.classList.remove('on'); status(); goBtn.textContent = 'نمایش خودکار: خاموش (A)'; }
  function step(d) {
    clear(); var list = notes[String(slide)] || [];
    k += d;
    if (k < 0) { if (slide > 1) { slide--; deck(slide); k = Math.max(0, (notes[String(slide)] || []).length - 1); } else k = 0; }
    showCap();
  }
  goBtn.addEventListener('click', function (e) { e.stopPropagation(); on ? stop() : start(); });
  document.addEventListener('keydown', function (e) {
    if (e.key === 'a' || e.key === 'A') { on ? stop() : start(); e.stopImmediatePropagation(); return; }
    if (!on) return;
    if (e.key === ' ') { paused = !paused; clear(); if (!paused) showCap(); status(); }
    else if (e.key === 'ArrowRight') step(1);
    else if (e.key === 'ArrowLeft') step(-1);
    else return;
    e.preventDefault(); e.stopImmediatePropagation();
  }, true);
  document.addEventListener('click', function (e) { if (on) { e.stopImmediatePropagation(); } }, true);
})();
