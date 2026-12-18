# Quality workflow

These rules are adapted from the production and review guidance of [cpp-3d-styles](https://github.com/petergpt/cpp-3d-styles) (MIT, see [quality/NOTICE.md](quality/NOTICE.md)). Only the parts about checking, revising and approving work were taken. Style, medium, stack, frame rate and gates come from [PROMPT.md](PROMPT.md) and are not changed here.

## The standard

A gate is passed when the work convinces a viewer in motion, not when a number passes. Measurements locate problems. They never approve a take on their own. One still per shot cannot establish motion quality.

## Who decides (mandatory)

**The maker never judges its own work.** Every KEEP / REVISE / RETHINK decision and every pass/fail on the style checklist comes from a blind reviewer: a separate subagent or a fresh session with no shared context (for example `invoke_subagent` in Gemini, the Agent/Task tool in Claude Code). If your environment has such a tool, using it is required, not optional. Follow [quality/blind_review.md](quality/blind_review.md) exactly.

- The maker may not write KEEP, GEÇTİ, PASS, OK or any equivalent verdict about picture, performance, story or sound. It only reports what the blind reviewer said.
- "I wrote code for it" is not evidence. A function existing in the code proves nothing about the frame. The only evidence is the rendered picture and the rendered sound.
- If no blind reviewer can be started, say so to the user and stop at the gate. The user (or an outside reviewer the user names) decides. Never substitute your own judgment.

## The loop (run inside every gate before showing the user)

1. **Render** the material the gate asks for, at the gate's own resolution and frame rate.
2. **Blind review.** Start a blind reviewer as described in [quality/blind_review.md](quality/blind_review.md). It watches the MP4 in motion, listens to the WAV without picture, then steps through the frames.
3. **Decisions come from the reviewer**, separately for story, picture, performance and sound: KEEP, REVISE or RETHINK, with the time and reason for every objection, plus the style checklist verdicts.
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

When reporting, give the take log, the current render, the strongest remaining objection with its time, and an honest status. Paste the exact prompt you sent to the blind reviewer and its raw, unedited answer for the latest round. Never present known weak points as finished. If the work is not ready, say "not ready" and why.

## Detailed rules

| File | Use it for |
|---|---|
| [quality/blind_review.md](quality/blind_review.md) | Mandatory blind reviewer: what it receives, what it must do, the prompt to send |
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
- Step 2 (blind review): run `export_check.py --audio-only` to produce the WAV and `contact_sheet.py --step 1` on every action, then hand the MP4, the WAV and the sheets to the blind reviewer.
- Step 4 (diagnose): `motion_check.py`, `rig_check.py`, `caption_check.py`, `same_frame.py`.
- Step 6 (compare): `side_by_side.py`.

## Checks at each gate of PROMPT.md

| Gate (PROMPT.md) | Run before showing the user |
|---|---|
| 1. Story & length | story.md: "What will someone stay to find out?" on every pitch. Drop pitches that fail. |
| 2. Script & titles | story.md in full: want and resistance, comedy, weakest inference, last action, missing shot. Mark the hardest beat of the script (usually a Gross-Up or a hand action). |
| 3. Voiceover (Gemini TTS) | sound.md: the blind reviewer listens to each audition and the full take alone. Check pronunciation of every Turkish word, stress on the punchline, natural pacing (2.1–2.4 words/s), no artefacts, clicks or cut-off endings. Retake a wrong line instead of stretching it. Then note every closure, pause and breath the mouth and timing must follow. |
| 4. Design sheet & contact sheet | performance.md on every rig: hands (construction, opposing thumb, fixed lengths with `rig_check.py`), faces turning from front to three-quarter to profile, Gross-Up detail. camera.md on the contact sheet: what each shot reveals, delete-a-shot test. Before the sheet goes out, rehearse the hardest beat in motion (a few seconds, final rigs, representative sound) and run the loop on it. A still cannot pass this. |
| 5. 10-second draft | Full loop with all tools. Cold read first. performance.md, camera.md and sound.md on every beat in the 10 seconds, including the Gross-Up cut and the deadpan freeze. |
| 6. Final master | Full loop on the whole film, then review.md "Check the exact export" on the delivered file. |

## Where PROMPT.md wins

These quality-source rules are deliberately not applied, because PROMPT.md decides otherwise: the ban on flat 2D cutout characters, 3D lens and lighting rules, 24 fps, and the advice against a constant noise bed. Note any other conflict in the take log and follow PROMPT.md.
