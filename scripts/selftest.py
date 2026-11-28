#!/usr/bin/env python3
"""Small real-media smoke test. Generates fixtures; never transcribes user footage."""
from pathlib import Path
import argparse
import contextlib
import io
import tempfile
import ducky_edit as d


def main():
    with tempfile.TemporaryDirectory(prefix="ducky-edit's ") as td:
        root=Path(td)
        source=root/'fixture.MOV'
        d.ff(['-f','lavfi','-i','testsrc2=size=160x284:rate=30:duration=2','-an','-c:v','libx264','-pix_fmt','yuv420p',source])
        p=root/'project'
        with contextlib.redirect_stdout(io.StringIO()):
            d.inspect(argparse.Namespace(video=str(source),out=str(p)))
        assert not (p/'transcript.json').exists(), 'inspect must not transcribe'
        assert not (p/'audio.wav').exists(), 'silent source must not invent audio evidence'
        meta=d.read(p/'analysis.json')
        d.write(p/'transcript.json',{'source_sha256':meta['sha256'],'words':[{'start':.2,'end':.6,'text':'first'},{'start':1.2,'end':1.6,'text':'second'}]})
        edl={'version':1,'source_sha256':meta['sha256'],'canvas':{'width':160,'height':284,'fps':30},'clips':[{'start':1,'end':2,'fit':'contain'},{'start':0,'end':1,'fit':'cover'}],'captions':True,'outro':False,'visuals':[],'sfx':[]}
        d.write(p/'plan.json',edl)
        _,_,_,length,_,_=d.load_validated(p)
        mapped=d.read(p/'timing-map.json')['words']
        assert [w['text'] for w in mapped]==['second','first']
        assert abs(mapped[0]['start']-.2)<.001 and abs(mapped[1]['start']-1.2)<.001
        assert length==2
        edl['clips'][0]['start']=1.3
        d.write(p/'plan.json',edl)
        try:d.load_validated(p)
        except ValueError as e:assert 'splits spoken word' in str(e)
        else:raise AssertionError('Split-word cut was accepted')
        edl['clips'][0]['start']=1
        d.write(p/'plan.json',edl)
        with contextlib.redirect_stdout(io.StringIO()):d.render(argparse.Namespace(project=str(p),stage='final'))
        final=d.probe(p/'final.mp4')
        assert d.has_audio(final), 'silent sources must render with a consistent silent audio track'
        assert abs(d.duration(final)-2)<.08
        assert source.is_file() and d.digest(source)==meta['sha256'], 'source was altered'
        # Cached artifacts from a different source must never pass validation.
        bad=d.read(p/'transcript.json');bad['source_sha256']='different';d.write(p/'transcript.json',bad)
        try:d.load_validated(p)
        except ValueError as e:assert 'another source' in str(e)
        else:raise AssertionError('Stale transcript was accepted')
    print('PASS: silent MOV decoding, inspect without ASR, reordered timing map, split-word rejection, stale-transcript rejection, real caption render, source preservation')


if __name__=='__main__':main()
