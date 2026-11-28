"""Create a portable, editable HyperFrames project from verified cut timing."""
from __future__ import annotations
import html
import json
from pathlib import Path
import shutil
import sys
from ducky_edit import ROOT, read, write, load_validated, probe, duration, digest
from speech import contains_tamil


def build(a):
    p=Path(a.project).resolve()
    _,edl,_,story,_,state=load_validated(p)
    if not (p/'cut.mp4').is_file() or read(p/'render-state.json') != state:
        raise ValueError('Render a matching clean cut before building the HyperFrames project')
    out=p/'hyperframes'
    if (out/'index.html').exists() and not a.force:
        raise ValueError('Editable HyperFrames project exists; preserve authored edits or explicitly --force rebuild')
    assets=out/'assets'
    assets.mkdir(parents=True,exist_ok=True)
    (out/'compositions').mkdir(exist_ok=True)
    shutil.copytree(ROOT/'assets/fonts',assets/'fonts',dirs_exist_ok=True)
    shutil.copytree(ROOT/'assets/motion',assets/'motion',dirs_exist_ok=True)
    shutil.copy2(ROOT/'assets/logo.png',assets/'logo.png')
    shutil.copy2(p/'cut.mp4',assets/'cut.mp4')
    gsap=ROOT/'.tools/node/node_modules/gsap/dist/gsap.min.js'
    if not gsap.exists():
        raise ValueError('Missing GSAP runtime; run install.py --setup')
    shutil.copy2(gsap,assets/'gsap.min.js')
    canvas=edl['canvas']; w,h,fps=canvas['width'],canvas['height'],canvas['fps']
    cues=read(p/'captions.json')
    s=min(w/1080,h/1920)
    script=[];groups=[]
    for i,c in enumerate(cues):
        spans=' '.join(f'<span id="word-{i}-{j}" class="word {"tamil" if contains_tamil(token["text"]) else "latin"}" lang="{"ta" if contains_tamil(token["text"]) else "en"}">{html.escape(token["text"])}</span>' for j,token in enumerate(c['words']))
        groups.append(f'<div id="caption-{i}" class="clip caption" data-start="{c["start"]}" data-duration="{c["end"]-c["start"]}"><div class="caption-body">{spans}</div></div>')
        script.append(f'tl.fromTo("#caption-{i} .caption-body",{{y:{10*s},scale:0.97,opacity:0}},{{y:0,scale:1,opacity:1,duration:{min(.14,(c["end"]-c["start"])/3)},ease:"power3.out"}},{c["start"]});')
        for j,token in enumerate(c['words']):
            script.append(f'tl.set("#word-{i}-{j}",{{color:"#FFDE00"}},{token["start"]});')
            end=c['words'][j+1]['start'] if j+1<len(c['words']) else c['end']
            script.append(f'tl.set("#word-{i}-{j}",{{color:"#FFFFFF"}},{end});')
    fontcss=''.join(f'@font-face{{font-family:"{family}";src:url("assets/fonts/{file}.ttf");font-weight:100 900;font-display:block;}}' for family,file in [('Ducky Caption','Montserrat'),('Ducky Body','Manrope'),('Ducky Tamil','NotoSansTamil')])
    captions=f'''<template>
<style>{fontcss}
#root{{position:absolute;inset:0;pointer-events:none;}}
.caption{{position:absolute;left:{120*s}px;top:{h*.57}px;width:{660*s}px;text-align:center;}}
.caption-body{{font-family:"Ducky Caption","Ducky Tamil",sans-serif;font-size:{70*s}px;font-weight:800;line-height:1.2;color:white;text-shadow:0 {3*s}px {6*s}px #08080A;-webkit-text-stroke:{1.5*s}px #08080A;paint-order:stroke fill;background:rgba(8,8,10,.72);border-radius:{12*s}px;padding:{10*s}px {16*s}px;display:inline-block;}}
.word{{display:inline;}}
.word.tamil{{font-family:"Ducky Tamil","Ducky Caption",sans-serif;}}
.word.latin{{font-family:"Ducky Caption","Ducky Tamil",sans-serif;}}
</style>
<div id="root" data-composition-id="captions" data-width="{w}" data-height="{h}">{''.join(groups)}</div>
<script>
(async()=>{{
 await Promise.all([document.fonts.load('800 {70*s}px "Ducky Caption"'),document.fonts.load('800 {70*s}px "Ducky Tamil"')]);
 if(!document.fonts.check('800 {70*s}px "Ducky Caption"')||!document.fonts.check('800 {70*s}px "Ducky Tamil"'))throw new Error("Ducky fonts did not load");
 const ctx=document.createElement('canvas').getContext('2d');
 for(const box of document.querySelectorAll('.caption-body')){{
  let measured=0;
  const words=Array.from(box.querySelectorAll('.word'));
  words.forEach((word,index)=>{{
   ctx.font='800 {70*s}px "'+(word.lang==='ta'?'Ducky Tamil':'Ducky Caption')+'"';
   measured+=ctx.measureText(word.textContent).width;
   if(index<words.length-1){{ctx.font='800 {70*s}px "Ducky Caption"';measured+=ctx.measureText(' ').width;}}
  }});
  box.style.fontSize=Math.min({70*s},{70*s}*{600*s}/Math.max(1,measured))+'px';
 }}
 const tl=gsap.timeline({{paused:true}});
 {''.join(script)}
 tl.to({{}},{{duration:0.001}},{max(0,story-.001)});
 window.__timelines=window.__timelines||{{}};window.__timelines.captions=tl;
}})();
</script></template>'''
    (out/'compositions/captions.html').write_text(captions,encoding='utf-8')
    hosts=[]
    for i,v in enumerate(edl.get('visuals',[])):
        name=f'visual-{i}'
        hosts.append(f'<div id="{name}" class="clip" data-composition-id="{name}" data-composition-src="compositions/{name}.html" data-start="{v["start"]}" data-duration="{v["end"]-v["start"]}" data-track-index="1" data-track-kind="graphics" data-width="{w}" data-height="{h}" style="position:absolute;inset:0;z-index:10"></div>')
        placeholder=f'''<!-- DUCKY_UNAUTHORED: replace with a meaningful scene matching the brief below. -->
<!-- {html.escape(json.dumps(v,ensure_ascii=False))} -->
<template><style>#root{{position:absolute;inset:0;}}</style><div id="root" data-composition-id="{name}" data-width="{w}" data-height="{h}"></div><script>window.__timelines=window.__timelines||{{}};window.__timelines["{name}"]=gsap.timeline({{paused:true}});</script></template>'''
        (out/f'compositions/{name}.html').write_text(placeholder,encoding='utf-8')
    soundtags=[]
    credits=[]
    (assets/'sfx').mkdir(exist_ok=True)
    for i,sound in enumerate(edl.get('sfx',[])):
        f=Path(sound['asset']);f=f if f.is_absolute() else ROOT/f
        target=f'{i}-{f.name}';shutil.copy2(f,assets/'sfx'/target)
        sm=probe(f);sd=float(sm['format']['duration'])
        sd=min(sd,story-sound['at'])
        gain=10**(float(sound.get('gain_db',-15))/20)
        soundtags.append(f'<audio id="sfx-{i}" class="clip" src="assets/sfx/{html.escape(target)}" data-start="{sound["at"]}" data-duration="{sd}" data-volume="{gain}" data-track-index="3"></audio>')
        credits.append(str(f))
    outrotag='';total=story
    if edl.get('outro',True):
        outro=ROOT/read(ROOT/'assets/brand.json')['outro']['path']
        shutil.copy2(outro,assets/'instagram-end.MOV')
        od=duration(probe(outro));total+=od
        outrotag=f'<video id="outro" class="clip" src="assets/instagram-end.MOV" playsinline data-has-audio="true" data-start="{story}" data-duration="{od}" data-track-index="0" style="position:absolute;inset:0;width:100%;height:100%;object-fit:contain;z-index:30;background:#08080A"></video>'
    index=f'''<!doctype html><html><head><meta charset="utf-8"><title>Ducky edit</title><script src="assets/gsap.min.js"></script><script src="assets/motion/primitives.js"></script><style>html,body{{margin:0;background:#08080A;}}#root{{position:relative;width:{w}px;height:{h}px;overflow:hidden;}}</style></head><body>
<div id="root" data-composition-id="main" data-start="0" data-duration="{total}" data-width="{w}" data-height="{h}" data-fps="{fps}">
<video id="talk" class="clip" src="assets/cut.mp4" playsinline data-has-audio="true" data-start="0" data-duration="{story}" data-track-index="0" style="position:absolute;inset:0;width:100%;height:100%;object-fit:contain;z-index:1"></video>
{''.join(hosts)}
<div id="captions" class="clip" data-composition-id="captions" data-composition-src="compositions/captions.html" data-start="0" data-duration="{story}" data-track-index="2" data-track-kind="captions" data-width="{w}" data-height="{h}" style="position:absolute;inset:0;z-index:20"></div>
{''.join(soundtags)}{outrotag}
</div><script>window.__timelines=window.__timelines||{{}};const tl=gsap.timeline({{paused:true}});tl.to({{}},{{duration:{total}}});window.__timelines.main=tl;</script></body></html>'''
    (out/'index.html').write_text(index,encoding='utf-8')
    shutil.copy2(ROOT/'scripts/hf.py',out/'hf.py')
    # The standalone wrapper locates a neighbouring skill or accepts DUCKY_EDIT_ROOT.
    write(out/'package.json',{'name':'ducky-edit-project','private':True,'scripts':{'check':'python3 hf.py check --json','snapshots':'python3 hf.py snapshot --at 0.5','preview':'python3 hf.py preview','render':'python3 hf.py render --quality delivery -o ../final.mp4'},'devDependencies':{'hyperframes':'0.9.104'}})
    write(out/'build-state.json',{'analysis_project':str(p),'state':state,'duration':total,'cut_sha256':digest(p/'cut.mp4'),'unimplemented_visual_files':[f'compositions/visual-{i}.html' for i,_ in enumerate(edl.get('visuals',[]))]})
    write(p/'credits.json',{'user_material':['source footage','logo','instagram-end.MOV'],'sounds':credits,'fonts':['Montserrat (OFL)','Manrope (OFL)','Noto Sans Tamil (OFL)'],'library_ledger':str(ROOT/'assets/sources.json')})
    print(f'Editable project: {out}. Author {len(hosts)} planned visuals before render. Use python hf.py check/snapshot/render from this folder.')

