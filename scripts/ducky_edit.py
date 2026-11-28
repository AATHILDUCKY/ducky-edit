#!/usr/bin/env python3
"""Local, cached media preparation. No network/API calls except requested ASR model download."""
from __future__ import annotations
import argparse
import hashlib
import importlib.util
import json
import math
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
FF = os.environ.get('FFMPEG_PATH', 'ffmpeg')
FP = os.environ.get('FFPROBE_PATH', 'ffprobe')


def read(path):
    return json.loads(Path(path).read_text(encoding='utf-8'))


def write(path, data):
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_suffix(p.suffix + '.tmp')
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    tmp.replace(p)


def digest(path):
    h = hashlib.sha256()
    with Path(path).open('rb') as f:
        for block in iter(lambda: f.read(8 * 1024 * 1024), b''):
            h.update(block)
    return h.hexdigest()


def key(data):
    return hashlib.sha256(json.dumps(data, sort_keys=True).encode()).hexdigest()


def run(args, **kw):
    r = subprocess.run([str(a) for a in args], capture_output=True, text=True, **kw)
    if r.returncode:
        raise RuntimeError(f'{args[0]} exited {r.returncode}: {r.stderr[-3500:]}')
    return r


def ff(args, **kw):
    return run([FF, '-hide_banner', '-nostdin', '-y', *args], **kw)


def probe(path):
    return json.loads(run([FP, '-v', 'error', '-show_format', '-show_streams', '-of', 'json', path]).stdout)


def video_stream(meta):
    return next(s for s in meta['streams'] if s['codec_type'] == 'video')


def has_audio(meta):
    return any(s['codec_type'] == 'audio' for s in meta['streams'])


def duration(meta):
    return float(video_stream(meta).get('duration', meta['format']['duration']))


def resolve_video(value):
    p = Path(value).expanduser()
    if p.is_file():
        return p.resolve()
    matches = [x for x in p.parent.glob('*') if x.name.casefold() == p.name.casefold() and x.is_file()]
    if len(matches) == 1:
        return matches[0].resolve()
    raise ValueError(f'Video not found or ambiguous case: {value}')


def default_project(source, sha):
    return source.parent / 'edit' / f'{source.stem}-{sha[:10]}'


