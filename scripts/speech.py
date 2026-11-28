"""Small multilingual speech utilities; no models, APIs or semantic guesses."""
from __future__ import annotations
import math
from pathlib import Path
import unicodedata


def contains_tamil(text):
    return any('\u0b80' <= char <= '\u0bff' for char in text)


def caption_units(text):
    """A reading-length heuristic, not a full grapheme segmenter. Never splits text."""
    return sum(not unicodedata.category(char).startswith('M') and char not in '\u200c\u200d' for char in text)


def transcription_options(model, language, initial_prompt=None):
    language={'tamil':'ta','tamil-english':'ta','ta-en':'ta','english':'en'}.get(language.lower(),language.lower())
    if str(model).rstrip('/\\').lower().endswith('.en') and language!='en':
        raise ValueError('English-only .en models require --language en. Use a multilingual model such as small with --language ta for Tamil/mixed speech.')
    return {'model':model,'language':language,'task':'transcribe','initial_prompt':initial_prompt or None,'word_timestamps':True,'vad_filter':True,'beam_size':5,'compute_type':'int8','device':'cpu'}


def review_data(transcript, analysis, expected_language='auto'):
    words=transcript.get('words',[])
    expected_language={'tamil':'ta','tamil-english':'ta','ta-en':'ta'}.get(expected_language,expected_language)
    flags=[]
    def flag(kind,start,end,text):
        flags.append({'kind':kind,'start':start,'end':end,'detail':text})
    tamil_count=sum(contains_tamil(w.get('text','')) for w in words)
    latin_count=sum(any('a'<=c.lower()<='z' for c in w.get('text','')) for w in words)
    if not words:
        flag('empty_transcript',0,analysis['duration'],'No recognized words; inspect actual speech before planning a talking-head edit.')
    if expected_language=='ta' and words and not tamil_count:
        flag('missing_tamil_script',0,analysis['duration'],'Tamil was requested but ASR contains no Tamil script. Check the recording, language and task; do not silently translate or transliterate.')
    if expected_language=='ta' and transcript.get('language') not in [None,'ta']:
        flag('language_mismatch',0,analysis['duration'],f'ASR language is {transcript.get("language")!r}; verify against the actual Tamil/mixed speech.')
    previous_end=0
    for i,w in enumerate(words):
        s,e=w.get('start'),w.get('end')
        text=w.get('text','')
        if not isinstance(s,(int,float)) or not isinstance(e,(int,float)) or not math.isfinite(s) or not math.isfinite(e) or not 0<=s<e<=analysis['duration']+.1:
            flag('invalid_timing',None,None,f'Word {i} has invalid source timing: {text}')
            continue
        if s<previous_end-.08:
            flag('overlapping_words',s,e,f'Check this source boundary: {text}')
        probability=w.get('probability',1)
        if isinstance(probability,(int,float)) and (not math.isfinite(probability) or probability<.6):
            flag('low_confidence',s,e,text)
        if e-s>1.8:
            flag('long_word_window',s,e,f'Check alignment; a long Tamil word can be legitimate: {text}')
        for silence in analysis.get('silence_candidates',[]):
            overlap=max(0,min(e,silence['end'])-max(s,silence['start']))
            if overlap/(e-s)>.8:
                flag('speech_in_silence_candidate',s,e,f'Possible soft speech or ASR hallucination; listen before changing: {text}')
                break
        previous_end=e
    return {'source_sha256':analysis['sha256'],'expected_language':expected_language,'recognized_language':transcript.get('language'),'word_count':len(words),'tamil_word_count':tamil_count,'latin_word_count':latin_count,'flags':flags,'note':'These are mechanical review candidates, not semantic understanding or proof of accuracy. The current agent reviews meaning and the recording.'}
