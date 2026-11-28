# Timeline and artifact contract

All times are seconds. Analysis/transcript times refer to **source**; captions, visual beats and SFX refer to **output**. Never copy timestamps across those domains without the map. For a kept clip at output offset O: `t_out = O + t_source - clip.start`. Speech speed is 1×. Reordered/duplicated clips each have their own map row. Do not reuse a caption from one occurrence in another without remapping it.

`inspect VIDEO --out PROJECT` writes analysis.json (full source SHA-256, path, ffprobe streams, duration, silence candidates), full-duration 16 kHz audio.wav when audio exists, thumbnails and contact-sheet.jpg. Filename extension and case do not determine supported media: FFmpeg decoding does. No ASR runs in inspect.

`transcribe PROJECT --model small --language ta` for Tamil/mixed speech (`en` for English, `auto` when unknown) writes a raw transcript keyed by source digest, model, language, transcribe task, terminology hint and optional source window under transcripts/. Full recognition activates transcript.json only if missing or explicitly forced, backing up a previous corrected version. Word records are `{start,end,text,probability}`. It writes compact transcript.md and speech-review.md reports. Probabilities and VAD are clues, not proof. `--start 12 --end 18` creates a cached retry proposal with original source offsets restored; it never merges automatically. `words PROJECT --start 12 --end 17` prints just that source interval. Re-run `summarize PROJECT` and `review PROJECT --language ta` after correcting transcript.json. Never invent word times for translated or untimed text; align locally or use honestly timed phrase captions. See tamil.md for semantic review.

Plan example (the script generates a complete valid starting version):

```json
{
  "version": 1,
  "source_sha256": "from analysis.json",
  "canvas": {"width":1080,"height":1920,"fps":30},
  "clips": [
    {"start":2.1,"end":6.8,"purpose":"truthful hook","fit":"contain"},
    {"start":10.2,"end":18.4,"purpose":"example","fit":"cover","focus_x":0.5,"focus_y":0.4}
  ],
  "captions": true,
  "outro": true,
  "visuals": [{"start":1.5,"end":3.8,"style":"growing-diagram","reason":"show mechanism","anchor_word":"output timestamp from mapped words"}],
  "sfx": [{"at":1.8,"asset":"assets/sfx/pop.wav","gain_db":-15,"reason":"node lands"}]
}
```

Canvas dimensions must be positive/even, fps positive. Every clip interval must lie inside the source; source intervals can reorder. Quantize proposed cut times to output frame boundaries and inspect speech edges. `validate` catches split words, out-of-range intervals, stale source hashes, effects past the story end and disabled/missing assets; writes timing-map.json, captions.json, captions.srt and captions.ass. Visual/SFX records require actual HyperFrames implementation; they are not executable graphics instructions. A clean montage can have no transcript and captions disabled.

`render --stage cut` writes cut.mp4 plus render-state.json. It normalizes clip formats, fits/pads or consciously crops, handles absent audio with silence, applies short audio fades, joins losslessly and caches normalized clips by source hash + exact settings. HDR footage is tone-mapped to SDR Rec.709. It does not bake captions/outro. `hyperframes PROJECT` copies cut.mp4, fonts/logo/outro/GSAP into PROJECT/hyperframes and writes an editable composition plus build-state.json. It refuses to overwrite an authored composition unless `--force`; first preserve edits. A later plan change requires a matching cut/build fingerprint. Captions are timed HTML groups; one span highlights at the real mapped word time. Keep visuals below captions and do not cover the face.

`render --stage final` is a fallback with ASS word highlights and a small chunk-pop animation, then the full outro. It refuses plans with nonempty visuals/SFX to avoid silent loss. For advanced edits, render the HyperFrames composition and then `qa`. Project credits record used assets rather than the entire installed library. The portable package ledger records original source URLs, licenses and hashes for fonts, SFX and vendored projects. Preserve upstream license files.