def contact(source, out, times):
    from PIL import Image, ImageDraw
    out = Path(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    cells = []
    with tempfile.TemporaryDirectory() as td:
        for i, t in enumerate(times):
            f = Path(td) / f'{i}.jpg'
            ff(['-ss', f'{max(0,t):.6f}', '-i', source, '-frames:v', '1', '-vf', 'scale=270:360:force_original_aspect_ratio=decrease,pad=270:390:(ow-iw)/2:0:black', f])
            if not f.exists():
                continue
            im = Image.open(f).convert('RGB')
            ImageDraw.Draw(im).text((8, 365), f'{t:.3f}s', fill='white')
            cells.append(im)
    if not cells:
        raise ValueError('No frames decoded for contact sheet')
    cols = min(4, len(cells))
    sheet = Image.new('RGB', (270*cols, 390*math.ceil(len(cells)/cols)), '#181818')
    for i, im in enumerate(cells):
        sheet.paste(im, ((i % cols)*270, (i//cols)*390))
    sheet.save(out, quality=85)


def context(a):
    src = resolve_video(a.video)
    sha = digest(src)
    p = Path(a.out).resolve() if a.out else default_project(src, sha)
    print(json.dumps({'source': str(src), 'sha256': sha, 'project': str(p), 'cached': {n: (p/n).exists() for n in ['analysis.json','audio.wav','transcript.md','speech-review.md','plan.json','cut.mp4','hyperframes/index.html','final.mp4']}, 'next': 'Read cached transcript/speech-review/project.md or run inspect. No ASR was performed.'}, indent=2))


def inspect(a):
    src = resolve_video(a.video)
    sha = digest(src)
    p = Path(a.out).resolve() if a.out else default_project(src, sha)
    p.mkdir(parents=True, exist_ok=True)
    f = p/'analysis.json'
    if f.exists():
        if read(f)['sha256'] != sha:
            raise ValueError('Project belongs to different source; choose another --out directory')
        if (p/'contact-sheet.jpg').exists() and (not has_audio(read(f)['probe']) or (p/'audio.wav').exists()):
            print(f'Analysis cached: {p}')
            return
    meta = probe(src)
    dur = duration(meta)
    silences = []
    if has_audio(meta):
        r = ff(['-i', src, '-t', dur, '-vn', '-ac', '1', '-ar', '16000', '-af', 'silencedetect=noise=-35dB:d=0.35', '-c:a', 'pcm_s16le', p/'audio.wav'])
        start = None
        for line in r.stderr.splitlines():
            m = re.search(r'silence_start: ([\d.]+)', line)
            if m:
                start = float(m[1])
            m = re.search(r'silence_end: ([\d.]+)', line)
            if m and start is not None:
                silences.append({'start': start, 'end': float(m[1])})
                start = None
    contact(src, p/'contact-sheet.jpg', [dur*(i+.5)/8 for i in range(8)])
    write(f, {'version': 1, 'source': str(src), 'sha256': sha, 'duration': dur, 'probe': meta, 'silence_candidates': silences, 'note': 'Silence/frames are evidence, not semantic analysis. No transcription performed.'})
    (p/'project.md').write_text(f'# Edit memory\n\nSource: {src.name}\nSource SHA-256: {sha}\n\nNo editorial choices yet.\n', encoding='utf-8')
    print(f'Inspected without ASR: {p}; duration={dur:.3f}s; silence candidates={len(silences)}')


def transcribe(a):
    from speech import transcription_options
    p = Path(a.project).resolve()
    meta = read(p/'analysis.json')
    if digest(meta['source']) != meta['sha256']:
        raise ValueError('Source changed; create a fresh analysis project')
    if not (p/'audio.wav').exists():
        raise ValueError('No audio extracted. For a silent montage disable captions; do not invent speech.')
    options = transcription_options(a.model,a.language,getattr(a,'initial_prompt',None))
    start,end=getattr(a,'start',None),getattr(a,'end',None)
    window=start is not None or end is not None
    if window and (start is None or end is None or not 0<=start<end<=meta['duration']):
        raise ValueError('Window transcription needs both --start and --end within the SOURCE duration')
    if window and a.force:
        raise ValueError('Window retries create proposals only; --force is for activating a full transcript')
    region={'start':start,'end':end} if window else None
    cache = p/'transcripts'/f'{key([meta["sha256"],options,region])}.json'
    # Older caches used the same implicit transcribe task; reuse their evidence.
    legacy_options={k:v for k,v in options.items() if k not in ['task','initial_prompt']}
    legacy=p/'transcripts'/f'{key([meta["sha256"],legacy_options])}.json'
    if not cache.exists() and not window and not options['initial_prompt'] and legacy.exists():
        cached=read(legacy)
        if cached.get('source_sha256')==meta['sha256']:
            write(cache,{**cached,'options':options,'window':None,'cache_migrated_from':legacy.name})
    if not cache.exists():
        from faster_whisper import WhisperModel
        model = WhisperModel(a.model, device='cpu', compute_type='int8', cpu_threads=min(8, os.cpu_count() or 4))
        with tempfile.TemporaryDirectory(prefix='ducky-asr-') as td:
            audio=p/'audio.wav'
            if window:
                excerpt=Path(td)/'window.wav'
                ff(['-ss',start,'-i',audio,'-t',end-start,'-c:a','pcm_s16le',excerpt])
                audio=excerpt
            segments, info = model.transcribe(str(audio), language=None if options['language']=='auto' else options['language'], task='transcribe', initial_prompt=options['initial_prompt'], word_timestamps=True, vad_filter=True, beam_size=5)
            words = []
            for seg in segments:
                for w in seg.words or []:
                    if w.word.strip() and w.end > w.start:
                        words.append({'start': round(w.start+(start or 0),4), 'end': round(w.end+(start or 0),4), 'text': w.word.strip(), 'probability': round(w.probability,4)})
            write(cache, {'source_sha256': meta['sha256'], 'options': options, 'window':region, 'language': info.language, 'language_probability': info.language_probability, 'words': words, 'note': 'Local ASR; source-time word proposals need review, especially mixed language, numbers and proper names.'})
    if window:
        print(f'Window proposal: {cache}; timestamps restored to SOURCE seconds. Main transcript was not changed; the current agent must review and merge verified corrections.')
        return
    if not (p/'transcript.json').exists() or a.force:
        if (p/'transcript.json').exists() and digest(p/'transcript.json')!=digest(cache):
            shutil.copy2(p/'transcript.json',p/'transcripts'/f'before-activation-{digest(p/"transcript.json")[:16]}.json')
        shutil.copy2(cache, p/'transcript.json')
    summarize(argparse.Namespace(project=str(p)))
    review(argparse.Namespace(project=str(p),language=options['language']))
    print(f'Raw cached: {cache.name}; editable transcript retained unless --force')


def review(a):
    from speech import review_data
    p=Path(a.project)
    data=read(p/'transcript.json')
    meta=read(p/'analysis.json')
    if data.get('source_sha256')!=meta['sha256']:
        raise ValueError('Transcript belongs to another source')
    report=review_data(data,meta,getattr(a,'language','auto'))
    report['transcript_sha256']=digest(p/'transcript.json')
    write(p/'speech-review.json',report)
    lines=['# Speech review candidates','',f'Expected: {report["expected_language"]}; recognized: {report["recognized_language"]}. Tamil words: {report["tamil_word_count"]}; Latin-containing words: {report["latin_word_count"]}.',report['note'],'']
    for item in report['flags'][:20]:
        span=f'{item["start"]:.2f}–{item["end"]:.2f}' if item['start'] is not None else 'unknown'
        lines.append(f'- [{span}] {item["kind"]}: {item["detail"]}')
    lines.append(f'\n{len(report["flags"])} candidates total; the JSON contains the full list. No speech or captions were automatically corrected.')
    (p/'speech-review.md').write_text('\n'.join(lines)+'\n',encoding='utf-8')
    print(f'Speech review: {len(report["flags"])} candidates; read speech-review.md')


def summarize(a):
    p = Path(a.project)
    data = read(p/'transcript.json')
    groups, group = [], []
    for w in data['words']:
        if group and (w['start']-group[-1]['end'] > .45 or len(group) >= 22 or group[-1]['text'].endswith(('.', '?', '!'))):
            groups.append(group)
            group = []
        group.append(w)
    if group:
        groups.append(group)
    lines = ['# Source transcript — recognition needs review', '']
    lines += [f'[{g[0]["start"]:.2f}–{g[-1]["end"]:.2f}] '+ ' '.join(w['text'] for w in g) for g in groups]
    uncertain = [w for w in data['words'] if w.get('probability',1) < .6]
    lines += ['', f'Low-confidence words: {len(uncertain)}. Query targeted word windows; confidence is not a correctness guarantee.']
    (p/'transcript.md').write_text('\n'.join(lines)+'\n', encoding='utf-8')
    print(f'Transcript summary: {len(data["words"])} words, {len(groups)} phrases, {len(uncertain)} uncertain')


def words(a):
    data = read(Path(a.project)/'transcript.json')
    print(json.dumps([w for w in data['words'] if w['end'] > a.start and w['start'] < a.end], ensure_ascii=False))


def plan(a):
    p = Path(a.project)
    meta = read(p/'analysis.json')
    if (p/'plan.json').exists():
        raise ValueError('plan.json exists; edit it rather than overwrite authored decisions')
    brand = read(ROOT/'assets/brand.json')
    write(p/'plan.json', {'version':1, 'source_sha256':meta['sha256'], 'canvas':brand['canvas'], 'clips':[{'start':0,'end':meta['duration'],'purpose':'Full source starting point; author actual cuts','fit':'contain'}], 'captions':(p/'transcript.json').exists(), 'outro':True, 'visuals':[], 'sfx':[]})
    print('Created full-length starting plan; author editorial choices before rendering')


def chunks(words):
    from speech import caption_units,contains_tamil
    result, group = [], []
    for w in words:
        combined=' '.join(x['text'] for x in group+[w])
        size=caption_units(combined)
        limit=3 if contains_tamil(combined) else 4
        if group and (w.get('clip')!=group[-1].get('clip') or len(group)>=limit or size>26 or w['end']-group[0]['start']>1.6 or w['start']-group[-1]['end']>.3 or group[-1]['text'].endswith(('.', '!', '?', ',', ';'))):
            result.append(group)
            group=[]
        group.append(w)
    if group:
        result.append(group)
    return [{'start':g[0]['start'],'end':g[-1]['end'],'words':g,'text':' '.join(w['text'] for w in g)} for g in result]


def stamp(t, ass=False):
    ticks = int(round(max(0,t) * (100 if ass else 1000)))
    base = 100 if ass else 1000
    seconds, sub = divmod(ticks,base)
    hours, seconds = divmod(seconds,3600)
    mins, seconds = divmod(seconds,60)
    return f'{hours}:{mins:02}:{seconds:02}.{sub:02}' if ass else f'{hours:02}:{mins:02}:{seconds:02},{sub:03}'


def subtitles(p, cues, canvas):
    (p/'captions.srt').write_text('\n'.join(f'{i+1}\n{stamp(c["start"])} --> {stamp(c["end"])}\n{c["text"]}\n' for i,c in enumerate(cues)), encoding='utf-8')
    width,height = canvas['width'],canvas['height']
    scale = min(width/1080,height/1920)
    font = 'Noto Sans Tamil' if any('\u0b80'<=ch<='\u0bff' for c in cues for ch in c['text']) else 'Montserrat'
    header = f'''[Script Info]\nScriptType: v4.00+\nPlayResX: {width}\nPlayResY: {height}\nWrapStyle: 0\nScaledBorderAndShadow: yes\n[V4+ Styles]\nFormat: Name,Fontname,Fontsize,PrimaryColour,SecondaryColour,OutlineColour,BackColour,Bold,Italic,Underline,StrikeOut,ScaleX,ScaleY,Spacing,Angle,BorderStyle,Outline,Shadow,Alignment,MarginL,MarginR,MarginV,Encoding\nStyle: Default,{font},{70*scale:.2f},&H00FFFFFF,&H0000DEFF,&H00101010,&H90000000,-1,0,0,0,100,100,0,0,1,{3*scale:.2f},{2*scale:.2f},5,30,30,30,1\n[Events]\nFormat: Layer,Start,End,Style,Name,MarginL,MarginR,MarginV,Effect,Text\n'''
    events=[]
    for c in cues:
        from PIL import ImageFont
        fontfile=ROOT/'assets/fonts'/('NotoSansTamil.ttf' if font=='Noto Sans Tamil' else 'Montserrat.ttf')
        metrics=ImageFont.truetype(str(fontfile),max(1,round(70*scale)))
        try:
            metrics.set_variation_by_axes([800 if axis['name'].lower()==b'weight' else axis['default'] for axis in metrics.get_variation_axes()])
        except (AttributeError,OSError,ValueError):
            pass
        fitted=min(70*scale,70*scale*(600*scale)/max(1,metrics.getlength(c['text'])))
        for i,w in enumerate(c['words']):
            start = c['start'] if i==0 else w['start']
            end = c['words'][i+1]['start'] if i+1<len(c['words']) else c['end']
            if end-start<.01:
                continue
            parts=[]
            for j,token in enumerate(c['words']):
                text=token['text'].replace('\\','').replace('{','(').replace('}',')').replace('\n',' ')
                parts.append(('{\\c&H0000DEFF&}' if i==j else '{\\c&H00FFFFFF&}')+text)
            intro = '{\\fscx104\\fscy104\\t(0,120,\\fscx100\\fscy100)}' if i==0 else ''
            pos = f'{{\\pos({width*5/12:.1f},{height*.612:.1f})\\fs{fitted:.2f}}}'
            events.append(f'Dialogue: 0,{stamp(start,True)},{stamp(end,True)},Default,,0,0,0,,{pos}{intro}'+ ' '.join(parts))
    (p/'captions.ass').write_text(header+'\n'.join(events)+'\n',encoding='utf-8')


def load_validated(p):
    meta = read(p/'analysis.json')
    edl = read(p/'plan.json')
    if digest(meta['source']) != meta['sha256'] or edl['source_sha256'] != meta['sha256']:
        raise ValueError('Stale source identity; do not reuse this plan/transcript for changed media')
    c=edl['canvas']
    if any(not isinstance(c[k],int) or c[k]<=0 or c[k]%2 for k in ['width','height']) or not 0<float(c['fps'])<=120:
        raise ValueError('Canvas needs positive even dimensions and fps in (0,120]')
    raw = read(p/'transcript.json') if (p/'transcript.json').exists() else {'words':[]}
    if raw.get('source_sha256',meta['sha256']) != meta['sha256']:
        raise ValueError('Transcript belongs to another source')
    previous = -1
    for w in raw['words']:
        if not 0<=w['start']<w['end']<=meta['duration']+.1 or w['start']<previous or not w['text'].strip():
            raise ValueError(f'Invalid or nonmonotonic source word: {w}')
        previous=w['start']
    if edl.get('captions') and not raw['words']:
        raise ValueError('Captions enabled without word timings. Transcribe/align locally or explicitly disable captions.')
    rows,mapped,warnings=[],[],[]
    offset=0
    if not edl.get('clips'):
        raise ValueError('Plan has no clips')
    for i,clip in enumerate(edl['clips']):
        s,e=clip['start'],clip['end']
        if not 0<=s<e<=meta['duration']+.001:
            raise ValueError(f'Clip {i} is outside source bounds')
        d=round((e-s)*c['fps'])/c['fps']
        if d<=0:
            raise ValueError('Clip shorter than one output frame')
        if clip.get('fit','contain') not in ['contain','cover']:
            raise ValueError('fit must be contain or cover')
        for axis in ['focus_x','focus_y']:
            if not 0<=clip.get(axis,.5)<=1:
                raise ValueError(f'{axis} must be between zero and one')
        for w in raw['words']:
            if w['end']<=s or w['start']>=e:
                continue
            if w['start']<s-.012 or w['end']>e+.012:
                raise ValueError(f'Clip {i} splits spoken word {w["text"]!r} [{w["start"]},{w["end"]}]; move padded cut edge')
            ms=max(0,w['start']-s)
            me=min(d,w['end']-s)
            if me>ms:
                mapped.append({**w,'start':round(offset+ms,4),'end':round(offset+me,4),'source_start':w['start'],'source_end':w['end'],'clip':i})
        rows.append({'clip':i,'source_start':s,'source_end':e,'output_start':offset,'output_end':offset+d})
        offset=round(offset+d,8)
    for v in edl.get('visuals',[]):
        if not 0<=v['start']<v['end']<=offset:
            raise ValueError('Visual is outside edited story; use OUTPUT seconds')
    for sfx in edl.get('sfx',[]):
        if not 0<=sfx['at']<offset:
            raise ValueError('SFX is outside edited story')
        asset=Path(sfx['asset'])
        asset=asset if asset.is_absolute() else ROOT/asset
        if not asset.is_file():
            raise ValueError(f'Missing SFX: {asset}')
    outro=ROOT/read(ROOT/'assets/brand.json')['outro']['path']
    if edl.get('outro',True) and not outro.is_file():
        raise ValueError(f'Enabled outro missing: {outro}')
    cues=chunks(mapped) if edl.get('captions') else []
    if any(cue['end']-cue['start']<.25 for cue in cues):
        warnings.append('Some caption chunks are under 250 ms; review/merge for readability')
    state={'plan_sha256':digest(p/'plan.json'),'transcript_sha256':digest(p/'transcript.json') if (p/'transcript.json').exists() else None,'source_sha256':meta['sha256']}
    write(p/'timing-map.json',{'story_duration':offset,'clips':rows,'words':mapped,'state':state})
    write(p/'captions.json',cues)
    subtitles(p,cues,c)
    return meta,edl,rows,offset,warnings,state


def validate(a):
    _,_,rows,dur,warnings,_=load_validated(Path(a.project))
    print(json.dumps({'valid':True,'clips':len(rows),'story_duration':dur,'warnings':warnings}))


def clip_render(src, out, start, dur, canvas, fit='contain', focus=(.5,.5)):
    out=Path(out)
    temporary=out.with_name(out.stem+'.partial'+out.suffix)
    meta=probe(src)
    w,h,fps=canvas['width'],canvas['height'],canvas['fps']
    vf=[]
    if video_stream(meta).get('color_transfer') in ['smpte2084','arib-std-b67']:
        vf += ['zscale=t=linear:npl=100','format=gbrpf32le','zscale=p=bt709','tonemap=tonemap=hable:desat=0','zscale=t=bt709:m=bt709:r=tv']
    if fit=='cover':
        vf += [f'scale={w}:{h}:force_original_aspect_ratio=increase',f'crop={w}:{h}:(iw-ow)*{focus[0]}:(ih-oh)*{focus[1]}']
    else:
        vf += [f'scale={w}:{h}:force_original_aspect_ratio=decrease',f'pad={w}:{h}:(ow-iw)/2:(oh-ih)/2:0x08080A']
    vf += [f'fps={fps}','setsar=1',f'tpad=stop_mode=clone:stop_duration={1/fps}','format=yuv420p']
    args=['-ss',start,'-i',src]
    audio=has_audio(meta)
    if not audio:
        args+=['-f','lavfi','-i','anullsrc=r=48000:cl=stereo']
    args+=['-map','0:v:0','-map','0:a:0' if audio else '1:a:0','-t',dur,'-vf',','.join(vf),'-af',f'aresample=48000,apad,atrim=duration={dur},asetpts=PTS-STARTPTS,afade=t=in:d={min(.015,dur/4)},afade=t=out:st={max(0,dur-.015)}:d={min(.015,dur/4)}','-c:v','libx264','-preset','fast','-crf','18','-c:a','pcm_s16le' if out.suffix=='.mkv' else 'aac','-ar','48000','-ac','2','-color_primaries','bt709','-color_trc','bt709','-colorspace','bt709',temporary]
    ff(args)
    temporary.replace(out)


def join(files,out):
    # concat paths are generated cache filenames, not untrusted source names.
    manifest=out.parent/'concat.txt'
    manifest.write_text('\n'.join("file '"+str(f.resolve()).replace("'","'\\''")+"'" for f in files)+'\n',encoding='utf-8')
    ff(['-f','concat','-safe','0','-i',manifest,'-c','copy',out])


def render(a):
    p=Path(a.project).resolve()
    meta,edl,rows,story,warnings,state=load_validated(p)
    if a.stage=='final' and (edl.get('visuals') or edl.get('sfx')):
        raise ValueError('Planned visuals/SFX require authored HyperFrames composition. Render --stage cut, then hyperframes.')
    cache=p/'cache'
    cache.mkdir(exist_ok=True)
    clips=[]
    for row,clip in zip(rows,edl['clips']):
        settings={'source':meta['sha256'],'clip':clip,'duration':row['output_end']-row['output_start'],'canvas':edl['canvas'],'encoder':'ducky-2-pcm'}
        f=cache/f'{key(settings)}.mkv'
        if not f.exists():
            clip_render(meta['source'],f,clip['start'],settings['duration'],edl['canvas'],clip.get('fit','contain'),(clip.get('focus_x',.5),clip.get('focus_y',.5)))
        clips.append(f)
    join(clips,p/'cut-master.mkv')
    ff(['-i',p/'cut-master.mkv','-c:v','copy','-c:a','aac','-b:a','192k','-movflags','+faststart',p/'cut.mp4'])
    write(p/'render-state.json',state)
    if a.stage=='cut':
        print(f'Clean cut: {p/"cut.mp4"}; {story:.3f}s; captions/outro not baked')
        return
    body=p/'captioned.mkv'
    if edl.get('captions'):
        # Relative fixed filenames avoid FFmpeg filter escaping of arbitrary paths.
        fonts=p/'fonts'
        shutil.copytree(ROOT/'assets/fonts',fonts,dirs_exist_ok=True)
        ff(['-i','cut-master.mkv','-vf',"ass=filename=captions.ass:fontsdir=fonts",'-c:v','libx264','-preset','fast','-crf','18','-c:a','copy',body.name],cwd=p)
    else:
        shutil.copy2(p/'cut-master.mkv',body)
    pieces=[body]
    if edl.get('outro',True):
        outro=ROOT/read(ROOT/'assets/brand.json')['outro']['path']
        normalized=cache/f'outro-pcm-{key([digest(outro),edl["canvas"]])}.mkv'
        if not normalized.exists():
            clip_render(outro,normalized,0,duration(probe(outro)),edl['canvas'])
        pieces.append(normalized)
    join(pieces,p/'unmastered.mkv')
    master(p/'unmastered.mkv',p/'final.mp4')
    write(p/'final-state.json',{'state':state,'file_sha256':digest(p/'final.mp4')})
    write(p/'credits.json',{'user_material':['source footage','Ducky logo','instagram-end.MOV'] if edl.get('outro') else ['source footage'], 'fonts':['Montserrat (OFL)','Manrope (OFL)','Noto Sans Tamil (OFL)'],'sounds':[],'library_ledger':str(ROOT/'assets/sources.json')})
    print(f'Final: {p/"final.mp4"}; FFmpeg caption route. Warnings: {warnings}')


def master(source,out):
    first=ff(['-i',source,'-vn','-af','loudnorm=I=-16:TP=-1.5:LRA=11:print_format=json','-f','null','-'])
    m=re.findall(r'\{\s*"input_i".*?\}',first.stderr,re.S)
    measure=json.loads(m[-1]) if m else None
    if not measure or not all(math.isfinite(float(measure[k])) for k in ['input_i','input_tp','input_lra','input_thresh','target_offset']):
        ff(['-i',source,'-c:v','copy','-c:a','aac','-b:a','192k','-movflags','+faststart',out])
        return
    filt='loudnorm=I=-16:TP=-1.5:LRA=11:'+':'.join(f'{dst}={measure[src]}' for dst,src in [('measured_I','input_i'),('measured_TP','input_tp'),('measured_LRA','input_lra'),('measured_thresh','input_thresh'),('offset','target_offset')])+':linear=true'
    ff(['-i',source,'-c:v','copy','-af',filt,'-c:a','aac','-b:a','192k','-ar','48000','-movflags','+faststart',out])


def finish(a):
    p=Path(a.project).resolve()
    _,_,_,_,_,state=load_validated(p)
    file=Path(a.file).resolve() if a.file else p/'final.mp4'
    previous=p/'final-state.json'
    if previous.exists() and read(previous)=={'state':state,'file_sha256':digest(file)}:
        print('Final already mastered for this exact file and plan')
        return
    temp=file.with_name(file.stem+'.mastering.mp4')
    master(file,temp)
    temp.replace(file)
    write(previous,{'state':state,'file_sha256':digest(file)})
    print(f'Mastered local render: {file}')


def qa(a):
    p=Path(a.project).resolve()
    meta,edl,rows,story,warnings,state=load_validated(p)
    file=Path(a.file).resolve() if a.file else p/'final.mp4'
    info=probe(file)
    outro=ROOT/read(ROOT/'assets/brand.json')['outro']['path']
    expected=story+(duration(probe(outro)) if edl.get('outro',True) else 0)
    actual=duration(info)
    errors=[]
    statefile=p/'final-state.json'
    if statefile.exists() and read(statefile)['state']!=state:
        errors.append('Final render belongs to a previous plan/transcript')
    if statefile.exists() and read(statefile).get('file_sha256')!=digest(file):
        warnings.append('Export differs from the recorded final; use finish to master and record this render')
    if abs(actual-expected)>max(.15,2/edl['canvas']['fps']):
        errors.append(f'Duration differs: expected {expected:.3f}s actual {actual:.3f}s')
    if not has_audio(info):
        errors.append('Missing audio stream')
    vs=video_stream(info)
    if [vs['width'],vs['height']] != [edl['canvas']['width'],edl['canvas']['height']]:
        errors.append('Canvas dimensions differ from plan')
    decoded=ff(['-v','error','-xerror','-i',file,'-f','null','-'])
    loud=ff(['-i',file,'-vn','-af','loudnorm=I=-16:TP=-1:LRA=11:print_format=json','-f','null','-'])
    m=re.findall(r'\{\s*"input_i".*?\}',loud.stderr,re.S)
    measure=json.loads(m[-1]) if m else {}
    if measure and float(measure['input_tp'])>-1:
        warnings.append('Measured true peak exceeds -1 dBTP; reduce the mastering ceiling and recheck')
    checks=p/'qa'
    checks.mkdir(exist_ok=True)
    times=sorted(set([0,min(.5,actual/2),actual/2,max(0,actual-.1)]+[max(0,min(actual-.05,row['output_start']+delta)) for row in rows for delta in [-1/edl['canvas']['fps'],1/edl['canvas']['fps']]]))
    for start in range(0,len(times),12):
        contact(file,checks/f'frames-{start//12:02}.jpg',times[start:start+12])
    write(checks/'report.json',{'file':str(file),'full_decode_ok':True,'expected_duration':expected,'actual_duration':actual,'audio_measurements':measure,'errors':errors,'warnings':warnings,'visual_review':'PENDING: open sheets, inspect graphics landings and moving playback','audio_review':'PENDING: listen if a playback/listening tool is available; measurements alone are not listening','state':state})
    print(json.dumps({'qa':str(checks),'technical_errors':errors,'loudness':measure,'human_style_review':'Inspect decoded frames and audio before delivery'},indent=2))
    if errors:
        raise ValueError('Technical QA failed; see report')


def doctor(a):
    filters=run([FF,'-hide_banner','-filters']).stdout
    packages={m:importlib.util.find_spec(m) is not None for m in ['faster_whisper','PIL','numpy','requests','librosa','matplotlib']}
    companions={name:(ROOT/'companions'/name/'SKILL.md').exists() for name in ['hyperframes','hyperframes-cli','ffmpeg-skill','synthcut','data-animation','threejs-animation','claude-shorts']}
    files={str(f.relative_to(ROOT)):f.exists() for f in [ROOT/'assets/logo.png',ROOT/'video-assets/instagram-end.MOV',ROOT/'assets/fonts/Montserrat.ttf',ROOT/'assets/fonts/Manrope.ttf',ROOT/'assets/fonts/NotoSansTamil.ttf']}
    report={'ffmpeg':run([FF,'-version']).stdout.splitlines()[0],'ffprobe':run([FP,'-version']).stdout.splitlines()[0],'filters':{name:name in filters for name in ['subtitles','loudnorm','zscale','tonemap']},'packages':packages,'files':files,'companions':companions,'hyperframes_runtime':(ROOT/'.tools/node/node_modules/.bin/hyperframes').exists(),'transcription_performed':False}
    report['core_ready']=all(packages[k] for k in ['faster_whisper','PIL','numpy']) and all(files.values()) and all(report['filters'].values())
    print(json.dumps(report,indent=2))
    if not report['core_ready']:
        raise ValueError('Core runtime/assets incomplete')


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    sub=parser.add_subparsers(dest='command',required=True)
    for name in ['context','inspect']:
        s=sub.add_parser(name);s.add_argument('video');s.add_argument('--out')
    s=sub.add_parser('transcribe');s.add_argument('project');s.add_argument('--model',default='small');s.add_argument('--language',default='auto');s.add_argument('--force',action='store_true');s.add_argument('--initial-prompt');s.add_argument('--start',type=float);s.add_argument('--end',type=float)
    s=sub.add_parser('review');s.add_argument('project');s.add_argument('--language',default='auto')
    s=sub.add_parser('words');s.add_argument('project');s.add_argument('--start',type=float,required=True);s.add_argument('--end',type=float,required=True)
    for name in ['summarize','plan','validate']:
        s=sub.add_parser(name);s.add_argument('project')
    s=sub.add_parser('render');s.add_argument('project');s.add_argument('--stage',choices=['cut','final'],default='cut')
    s=sub.add_parser('hyperframes');s.add_argument('project');s.add_argument('--force',action='store_true')
    s=sub.add_parser('qa');s.add_argument('project');s.add_argument('--file')
    s=sub.add_parser('finish');s.add_argument('project');s.add_argument('--file')
    sub.add_parser('doctor')
    a=parser.parse_args()
    if a.command=='hyperframes':
        from hyperframes_project import build
        build(a)
    else:
        globals()[a.command](a)


if __name__=='__main__':
    try:
        main()
    except (ValueError,RuntimeError,FileNotFoundError,KeyError,StopIteration) as e:
        print(f'ERROR: {e}',file=sys.stderr)
        sys.exit(1)
