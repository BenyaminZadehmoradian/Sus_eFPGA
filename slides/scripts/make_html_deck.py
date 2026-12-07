#!/usr/bin/env python3
"""Build slides/html/: the Claude Slides deck as one offline HTML player.

Usage:
  python3 make_html_deck.py <deck dir with project/> <blob map.json> <fonts dir> <out dir>

<deck dir>/project/{deck.json,deck.css,slides/*.html} = the deck's own files.
<blob map.json> = {asset id: local image file} for every /_blob/<id> the slides use.
<fonts dir> = unpacked @fontsource packages (inter, jetbrains-mono, lato, arimo, fira-sans):
  <fonts dir>/<anything>/package/{400.css,700.css,...,files/*.woff2}.
Nothing is loaded from the network: images, fonts and the player are in <out dir>.
Arial is mapped to the system Arial when it exists, else to Arimo (same metrics).
"""
import json, os, re, shutil, sys

deck, blobmap, fontdir, out = sys.argv[1:5]
P = os.path.join(deck, 'project')
d = json.load(open(os.path.join(P, 'deck.json')))
order = d['order']
bmap = json.load(open(blobmap))

if os.path.isdir(out):
    shutil.rmtree(out)
os.makedirs(os.path.join(out, 'img'))
os.makedirs(os.path.join(out, 'fonts'))

# ---- fonts: weights 400/700, normal + italic, every subset (unicode-range kept)
FAM = {'inter': 'Inter', 'jetbrains-mono': 'JetBrains Mono', 'lato': 'Lato',
       'arimo': 'Arial', 'fira-sans': 'Fira Sans'}
font_css = []
for root, dirs, files in os.walk(fontdir):
    if not root.endswith('package') or 'package.json' not in files:
        continue
    pk = json.load(open(os.path.join(root, 'package.json')))
    key = pk['name'].split('/')[-1]
    if key not in FAM:
        continue
    lic = os.path.join(root, 'LICENSE')
    os.makedirs(os.path.join(out, 'fonts', key), exist_ok=True)
    if os.path.exists(lic):
        shutil.copy(lic, os.path.join(out, 'fonts', key, 'LICENSE'))
    for css in ('400.css', '400-italic.css', '700.css', '700-italic.css'):
        f = os.path.join(root, css)
        if not os.path.exists(f):
            continue
        txt = open(f).read()
        for w2 in re.findall(r"url\(\./files/([^)]+\.woff2)\)", txt):
            shutil.copy(os.path.join(root, 'files', w2), os.path.join(out, 'fonts', key, w2))
        # keep woff2 only, point to fonts/<key>/
        txt = re.sub(r"src: url\(\./files/([^)]+\.woff2)\) format\('woff2'\)(, url\([^)]+\) format\('woff'\))?",
                     lambda m: f"src: url({key}/{m.group(1)}) format('woff2')", txt)
        if key == 'arimo':
            txt = txt.replace("font-family: 'Arimo'", "font-family: 'Arial'")
            txt = txt.replace("src: url(", "src: local('Arial'), local('ArialMT'), url(")
        font_css.append(txt)
open(os.path.join(out, 'fonts', 'fonts.css'), 'w').write('\n'.join(font_css))

# ---- slides: /_blob/<id> -> img/<id>.png
used = set()
def blob(m):
    b = m.group(1)
    src = bmap[b]
    ext = os.path.splitext(src)[1] or '.png'
    if b not in used:
        shutil.copy(src, os.path.join(out, 'img', b + ext))
        used.add(b)
    return f'img/{b}{ext}'

secs = []
for sid in order:
    h = open(os.path.join(P, 'slides', sid + '.html')).read()
    h = re.sub(r'/_blob/([0-9a-f]{32})', blob, h)
    secs.append(h.strip())
css = re.sub(r'/_blob/([0-9a-f]{32})', blob, open(os.path.join(P, 'deck.css')).read())
open(os.path.join(out, 'deck.css'), 'w').write(css)

