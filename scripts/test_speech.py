#!/usr/bin/env python3
"""Speech orchestration tests with a fake recognizer; no ASR/model downloads."""
import argparse
import contextlib
import io
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import ducky_edit as d
from speech import caption_units,contains_tamil,review_data,transcription_options


class FakeModel:
    calls=[]
    def __init__(self,*args,**kw):pass
    def transcribe(self,audio,**kw):
        self.calls.append(kw)
        word=SimpleNamespace(start=.2,end=.6,word=' வணக்கம்',probability=.95)
        return iter([SimpleNamespace(words=[word])]),SimpleNamespace(language='ta',language_probability=.99)


class SpeechTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory(prefix='ducky-speech-')
        self.addCleanup(self.temp.cleanup)
        self.p=Path(self.temp.name)
        src=self.p/'source.mp4';src.write_bytes(b'not media: mocked ASR orchestration fixture')
        self.meta={'source':str(src),'sha256':d.digest(src),'duration':10,'silence_candidates':[]}
        d.write(self.p/'analysis.json',self.meta)
        (self.p/'audio.wav').write_bytes(b'fake waveform fixture')
        self.mock=patch.dict(sys.modules,{'faster_whisper':SimpleNamespace(WhisperModel=FakeModel)})
        self.mock.start();self.addCleanup(self.mock.stop)
        FakeModel.calls=[]

    def args(self,**kw):
        return argparse.Namespace(**{'project':str(self.p),'model':'small','language':'ta','force':False,'initial_prompt':None,'start':None,'end':None,**kw})

    def transcribe(self,**kw):
        with contextlib.redirect_stdout(io.StringIO()):d.transcribe(self.args(**kw))

    def test_tamil_mode_and_cache(self):
        self.transcribe()
        self.assertEqual(FakeModel.calls[0]['language'],'ta')
        self.assertEqual(FakeModel.calls[0]['task'],'transcribe')
        self.assertEqual(d.read(self.p/'transcript.json')['words'][0]['text'],'வணக்கம்')
        self.transcribe()
        self.assertEqual(len(FakeModel.calls),1)
        self.assertEqual(d.read(self.p/'speech-review.json')['tamil_word_count'],1)

    def test_english_only_model_is_rejected_for_tamil_and_auto(self):
        for language in ['ta','auto','tamil-english']:
            with self.assertRaises(ValueError):transcription_options('small.en',language)
        self.assertEqual(transcription_options('small.en','en')['language'],'en')
        self.assertEqual(transcription_options('small','ta-en')['language'],'ta')

    def test_window_offsets_and_no_automatic_merge(self):
        self.transcribe()
        before=(self.p/'transcript.json').read_bytes()
        with patch.object(d,'ff',lambda args:Path(args[-1]).write_bytes(b'window fixture')):
            self.transcribe(start=5,end=7)
        candidates=[d.read(f) for f in (self.p/'transcripts').glob('*.json')]
        window=next(c for c in candidates if c.get('window'))
        self.assertAlmostEqual(window['words'][0]['start'],5.2)
        self.assertAlmostEqual(window['words'][0]['end'],5.6)
        self.assertEqual((self.p/'transcript.json').read_bytes(),before)

    def test_bad_window_rejected_before_recognition(self):
        with self.assertRaises(ValueError):self.transcribe(start=5,end=None)
        self.assertEqual(FakeModel.calls,[])

    def test_corrected_transcript_backup(self):
        corrected={'source_sha256':self.meta['sha256'],'words':[{'start':1,'end':2,'text':'முன்பு'}]}
        d.write(self.p/'transcript.json',corrected)
        self.transcribe(force=True)
        backup=next((self.p/'transcripts').glob('before-activation-*.json'))
        self.assertEqual(d.read(backup),corrected)

    def test_legacy_cache_does_not_repeat_recognition(self):
        options=transcription_options('small','ta')
        legacy_options={k:v for k,v in options.items() if k not in ['task','initial_prompt']}
        legacy=self.p/'transcripts'/f'{d.key([self.meta["sha256"],legacy_options])}.json'
        d.write(legacy,{'source_sha256':self.meta['sha256'],'language':'ta','words':[{'text':'தமிழ்','start':.1,'end':.5}]})
        self.transcribe()
        self.assertEqual(FakeModel.calls,[])
        self.assertEqual(d.read(self.p/'transcript.json')['words'][0]['text'],'தமிழ்')

    def test_tamil_chunking_preserves_whole_words(self):
        texts=['இந்த','வீடியோ','editing','நல்லா']
        words=[{'text':text,'start':i*.2,'end':i*.2+.18} for i,text in enumerate(texts)]
        cues=d.chunks(words)
        self.assertEqual([w['text'] for c in cues for w in c['words']],texts)
        self.assertTrue(all(len(c['words'])<=3 for c in cues))
        self.assertEqual(caption_units('கி'),1)
        self.assertTrue(contains_tamil('API-ஐ'))

    def test_review_flags_wrong_script_and_silence_without_editing(self):
        data={'language':'en','words':[{'text':'hello','start':1,'end':2,'probability':.3}]}
        meta={**self.meta,'silence_candidates':[{'start':.5,'end':2.5}]}
        report=review_data(data,meta,'ta')
        kinds={f['kind'] for f in report['flags']}
        self.assertTrue({'missing_tamil_script','language_mismatch','low_confidence','speech_in_silence_candidate'}<=kinds)
        self.assertEqual(data['words'][0]['text'],'hello')

    def test_captions_do_not_carry_words_across_a_cut(self):
        cues=d.chunks([{'text':'தமிழ்','start':0,'end':.25,'clip':0},{'text':'editing','start':.26,'end':.5,'clip':1}])
        self.assertEqual(len(cues),2)


if __name__=='__main__':unittest.main()
