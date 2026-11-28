# Recorded sound pass

Use a consistent, restrained tactile palette with the light-theme footage/generated/split edit. The main layout changes every 3–4 seconds; effects support visible events inside those scenes. “Premium” is a direction for taste, not a measured quality label. Keep moments without effects so the important accents retain contrast.

## Evidence and design choices

- Salselas et al., *Inducing visual attention through audiovisual stimuli* (2024), found that consistent, synchronous audiovisual events attracted focal attention in their experiment: [paper abstract](https://pubmed.ncbi.nlm.nih.gov/37872670/). Apply this by connecting an effect to the actual movement/contact; the study does not prove that more effects improve social retention.
- *Perceived synchrony for realistic and dynamic audiovisual events* (2015) reports event-dependent timing judgments: [primary paper](https://www.frontiersin.org/journals/psychology/articles/10.3389/fpsyg.2015.00736/full). Do not use one universal psychological offset. Start with frame-accurate contact or a movement's velocity apex, then review the result.
- [iZotope post-production guidance](https://www.izotope.com/community/blog/6-ways-to-use-neutron-3-for-post-production) describes reducing masking between dialogue, sound design and beds. Keep speech dominant; reduce gain or competing frequencies and use sidechain ducking when needed.

The following palette and gain choices are house style, not scientific laws:

| Visible event | Sound role | Placement |
| --- | --- | --- |
| Source window moves or expands | Short airy recorded swish | Its measured energy peak near the movement apex; a little lead-in is natural |
| A substantial object settles/extrudes | Soft, low impact | Attack/peak at the landing, no cinematic explosion |
| Button press | Tactile click | First contact/depression, not cursor arrival far from the button |
| Small node/connector locks | Quiet tick or muted pop | Completion frame; skip low-value repetitions |
| Major payoff | One stronger accent, if justified | Keep voice clear and leave contrast before it |

Choose the cut/transition first using [editorial guidance](cuts-transitions.md), then decide whether a sound serves it. Most clean cuts need no added effect. Do not add a riser to every transition, a pop to every word, or a click where no interaction is visible. An empty cue list is valid when nothing needs emphasis. Avoid piercing high tones, long reverb tails and stacked broadband noise under speech. Modest stereo placement should survive mono.

## Reusable local kit

`assets/sfx/premium-kit/manifest.json` records five CC0 recordings (bamboo whoosh, classic click, soft impact, pop and tick), creators, source pages and SHA-256 hashes. Their Freesound pages were checked on 2026-11-28 and identify CC0. They can be reused in renders and portable projects. Read the ledger when choosing an asset; preserve source credits. Check current terms before newly sourcing or replacing an asset. Do not download another pack for each edit. No hosted generator, API key or paid asset is required.

Write `PROJECT/sound-cues.json` with `cues`: `{time,type,asset,align,peak_dbfs,reason}`. `time` is output seconds and `asset` is relative to that JSON. Optional `duration` fits a recorded swish to the move, `pan` stays modest, and `speech_notch_db` reduces midrange competition. `align` is `peak` for a movement/impact or `onset` for a tactile contact. Use one recorded file per cue; change duration/gain judiciously instead of layering many identical effects.

Build the stem with:

```sh
python SKILL/scripts/sound_pass.py PROJECT/sound-cues.json --out PROJECT/sfx-stem.wav --duration BODY_SECONDS --report PROJECT/sfx-report.json
```

The helper decodes recordings locally with FFmpeg, applies gentle bandwidth/EQ/fades, measures their energy peak, aligns events and writes a 48 kHz stereo stem. It needs the existing NumPy/SciPy environment. It does not mix the final film or classify subjective sound quality.

Mix voice first, then SFX, then an optional quiet bed. Use a speech sidechain or manual gain to prevent effects covering consonants. Keep the complete original outro's own sound and do not double effects over it. Pad/trim stems to the exact picture boundary. Aim near -16 LUFS with conservative peak headroom, initially a -4.5 dBFS limiter ceiling for this style, then measure AAC true peak and mono behavior. Adjust for the actual source rather than forcing the number.

Review the exported mix: full decode, fresh loudness/true-peak measurements, cue waveform/visual alignment, speech/SFX balance and any truncated tails. Earshot can provide model-free measurements with no hosted calls; use its listening features only if already available and authorized. If playback or audio models are unavailable, state that subjective listening was not performed. Provide a few useful review timestamps, not a claim that meters prove the sound is excellent.

Sound-pass workflow inspiration: [Voxyz_ai sound-pass prompt](https://x.com/Voxyz_ai/status/2109358372873183564), as credited in the installed sound-effects skill. This skill's implementation uses its own local mixer and preserves the user's free/local requirement.
