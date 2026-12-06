# Backup slides B6-B10 (owner 2026-12-06 13:08): future projects 2-6 for the Claude Slides deck; writes project/slides/p90..p94.html + order.
import json,sys
OUT='/tmp/claude-0/-home-claude/5943fb54-878d-5388-a5bb-05672418da3a/scratchpad/csd/project/slides/'
TOP='<div class="top"><img class="lf" src="/_blob/5ef6fc98a18a0f74b6a167e70b7614bf" alt="Faculty of Engineering and Architecture"><img class="lu" src="/_blob/c9cadff534f13c3aaf5b20cc56b6807b" alt="Ghent University"></div>'
NAV='<div class="nav"><div class="cell"><div class="dt"></div></div><div class="cell"><div class="dt"></div></div><div class="cell"><div class="dt"></div></div><div class="cell"><div class="dt"></div></div></div>'
F='font-family:Arial, sans-serif'
BL='#2F6BD0'; OR='#D9661F'; GR='#1E8C7E'
def T(l,t,w,h,html,fs,col,bold=False,ital=False,align='left',lh=1.25,jc='flex-start',extra='',cls='',ls=''):
    st=f'font-size:{fs}px;{F};text-align:{align};line-height:{lh};color:{col}'+(';font-weight:700' if bold else '')+(';font-style:italic' if ital else '')+ls
    c=f' class="{cls}"' if cls else ''
    return f'<div{c} style="position:absolute;left:{l}px;top:{t}px;width:{w}px;height:{h}px;box-sizing:border-box;display:flex;flex-direction:column;justify-content:{jc}{extra}"><p style="{st}">{html}</p></div>'
def box(l,t,w,h,style,cls=''):
    c=f' class="{cls}"' if cls else ''
    return f'<div{c} style="position:absolute;left:{l}px;top:{t}px;width:{w}px;height:{h}px;box-sizing:border-box;{style}"></div>'
def arrow(l,t,cls,col='#4A86E8'):
    return f'<svg class="{cls}" aria-label="" style="position:absolute;left:{l}px;top:{t}px;width:44px;height:40px" width="44" height="40" viewBox="0 0 44 40" xmlns="http://www.w3.org/2000/svg"><path d="M0 13 L24 13 L24 2 L44 20 L24 38 L24 27 L0 27 Z" fill="{col}"/></svg>'
def back(l,t,w,cls):
    return f'<svg class="{cls}" aria-label="" style="position:absolute;left:{l}px;top:{t}px;width:{w}px;height:28px" width="{w}" height="28" viewBox="0 0 {w} 28" xmlns="http://www.w3.org/2000/svg"><path d="M0 14 L18 2 L18 9 L{w} 9 L{w} 19 L18 19 L18 26 Z" fill="#A9C4F5"/></svg>'
def slide(pid,proj,title,q,steps,fb,ins,pg):
    a=[];b=[]
    a.append(T(150,148,230,46,f'PROJECT {proj}',24,'#FFFFFF',bold=True,align='center',lh=1.0,jc='center',extra=f';background:{BL};border-radius:23px',cls='rz rz0',ls=';letter-spacing:2px'))
    a.append(T(128,200,1664,84,title,64,'#1F2937',bold=True,align='center',lh=1.15,cls='rz rz0'))
    a.append(T(128,298,1664,52,q,34,'#475569',ital=True,align='center',lh=1.3,cls='rz rz1'))
    W,G,X0,Y,H=276,71,128,384,262
    for i,(lab,t1,d) in enumerate(steps):
        x=X0+i*(W+G); last=i==len(steps)-1
        bg='#4A86E8' if last else '#EEF3FA'
        a.append(box(x,Y,W,H,f'background:{bg};border-radius:18px',cls=f'rz rz2'))
        c1='#E6EEFB' if last else BL; c2='#FFFFFF' if last else '#1F2937'; c3='#F3F7FD' if last else '#5B6B80'
        b.append(T(x+16,Y+26,W-32,32,lab,24,c1,bold=True,align='center',lh=1.0,cls='rz rz2',ls=';letter-spacing:1px'))
        b.append(T(x+16,Y+68,W-32,82,t1,30,c2,bold=True,align='center',lh=1.25,cls='rz rz2'))
        b.append(T(x+16,Y+156,W-32,96,d,25,c3,align='center',lh=1.3,cls='rz rz2'))
        if not last: b.append(arrow(x+W+13,Y+H/2-20,'rz rz2'))
    if fb:
        b.append(back(500,672,170,'rz rz3'))
        b.append(T(690,664,720,40,fb,26,BL,ital=True,align='left',lh=1.3,cls='rz rz3'))
        b.append(box(1430,682,150,10,'background:#A9C4F5;border-radius:5px',cls='rz rz3'))
    iy=724
    b.append(box(150,iy,1620,212,'background:#EEF3FA;border-radius:18px',cls='rz rz4'))
    b.append(T(184,iy+22,1560,176,'<br>'.join(ins),29,'#1F2937',lh=1.45,cls='rz rz4'))
    return (f'<section id="{pid}" data-transition="fade">\n{TOP}\n<div class="host">{"".join(a)}</div><div class="host">{"".join(b)}</div>\n'
            f'<div class="bot">{NAV}{pg}</div>\n</section>\n')
def pgn(cells):
    return '<div class="pgn">'+''.join('<div class="dg">'+c+'</div>' for c in cells)+'</div>'
