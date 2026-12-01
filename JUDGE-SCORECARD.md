# Judge scorecard — Tiny Robot Coffee Buddy Art Jam

Entry: **"Momo the Tiny Robot's First Morning Coffee"** (round 1).
Scored against the 5 published judge criteria, in order (the judge
walks them in order and stops at the first difference).

## Candidates

Three palette variants of the same composition were rendered and
compared (same robot, same pose, same layout; only accent/cup colours
change):

| Variant | Accents | Verdict |
|---|---|---|
| 1 — mint + terracotta (shipped) | mint ears/feet, terracotta mug | **Pick.** Warmest palette, highest cup-vs-body contrast, latte heart and mug heart pop. |
| 2 — sky + mustard | sky ears/feet, mustard mug | Good, but the mustard mug is flatter against the warm background and reads less "coffee". |
| 3 — lavender + cream | lavender ears/feet, cream mug | Rejected: the cream mug nearly disappears against the cream body — the cup stops being the clear subject. |

## Scores for the shipped variant (0–2 per criterion)

1. **Clear subject: tiny robot holding a coffee cup — 2.** One big
   centred robot fills ~60% of the frame; the terracotta mug is large,
   centred at chest height, with a visible coffee surface, latte
   heart, handle, steam, and both paws gripping it. Nothing else
   competes for attention.
2. **Warmth and personality — 2.** Big sparkling eyes, raised happy
   brows, open smile with tongue, blush cheeks, heart-tipped antenna,
   mint ear-bolts and feet, a cream heart on the mug. Reads as a cozy
   little character, not a machine.
3. **Clean, confident craft — 2.** One-capsule body silhouette, one
   consistent dark-brown outline weight, flat fills, tidy edges from
   2x supersampling. No text, no smudged detail.
4. **Colour and light — 2.** Warm peach-to-cream gradient, soft halo
   spotlight, terracotta/mint/coral accents on cream — a cozy morning
   palette throughout.
5. **Fills the frame as one picture — 2.** Robot + cup centred, rug
   grounds the feet, hearts/sparkles/beans kept at the edges, nothing
   crowded or floating.

## Checks

- [x] 300px downscale: robot + cup instantly readable (preview-v2-300.png).
- [x] Gate: valid PNG, exactly 1024x1024, 33,683 bytes (< 1 MiB).
- [x] Deterministic: two runs, identical sha256
      (62f5dc6165472efd29bc80c8a7a956eed4bf69471e7e5861bac9dedba7ccbec4).
- [x] Runtime ~1.2s locally, stdlib only (no Pillow in the sandbox).
- [x] Title names the specific subject + twist (Momo, first morning coffee).
- [ ] Blind round 1 cutoff 13:19 WIB 2026-12-01 — submit before then.
