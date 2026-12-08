// Presenter view of the deck (owner 2026-12-08): key S in the deck opens a second window with the current slide, the
// next slide, the speaker notes of notes.md and a timer. The two windows follow each other through localStorage
// events and BroadcastChannel; nothing leaves the browser. The deck itself is unchanged when S is never pressed.
(function () {
  var q = location.search;
  var CH = 'sus-deck-presenter';
  function bc() { try { return new BroadcastChannel(CH); } catch (e) { return null; } }
  function cur() { var n = parseInt((location.hash || '#1').slice(1), 10); return isNaN(n) ? 1 : n; }
  function key(k) { document.dispatchEvent(new KeyboardEvent('keydown', { key: k, bubbles: true })); }

  if (q.indexOf('preview') >= 0) {                       // a small slide inside the presenter window
    var st = document.createElement('style');
    st.textContent = '#hint, #bar, #pos, #bpos, button { display: none !important } html, body { cursor: default }';
    document.head.appendChild(st);
    window.addEventListener('message', function (e) { if (e.data && e.data.goto) { location.hash = '#' + e.data.goto;
      location.reload(); } });
    return;
  }

  if (q.indexOf('presenter') >= 0) { presenter(); return; }

  // ---- the deck window: tell the presenter window the slide, obey its keys
  var ch = bc(), last = 0;
  function tell() { var n = cur(); if (n !== last) { last = n; if (ch) ch.postMessage({ slide: n }); } }
  setInterval(tell, 150);
  if (ch) ch.onmessage = function (e) {
    if (e.data && e.data.key) key(e.data.key);
    if (e.data && e.data.hello) { last = 0; tell(); }
  };
  document.addEventListener('keydown', function (e) {
    if ((e.key === 's' || e.key === 'S') && e.isTrusted) {
      window.open(location.pathname + '?presenter' + location.hash, 'sus-presenter', 'width=1280,height=800');
    }
  });

  // ---- the presenter window
  function presenter() {
    document.documentElement.innerHTML = '<head><meta charset="utf-8"><title>Presenter</title><style>' +
      'html,body{margin:0;height:100%;background:#1b1b1b;color:#eee;font:16px Arial,sans-serif;overflow:hidden}' +
      '#g{display:grid;grid-template-columns:minmax(0,58fr) minmax(0,42fr);grid-template-rows:auto 1fr;height:100%;gap:10px;padding:10px;box-sizing:border-box}' +
      '.lab{font-size:13px;color:#999;margin:0 0 4px}' +
      '.box{position:relative;width:100%;aspect-ratio:16/9;background:#000;border:2px solid #444;overflow:hidden}' +
      '.box iframe{position:absolute;left:0;top:0;width:1920px;height:1080px;border:0;transform-origin:0 0;pointer-events:none}' +
      '#curw{grid-row:1/3}#curw .box{border-color:#d9a400}' +
      '#notes{grid-column:2;overflow:auto;background:#262626;border-radius:6px;padding:14px 18px;direction:rtl;text-align:right;' +
      'font-family:Vazirmatn,Tahoma,Arial,sans-serif;line-height:1.7}' +
      '#notes ul{padding-right:1.2em;padding-left:0;margin:.3em 0}#notes p{margin:.4em 0}' +
      '#bar{display:flex;gap:14px;align-items:center;margin-top:8px;font-size:15px}' +
      '#bar button{background:#333;color:#eee;border:1px solid #555;border-radius:4px;padding:6px 12px;font-size:15px;cursor:pointer}' +
      '#timer{font:600 26px monospace;color:#7fd17f}#clock{color:#aaa}#num{font-weight:600}' +
      '</style></head><body><div id="g">' +
      '<div id="curw"><p class="lab">CURRENT · <span id="num"></span></p><div class="box" id="cb"><iframe id="cur"></iframe></div>' +
      '<div id="bar"><button id="prev">‹ back</button><button id="next">next ›</button>' +
      '<span id="timer">00:00</span><button id="rst">reset</button><span id="clock"></span>' +
      '<span style="margin-left:auto">notes size</span><button id="am">A−</button><button id="ap">A+</button></div></div>' +
      '<div><p class="lab">NEXT</p><div class="box" id="nb"><iframe id="nxt"></iframe></div></div>' +
      '<div id="notes">…</div></div></body>';
    var base = location.pathname + '?preview', ch = bc(), notes = {}, n = cur(), t0 = Date.now(), fs = 20;
    var cf = document.getElementById('cur'), nf = document.getElementById('nxt'), nt = document.getElementById('notes');
    function scale() { [['cb', cf], ['nb', nf]].forEach(function (p) {
      var w = document.getElementById(p[0]).clientWidth; p[1].style.transform = 'scale(' + (w / 1920) + ')'; }); }
    function md(s) {
      s = s.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/\*\*(.+?)\*\*/g, '<b>$1</b>');
      var out = [], ul = false;
      s.split('\n').forEach(function (l) {
        if (/^\s*-\s+/.test(l)) { if (!ul) { out.push('<ul>'); ul = true; } out.push('<li>' + l.replace(/^\s*-\s+/, '') + '</li>'); }
        else { if (ul) { out.push('</ul>'); ul = false; } if (l.trim()) out.push('<p>' + l + '</p>'); }
      });
      if (ul) out.push('</ul>');
      return out.join('');
    }
    function show(k) {
      n = k; document.getElementById('num').textContent = k;
      cf.src = base + '&s=' + k + '#' + k; nf.src = base + '&s=' + (k + 1) + '#' + (k + 1);   // new query = real reload
      nt.innerHTML = notes[k] ? md(notes[k]) : '<p style="color:#888">(no notes for slide ' + k + ')</p>';
      nt.style.fontSize = fs + 'px';
    }
    fetch('notes.md', { cache: 'no-store' }).then(function (r) { return r.text(); }).then(function (t) {
      t = t.replace(/<!--[\s\S]*?-->/g, '');
      t.split(/^## +/m).slice(1).forEach(function (b) { var i = b.indexOf('\n');
        notes[parseInt(b.slice(0, i), 10)] = b.slice(i + 1).trim(); });
      show(n);
    }).catch(function () { nt.textContent = 'notes.md could not be read (open the deck from a web address, e.g. GitHub Pages).'; show(n); });
    if (ch) { ch.onmessage = function (e) { if (e.data && e.data.slide && e.data.slide !== n) show(e.data.slide); };
      ch.postMessage({ hello: 1 }); }
    function send(k) { if (ch) ch.postMessage({ key: k }); }
    document.getElementById('prev').onclick = function () { send('ArrowLeft'); };
    document.getElementById('next').onclick = function () { send('ArrowRight'); };
    document.getElementById('rst').onclick = function () { t0 = Date.now(); };
    document.getElementById('am').onclick = function () { fs = Math.max(12, fs - 2); nt.style.fontSize = fs + 'px'; };
    document.getElementById('ap').onclick = function () { fs = Math.min(48, fs + 2); nt.style.fontSize = fs + 'px'; };
    document.addEventListener('keydown', function (e) {
      var k = e.key;
      if (['ArrowRight', 'ArrowDown', 'PageDown', ' ', 'Enter', 'ArrowLeft', 'ArrowUp', 'PageUp', 'Home', 'End'].indexOf(k) >= 0) {
        send(k); e.preventDefault(); }
    });
    setInterval(function () {
      var s = Math.floor((Date.now() - t0) / 1000);
      document.getElementById('timer').textContent = ('0' + Math.floor(s / 60)).slice(-2) + ':' + ('0' + s % 60).slice(-2);
      document.getElementById('clock').textContent = new Date().toTimeString().slice(0, 5);
    }, 500);
    window.addEventListener('resize', scale); scale(); show(n);
  }
})();
