# Creator, generated visuals, both

The default for spoken-footage edits is a recurring conversation between three layouts:

| Mode | Picture | Use |
| --- | --- | --- |
| `speaker` | Large original footage with restrained title/callout and captions | Hook, personality, reaction, direct invitation |
| `generated` | Full composition of locally authored animation, diagram, UI illustration or relevant 3D | Explain the thing being named; keep the original voice continuous |
| `split` | Useful animation in the upper region, synchronized creator footage in a substantial lower region | Show the explanation and the person at once |

Return to all three modes across the spoken body. **Hold each main layout for 3–4 seconds before changing it.** The user clarified that this is what “frequent” means; do not revert to 1–2-second layout cycling. A short video may only need five scenes. Captions, connector draws, word emphasis and a cursor click may happen within the stable layout. Give difficult concepts more time when needed, and avoid a forced mode quota. Keep the creator visible for a majority of the spoken body. Exclude the supplied outro when estimating this balance. These are house preferences, not an engagement guarantee.

Write a compact `layout-plan.json` with output start/end, mode and narrative purpose for each shot. Use the existing timing map for every visible source window. The split footage must show the current spoken moment; do not substitute a frozen frame, repeated loop or unrelated future/past moment. Reuse corrected ASR and cached source cuts when only the picture treatment changes.

Generated clips mean real authored moving pictures, not a static headline on empty space. Use a concrete visual mechanism: a file unfolding, a connection completing, a waveform playing, a real UI action or a useful 3D transformation. Local HTML/SVG/Canvas/Three.js/HyperFrames and Python/FFmpeg are the default generation tools; this preference does not authorize paid or hosted video generation. Do not invent product interfaces or results. Label illustrative reconstructions in the project's credits/context.

For portrait split scenes, start with the upper 45–50% for animation and the lower 45–50% for footage, with a clear divider/caption band. Inspect actual source frames to crop the lower panel around the whole head, shoulders and relevant gestures. Preserve proportions; never stretch footage. Make the face large enough for expression. Anchor captions in the divider or another empty band, away from the face, essential labels and platform controls. Measure the longest caption and preserve Tamil shaping. Full-screen speaker captions can sit on the chest with a high-contrast backing.

Choose the join using [cuts and transitions](cuts-transitions.md). A clean cut is suitable for a new idea or demonstration; use a moving mask, expanding source window or shared geometry only when it helps explain the relationship. Do not force a transition effect or a fixed layout cycle every 3–4 seconds. Preserve speech at 1x and the same source/output timing in every layout. A split must remain readable on a phone: reduce competing text before shrinking the face or diagram.

Before delivery inspect a frame from each mode, every layout handoff, the face crop and caption extremes. Verify the planned frequency against the actual export, not just JSON labels. Confirm the video keeps moving in lower panels and that the complete original outro appears once. Deliver the final MP4 and editable project. Save observed problems and useful layout choices, rather than repeating ASR or downloading assets for every style revision.
