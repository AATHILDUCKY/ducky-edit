# Cuts and transitions with editorial intent

Before choosing an effect, understand the outgoing sentence, incoming idea, visible action and viewer's current point of attention. Decide **why to change the picture**, then choose the simplest join that serves it. Keep the user's roughly 3–4-second main-layout rhythm; place the boundary near a meaningful phrase or action rather than dividing every video into identical blocks. Hold longer for comprehension or emotion. Removing a retake or empty pause is a separate source edit and follows safe word edges.

## Choose the join

| Situation | Preferred choice | What to preserve |
| --- | --- | --- |
| Same thought continues and the current picture explains it | Keep the shot; animate only the useful detail | Reading time, expression, gesture |
| New claim, example or emphasis has a clear boundary | Clean cut | Complete phrase, attention target and caption readability |
| A hand, head or object is already moving | Cut on compatible action, when the source permits | Motion direction, posture and believable progression |
| A removed retake creates an awkward jump | Relevant cutaway, or a deliberate modest reframe if resolution permits | Original voice, truthful context; no repetitive punch-in pattern |
| Creator names a process or object | Cut to a concrete demonstration/animation, or use a split if the reaction matters | Current word timing and a clear visual explanation |
| The same object or composition genuinely connects two scenes | Match cut or short geometry morph | Measured anchor position, silhouette/scale and motion direction |
| Full footage becomes a split or a panel changes role | Short masked reveal/window expansion if it makes the spatial relationship clearer; otherwise cut | Face proportions, panel edges and stable caption space |
| Sound should lead into an example, or the speaker should continue over it | J-cut or L-cut/audio bridge when useful | Independent source/output audio and video timing, natural speech and room tone |
| Change is justified only by the music beat or a timer | Reconsider the change | Story and intelligibility take priority over a grid |

Use a small coherent transition vocabulary suited to the video, rather than cycling through effects. Clean cuts can carry much of the edit. The recurring creator/generated/split layouts are options, not a compulsory order. A strong morph is appropriate when it explains a relationship; visual continuity is not a requirement to morph every scene.

## Plan only the decisions that matter

For each scene boundary in `layout-plan.json`, add a concise `incoming` record with its `type`, output `at`, `duration` and `reason`. A cut has duration zero. Include an anchor or action only when the join needs one. For example:

```json
{
  "start": 6.6,
  "end": 9.9,
  "mode": "generated",
  "incoming": {
    "type": "match-cut",
    "at": 6.6,
    "duration": 0,
    "anchor": "same skill-file silhouette and screen position",
    "reason": "The explanation moves from the file's workflow to its structure."
  }
}
```

These records describe editorial decisions; they are not an automatic feature of the FFmpeg helpers. Author the actual join in the chosen composition. Reuse the existing source/output timing map. A J/L cut needs separate audio/video intervals and a renderer that implements them; changing one shared clip start does not create an audio bridge. If the source has no usable action or matching geometry, choose another join instead of inventing continuity. Keep this planning compact and reuse the cached analysis.

## Execute and review

- For a cut, select the exact frame around a verified phrase/action edge. Preserve consonants, negation, natural breaths and meaningful gestures. Do not trim every breath or let a silence detector decide the story.
- For an animated join, start near 160–320 ms, then fit duration to the distance and reading needs. Use restrained easing. Measure the actual outgoing/incoming anchors; avoid a one-frame size, crop or camera jump. Scale a full-frame wipe beyond all corners and check its midpoint for exposed edges. Preserve image proportions and avoid ghosted overlapping faces.
- Separate outgoing/incoming text timing. Keep the caption on its real spoken word and move its band only when the new layout requires it. A transition must not hide the key noun, face, UI action or payoff.
- Choose sound **after** the visual decision. Most clean cuts need no added whoosh. Add a swish for meaningful movement, a quiet impact for a genuine landing or a click for visible contact; align the measured event and preserve speech priority. Keep an empty sound-cue list when no effect is justified.
- Review each join in motion at 1x, plus roughly two frames before/after and the midpoint of animated transitions. Check continuity, face crop, reading time, audio joins and effect timing. If the join calls attention to itself without helping the idea, simplify it or use a cut. If playback is unavailable, inspect sequential frames and record the limitation rather than claiming a moving review.

Carry these checks into final-export QA; a plan entry or a single attractive still does not establish that the transition works.