B=lambda s:f'<b style="color:{BL}">{s}</b>'
O=lambda s:f'<b style="color:{OR}">{s}</b>'
Gr=lambda s:f'<b style="color:{GR}">{s}</b>'
S=[]
S.append(('p90',2,'Design Space Exploration for HLS',
 f'Which pragma settings make the generated RTL {B("most sustainable")}?',
 [('STEP 1','C/C++ benchmark','one source code'),('STEP 2','HLS pragmas','unroll · pipeline (II) · array partition'),
  ('STEP 3','RTL design points','different area, latency and power'),('STEP 4','NCF evaluation','area (A) + energy (E) or power (P)'),
  ('RESULT','Most sustainable setting','lowest NCF')],
 'explore the next pragma setting',
 [f'{B("Key insight:")} the best pragma setting depends on α (the embodied share).',
  f'{O("Embodied-dominated (α → 0.8):")} prefer the smallest design (fewest resources).',
  f'{Gr("Operational-dominated (α → 0.2):")} prefer the fastest / most energy-efficient design, even if larger.'],
 ['<p class="d">B</p>','<p class="d old">5</p><p class="d nw">6</p>']))
S.append(('p91',3,'Power and Energy of FPGA Reconfiguration',
 f'Loading a new design costs time and energy: {B("when does reprogramming still pay off")}?',
 [('STEP 1','Bitstream','full device or only the changed region (partial)'),('STEP 2','Configuration time','T_cfg = bits / (bus width × config clock)'),
  ('STEP 3','Configuration power','measured on the FPGA rails while loading'),('STEP 4','Energy per switch','E_cfg = P_cfg × T_cfg, added to every reprogram'),
  ('RESULT','Break-even','runs needed between two reprograms')],
 'repeat for full and partial reconfiguration',
 [f'{B("Today:")} the reprogrammed-set results count {O("0")} for reprogramming.',
  f'{B("Example:")} the full XC7K70T bitstream is 24,090,592 bits: about {B("7.5 ms")} at ×32, 100 MHz (UG470, DS182).',
  f'{B("Goal:")} add E_cfg to the reprogrammed-set NCF and find when co-resident is better.'],
 ['<p class="d">B</p>','<p class="d old">6</p><p class="d nw">7</p>']))
S.append(('p92',4,'Aging and Lifetime in the NCF',
 f'Circuits slow down with use: {B("how does lifetime change the most sustainable design")}?',
 [('STEP 1','Stress profile','activity, temperature and voltage of each design'),('STEP 2','Aging model','BTI / HCI: delay grows over the years'),
  ('STEP 3','Guardband','slower clock or higher voltage to keep timing'),('STEP 4','Lifetime L','years until timing fails, SoC vs CPU'),
  ('RESULT','NCF with lifetime','embodied carbon spread over L')],
 'repeat for each design and share f',
 [f'{B("Proposed:")} NCF_L = α (1 + s A_FPGA / A_CPU) · (L_CPU / L_SoC) + (1 − α) E_SoC(aged) / E_CPU',
  f'{O("Embodied:")} a design that wears out sooner spreads its carbon over fewer years.',
  f'{Gr("Operational:")} the guardband for aging adds time and energy to every run.'],
 ['<p class="d">B</p>','<p class="d old">7</p><p class="d nw">8</p>']))
S.append(('p93',5,'Reducing DRAM Static Power',
 f'DRAM static power is paid during every run, on both sides: {B("how can we pay less")}?',
 [('OPTION 1','Low-power modes','power-down or self-refresh while DRAM is idle'),('OPTION 2','Race to idle','a shorter run lets DRAM sleep sooner'),
  ('OPTION 3','Keep data on chip','BRAM / L2 reuse: fewer DRAM accesses'),('OPTION 4','Write stash to L2','ACP stash: the output stays in L2'),
  ('RESULT','Lower DRAM energy','lower E_SoC and NCF')],
 '',
 [f'{B("Today:")} DRAM dynamic + static are counted on both sides, CPU alone and SoC.',
  f'{O("Static")} grows with run time: a faster SoC already pays less of it.',
  f'{B("Goal:")} model the idle modes of the memory, then measure the change in E_SoC, E_CPU and NCF.'],
 ['<p class="d">B</p>','<p class="d old">8</p><p class="d nw">9</p>']))
S.append(('p94',6,'Synthesis and Implementation Settings vs NCF',
 f'Same RTL, different Vivado settings: {B("which one gives the lowest NCF")}?',
 [('STEP 1','One RTL design','fixed output of HLS'),('STEP 2','Vivado settings','synthesis, opt, place and route directives'),
  ('STEP 3','Routed design','resources s, timing and power'),('STEP 4','NCF evaluation','area (s) + energy (E)'),
  ('RESULT','Best setting','lowest NCF that meets timing')],
 'try the next setting',
 [f'{B("Today:")} all published results use the default Vivado settings.',
  f'{O("Area settings")} can shrink s; {Gr("power settings")} can lower the energy of each run.',
  f'{B("Goal:")} measure how much the choice of settings changes the NCF and the best design.'],
 ['<p class="d">B</p>','<p class="d nw">1</p>','<p class="d old">9</p><p class="d nw">0</p>']))
for pid,proj,title,q,steps,fb,ins,cells in S:
    open(OUT+pid+'.html','w').write(slide(pid,proj,title,q,steps,fb,ins,pgn(cells)))
d=json.load(open(OUT+'../deck.json'))
for pid,*_ in S:
    if pid not in d['order']: d['order'].append(pid)
json.dump(d,open(OUT+'../deck.json','w'),ensure_ascii=False,separators=(',',':'))
print(len(d['order']))