title = d.get('title', 'Slides')
html = f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title}</title>
<link rel="stylesheet" href="fonts/fonts.css">
<style>
/* base of the Claude Slides format: one slide = 1920 x 1080 */
* {{ margin: 0 }}
html, body {{ height: 100%; background: #111; overflow: hidden }}
body {{ font: 32px/1.2 sans-serif }}
#stage {{ position: absolute; left: 50%; top: 50%; width: 1920px; height: 1080px; transform-origin: 0 0 }}
#stage > section {{ position: absolute; inset: 0; width: 1920px; height: 1080px; overflow: hidden;
  box-sizing: border-box; isolation: isolate }}
#stage > section:not(.on) {{ display: none }}
#stage > section.on[data-transition="fade"] {{ animation: deckfade 400ms ease both }}
@keyframes deckfade {{ from {{ opacity: 0 }} to {{ opacity: 1 }} }}
section[hidden], aside, noscript {{ display: none !important }}
p, li, h1, h2, h3, td, th {{ overflow-wrap: break-word; text-wrap: pretty }}
x-shape, x-icon, x-embed {{ display: block }}
#hint {{ position: fixed; right: 12px; bottom: 8px; font: 13px Arial, sans-serif; color: #888; opacity: 0; animation: hint 6s ease both }}
@keyframes hint {{ 0%, 70% {{ opacity: .85 }} 100% {{ opacity: 0 }} }}
body.present #hint {{ display: none }}
@media print {{
  html, body {{ overflow: visible; background: #fff }}
  #stage {{ position: static; transform: none !important }}
  #stage > section {{ position: relative; display: block !important; animation: none !important; break-after: page }}
  #stage * {{ animation-delay: 0s !important; animation-duration: 0s !important }}
  #hint {{ display: none }}
  @page {{ size: 1920px 1080px; margin: 0 }}
}}
</style>
<link rel="stylesheet" href="deck.css">
</head><body>
<div id="stage">
{chr(10).join(secs)}
</div>
<div id="hint">← → or click: next / back &nbsp;·&nbsp; F: full screen &nbsp;·&nbsp; Home / End &nbsp;·&nbsp; <span id="pos"></span></div>
<script>
(function () {{
  var st = document.getElementById('stage');
  var S = Array.prototype.slice.call(st.children);
  var pos = document.getElementById('pos');
  var i = 0;
  function fit() {{
    var k = Math.min(window.innerWidth / 1920, window.innerHeight / 1080);
    st.style.transform = 'scale(' + k + ') translate(-50%, -50%)';
  }}
  function show(n, push) {{
    n = Math.max(0, Math.min(S.length - 1, n));
    S[i].classList.remove('on');
    i = n;
    var s = S[i];
    void s.offsetWidth;            // restart every CSS animation of the slide
    s.classList.add('on');
    pos.textContent = (i + 1) + ' / ' + S.length;
    if (push !== false) history.replaceState(null, '', '#' + (i + 1));
  }}
  function go(dn) {{ show(i + dn); }}
  window.addEventListener('resize', fit);
  document.addEventListener('keydown', function (e) {{
    var k = e.key;
    if (k === 'ArrowRight' || k === 'ArrowDown' || k === 'PageDown' || k === ' ' || k === 'Enter') {{ go(1); e.preventDefault(); }}
    else if (k === 'ArrowLeft' || k === 'ArrowUp' || k === 'PageUp' || k === 'Backspace') {{ go(-1); e.preventDefault(); }}
    else if (k === 'Home') show(0);
    else if (k === 'End') show(S.length - 1);
    else if (k === 'f' || k === 'F') {{
      if (document.fullscreenElement) document.exitFullscreen();
      else document.documentElement.requestFullscreen();
    }}
  }});
  document.addEventListener('click', function (e) {{ go(e.clientX < window.innerWidth / 4 ? -1 : 1); }});
  document.addEventListener('fullscreenchange', function () {{
    document.body.classList.toggle('present', !!document.fullscreenElement);
  }});
  var h = parseInt((location.hash || '#1').slice(1), 10);
  S[0].classList.add('on');
  show(isNaN(h) ? 0 : h - 1, false);
  fit();
}})();
</script>
</body></html>
"""
open(os.path.join(out, 'index.html'), 'w').write(html)
print(f'{len(order)} slides, {len(used)} images ->', out)
