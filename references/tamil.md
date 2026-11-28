# Tamil and mixed Tamil-English editing

The current agent handles the meaning, take selection, hook, visual explanations and final review. Use its existing reasoning and available audio/video tools. Do not create another AI session or use Gemini/ElevenLabs/hosted transcription. Python automates media and timing; it cannot certify semantic understanding. Never claim to have heard or understood words from a file unless the available evidence supports it.

## Recognize once, review locally

Known Tamil or Tamil-dominant mixed speech:

```bash
python SKILL/scripts/ducky_edit.py transcribe PROJECT --language ta --model small
```

Use the multilingual model: `.en` models are rejected unless English is explicit. The helper sets `task=transcribe`, not translate. A Tamil language hint does not require translating spoken English terms into Tamil; ASR can still normalize code switching incorrectly, so review technical names against the recording/screens. Optional `--initial-prompt 'HyperFrames, FFmpeg, Ducky'` is a short verified terminology hint, never a script to hallucinate. Keep spoken Tamil in Tamil script, English technical terms as spoken, and the creator's colloquial phrasing. Tanglish or English subtitles require the user's request and a separately reviewed translation/caption track; do not replace source words/times with translated tokens.

Read transcript.md once for the complete story, plus speech-review.md. `review PROJECT --language ta` flags missing Tamil script, unexpected ASR language, low confidence, suspicious word timing and speech overlapping silence candidates. Flags indicate uncertainty, not automatic deletion. Check names, numbers, negation, jokes, sarcasm and code switching even when confidence is high. If a source is truly English with a brief Tamil aside, use the actual dominant language and review that aside separately.

For an observed bad section, retry only that **source-time** window, with a little contextual audio:

```bash
python SKILL/scripts/ducky_edit.py words PROJECT --start 12 --end 18
python SKILL/scripts/ducky_edit.py transcribe PROJECT --language ta --model large-v3-turbo --start 11 --end 19
```

Use the cached model when possible; a larger model can need a free one-time download and more local compute. A window retry writes a cached proposal with full-source timestamps restored; it never changes transcript.json. Review it against available audio and surrounding context, then merge only verified word text/timings into transcript.json, keeping words sorted and preserving unaffected words. If wording changes, old token-level times may no longer be valid: verify/realign them or use an honestly timed phrase caption without invented per-word highlights. For a long uncertain area, prefer a small number of coherent windows over many tiny calls. Do not retry the complete recording just to change styling.

After corrections run `summarize PROJECT`, `review PROJECT --language ta`, then `validate PROJECT`. A full transcript replacement using `--force` backs up the previous corrected transcript. When evidence cannot resolve a material phrase, keep its original delivery and flag the uncertainty; ask the user only if the meaning is essential and cannot be established locally. Do not pretend confidence or fabricate a translation.

## Understand and edit the actual story

Record a compact beat sheet in project.md: source interval → short Tamil quote/meaning → narrative purpose → visual explanation → landing word. Keep only the active edit decisions; do not duplicate the transcript or translate the whole recording merely for internal planning.

Select complete thoughts. Preserve negation such as இல்லை, வேண்டாம் and முடியாது, qualifiers, respectful address and suffixes attached to English words. An ASR word boundary is not always a safe linguistic boundary; do not detach a negation/auxiliary to make a faster cut. Keep punchlines and reactions together. Never replace colloquial speech with a formal rewrite to make subtitles look polished.

Match graphics to the Tamil sentence's meaning. On “இரண்டு வழிகள்” a two-branch diagram may explain the idea; on a software action show the real screen/action; on a number show that verified number and units. These examples are visual mappings, not claimed source quotes. Use mapped **output** word times for entrances, emphasis and sound; land the graphic on the spoken keyword after cuts/reordering. Preserve speech under cutaways and keep its speed at 1×.

## Tamil caption checks

Use the bundled Noto Sans Tamil for Tamil words and Montserrat for Latin-only words in the same HyperFrames caption. Shape whole words, including vowel signs/pulli; never animate Unicode characters separately. The chunk helper counts reading units without counting combining marks as separate letters, keeps original word strings, and uses at most three words in Tamil/mixed chunks. Measured rendered width still decides fit; shorten groups before shrinking type to an unreadable size.

Inspect the longest Tamil word, a mixed-script line, a negated phrase, a caption at a cut, and the exact graphics landing. Check correct vowel signs, no missing-glyph boxes, readable spacing, active-word timing, face/UI clearance and the complete outro. Technical test fixtures can prove text rendering and timing arithmetic; only reviewing actual Tamil footage can establish recognition accuracy and editorial meaning.
