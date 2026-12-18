# Performance, hands and faces

Adapted from cpp-3d-styles `references/motion.md` and `references/performance.md`, translated to the 2D cutout rigs, on-twos acting and boiling ink of PROMPT.md. The anatomy is the caricature PROMPT.md describes; the checks are about whether it acts convincingly within that caricature.

## Find the thought

- Choose the part trying to hide a feeling and the part that gives it away.
- Let attention lead: eyes move first, then the head, then the hand. Give each a separate beat (several frames apart, even on twos).
- A hand can keep doing its job while the face gives in. That interval is often the joke.
- Let characters answer at different times. Give a listener something to do with what they heard.
- Play a reaction without its sound. Where does the person first know, and where do they decide to act?

## Weight and support

- Mark the supporting foot, seat or surface in every pose.
- Shift the body before lifting a foot. A landing has a compression and a recovery.
- Decide which part stops last.
- A deadpan freeze can still keep one sign of pressure or breath (besides the boil).

## Hands first

PROMPT.md already sets padded knuckles, crease ticks and nails inside the fingertip. Add:

1. **Construction**: each finger has its own length, taper and resting bend. The thumb attaches at the fleshy base of the palm and turns to oppose the working finger.
2. **Fixed lengths**: rebuild every link from its angle and fixed length; never interpolate end points. Check with `tools/rig_check.py` (1% warning). Deliberate squash and stretch is judged by eye.
3. **Contact has one owner**: the offered hand, the receiving hand and the prop share one moving contact point. Each side has its own approach and release.
4. **A specific grasp**: one finger searches, another braces, a late one gives the game away. Avoid all fingers curling with the same delay.
5. **The release**: after letting go, check the hand clears the prop and the other fingers. A credible pinch can fail at the release.
6. At the decisive instant, check the pose with `--no-finish` and `--no-boil` as well as in the final look.

## Faces

- Both eyes aim at one target. Lids, brows, mouth corners, head and shoulders respond on different beats.
- As the head turns, the near features overlap the far ones (nose over the far eye, jaw over the neck). Sliding features that ignore the turn read as stickers.
- Mouth shapes follow the voiceover's closures and releases, not just its volume. Open mouths clear moustaches so teeth and gums read (PROMPT.md).
- For a Gross-Up, the detail (pores, capillaries, sweat, plaque) stays attached to the moving face through the creep zoom and tremor. It must not slide or boil independently of the surface it belongs to, unless that is the boil itself.

## Material being removed, torn or squeezed

Test the moving boundary: two frames before contact, at the cut and after separation. Keep a piece attached until the tool or hand actually reaches it, then take the detached part clear of the body. Watch the far side of the silhouette as closely as the tool.

## Diagnose a bad moment

Find the first divergence, the worst frame and the recovery. Separate camera, pose, expression and contact. When a hand jumps against a steady background, trace its projected path and joint angles before touching anything else (`tools/motion_check.py --region`, `tools/rig_check.py`).
