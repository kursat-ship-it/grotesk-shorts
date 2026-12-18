# Quality workflow

These rules are adapted from the production and review guidance of [cpp-3d-styles](https://github.com/petergpt/cpp-3d-styles) (MIT, see [quality/NOTICE.md](quality/NOTICE.md)). Only the parts about checking, revising and approving work were taken. Style, medium, stack, frame rate and gates come from [PROMPT.md](PROMPT.md) and are not changed here.

## The standard

A gate is passed when the work convinces a viewer in motion, not when a number passes. Measurements locate problems. They never approve a take on their own. One still per shot cannot establish motion quality.

## The loop (run inside every gate before showing the user)

1. **Render** the material the gate asks for, at the gate's own resolution and frame rate.
2. **Cold read.** Before reading your own notes, measurements or the brief, watch the render at speed with sound, then step through it frame by frame. Write the first impression in one sentence. See [quality/review.md](quality/review.md).
3. **Decide** separately for story, picture, performance and sound: KEEP, REVISE or RETHINK. Give the time and the reason for every objection.
4. **Diagnose** the largest single defect down to its cause in the code.
5. **Change one cause.** Keep the last good take. Re-render the whole beat, not only the bad frame. See [quality/revision.md](quality/revision.md).
6. **Compare** the new take with the previous one side by side at the same size and speed. Revert anything that got worse.
7. **Log** the round in `versions/TAKES.md`.

Repeat until every area is KEEP, then show the user.

## Stop and report to the user when

- PROMPT.md asks for a confirmation at this gate.
- A creative choice is needed that PROMPT.md does not settle.
- The same defect survived 3 rounds. Then propose a different construction instead of more polish.
- 10 rounds have run in this gate.

When reporting, give the take log, the current render, the strongest remaining objection with its time, and an honest status. Never present known weak points as finished. If the work is not ready, say "not ready" and why.

## Detailed rules

| File | Use it for |
|---|---|
| [quality/review.md](quality/review.md) | Cold reading, decisions, checking the exact export |
| [quality/revision.md](quality/revision.md) | Takes, versions, finding the first wrong frame, changing one cause |
| [quality/determinism.md](quality/determinism.md) | Frame clock, seeds, edit clock, audio sample boundaries, export verification |
| [quality/story.md](quality/story.md) | Premise, want and resistance, comedy, weakest inference, last action |
| [quality/performance.md](quality/performance.md) | Acting beats, weight, hands, faces, Gross-Up detail, torn or squeezed material |
| [quality/camera.md](quality/camera.md) | What each shot reveals, screen-space tracking, cuts and smash-cuts |
| [quality/sound.md](quality/sound.md) | Point of listening, foley from contact, stems, blind listening, the encoded mix |
| [tools/README.md](tools/README.md) | Check scripts and the debug hooks the renderer must provide |

## Tools in the loop

- Step 1 (render): also render the `--no-boil` and `--no-finish` variants of any shot under review, and dump rig and boxes.
- Step 2 (cold read): `export_check.py` (write the mix and listen without picture first), then `contact_sheet.py` on every action at full cadence.
- Step 4 (diagnose): `motion_check.py`, `rig_check.py`, `caption_check.py`, `same_frame.py`.
- Step 6 (compare): `side_by_side.py`.

## Checks at each gate of PROMPT.md

| Gate (PROMPT.md) | Run before showing the user |
|---|---|
| 1. Story & length | story.md: "What will someone stay to find out?" on every pitch. Drop pitches that fail. |
| 2. Script & titles | story.md in full: want and resistance, comedy, weakest inference, last action, missing shot. Mark the hardest beat of the script (usually a Gross-Up or a hand action). |
| 3. Voiceover upload | sound.md: listen to the take alone, note every closure, pause and breath the mouth and timing must follow. Do not alter the voice. |
| 4. Design sheet & contact sheet | performance.md on every rig: hands (construction, opposing thumb, fixed lengths with `rig_check.py`), faces turning from front to three-quarter to profile, Gross-Up detail. camera.md on the contact sheet: what each shot reveals, delete-a-shot test. Before the sheet goes out, rehearse the hardest beat in motion (a few seconds, final rigs, representative sound) and run the loop on it. A still cannot pass this. |
| 5. 10-second draft | Full loop with all tools. Cold read first. performance.md, camera.md and sound.md on every beat in the 10 seconds, including the Gross-Up cut and the deadpan freeze. |
| 6. Final master | Full loop on the whole film, then review.md "Check the exact export" on the delivered file. |

## Where PROMPT.md wins

These quality-source rules are deliberately not applied, because PROMPT.md decides otherwise: the ban on flat 2D cutout characters, 3D lens and lighting rules, 24 fps, and the advice against a constant noise bed. Note any other conflict in the take log and follow PROMPT.md.
