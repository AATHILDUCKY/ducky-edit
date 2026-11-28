# Reference-board vocabulary

Keep every motion seekable: paused GSAP timeline, absolute output seconds, fixed or seeded data, local fonts and images. Anticipate a keyword so the *landing*, not just the entrance, coincides with its mapped speech timestamp. Use `power3.out` for reveals, `power2.inOut` for transitions and a restrained back/elastic ease only for a playful accent. Typing and path drawing can be linear when they represent continuous progress. Do not tween clip visibility; animate a child.

| Motif from supplied board | Appropriate use | Construction / restraint |
| --- | --- | --- |
| Route maps | A real journey or location change | Licensed map, correct coordinates, draw route toward named place; label schematic maps |
| Live counters | A spoken measurable quantity | Interpolate to a sourced exact final number on its keyword; state units |
| Big word captions | Punchline, contrast, takeaway | One 90–140 px word, weight 800, 100→105→100% scale; do not cover face |
| Photo stacks | Examples, memories, evidence | 2–4 licensed prints, small alternating rotation, stagger 80–140 ms |
| Cut-out collage | Analogy or concrete object | Subject cutout, paper shadow and restrained parallax; no unnecessary segmentation |
| Hand-drawn board | Mechanism or relationship | SVG path reveal followed by labels; one causal step at a time |
| Paper + highlights | A real quote or passage | Real source excerpt, dark text on warm paper, yellow marker behind current phrase |
| Growing diagrams | Process, hierarchy, branching | Nodes/edges reveal in causal order, labels hold through explanation |
| Search + reveal | A discovery or lookup | Query types into fixed-width layout then result reveals; label mock UI |
| Kinetic type | Contrasts, energetic hook | Whole words slide/settle with meaningful emphasis, not every syllable |
| Screen callouts | Software tutorial | Actual screen capture, cropped detail, arrow/cursor landing on spoken action |
| Chalk writing | A simple conceptual sketch | SVG stroke-dash drawing on charcoal; good contrast; no fake handwriting for long prose |
| Step numbers | Ordered advice | Stable large numeral plus short title; switch at actual step boundary |
| Engraving + lens | Historical/technical detail | Licensed archival print with circular magnifier on a real detail |
| Live app demo | Product workflow | Real recording and explicit click zooms; preserve important UI and readable text |
| Life in weeks | A meaningful time comparison | Correct count and dimensions, progressive reveal; never invented lifespan statistics |
| Product drop | Introducing a real object/book | Licensed product image or real footage; 12–24 px fall, subtle shadow settle |
| B-roll + captions | Showing the named thing | Cut away 1.5–4 s as content needs, retain dialogue; captions render above image |

Useful reusable primitives are in assets/motion/primitives.js. Read only the selected Ghost Editor recipe rather than its entire cookbook. 3D is for an idea that needs depth/motion to explain; do not add a spinning object to unrelated speech. Data-animation is for real numbers with explicit interpolation and correct labels, not decorative fake charts. Every sourced photo/sound has a ledger entry.
