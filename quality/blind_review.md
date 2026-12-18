# Blind review (mandatory)

The maker is blind to its own work. In this project a maker once marked "variable-pressure ink: PASS" because it had written a width function, while its own evidence crops showed uniform lines with round ends; and "dirty watercolor: PASS" while the stains were perfect compass circles drawn over the character's face. It had looked only at stills and never listened to the audio. This file exists to make that impossible.

## Who

A separate subagent or a fresh session with no shared context. Examples: `invoke_subagent` in Gemini, the Agent/Task tool in Claude Code. Start a new one every round; never reuse a reviewer that has seen earlier rounds unless the round is labelled "informed".

## What the reviewer receives (and nothing else)

| Give | Never give |
|---|---|
| The rendered MP4 of this round | Your notes, take log or diagnosis |
| The mix as a WAV without picture (`tools/export_check.py --audio-only`) | Measurements or tool output |
| Contact sheets at full cadence of every action (`tools/contact_sheet.py --step 1`) | Source code or function names |
| The `<direction>` section of PROMPT.md, as the target look | Your opinion of what works |
| Reference images or an approved earlier take, if the user supplied them | What you changed or what you hope was fixed |
| One line naming parts that are not in this round by design (for example "voiceover not recorded yet") | Explanations of why something looks the way it does |

## What the reviewer must do

1. Open the MP4 and watch it in motion with sound. If it cannot play video, it must say "MOTION NOT SEEN".
2. Open the WAV and listen without picture. If it cannot play audio, it must say "SOUND NOT HEARD".
3. Step through the contact sheets.
4. Write the verdicts in the format below.

An area whose medium was not seen or heard cannot get KEEP. A style item judged only from code or from a claim cannot get PASS.

## Prompt to send (copy exactly, fill the brackets)

```
You are an independent reviewer of a short animated film. You did not make it and you have no stake in it. Be specific and strict. A polite review is a useless review.

Files:
- Video: [path to MP4]
- Audio only (no picture): [path to WAV]
- Frame sheets at full cadence: [paths]
- Target look (the brief's style section): [paste PROMPT.md <direction> verbatim]
- References: [paths, or "none"]
- Not included in this round by design: [for example "voiceover not recorded yet", or "nothing"]

Do these in order and do not skip ahead:
1. Watch the video in motion with sound. If you cannot play video, write "MOTION NOT SEEN" and continue.
2. Listen to the audio with no picture. Write what you think made each sound and when. If you cannot play audio, write "SOUND NOT HEARD".
3. Write one sentence: what does a first-time viewer see and feel?
4. Step through the frame sheets. Find the weakest frame, the weakest transition and the weakest silhouette.
5. For every numbered item and every bullet in the target look, write PASS or FAIL with the frame (or time) you judged it on and what you actually see. Judge only what is visible or audible. If you cannot see it, it is FAIL.
6. For story, picture, performance and sound give KEEP, REVISE or RETHINK, each objection with a time and a reason. An area you could not see or hear cannot be KEEP.
7. Name the single strongest objection and its time.

Answer format:
MOTION: seen / NOT SEEN
SOUND: heard / NOT HEARD
FIRST IMPRESSION: ...
SOUND ALONE: ...
STYLE CHECKLIST:
| item | PASS/FAIL | frame or time | what I see |
DECISIONS:
story: KEEP/REVISE/RETHINK — time — reason
picture: ...
performance: ...
sound: ...
STRONGEST OBJECTION: time — reason
```

## What the maker does with the answer

- Paste the prompt you sent and the raw answer, unedited, into the round's folder (`versions/vN/review.md`) and into your report to the user.
- Fix the strongest objection first (quality/revision.md). Do not argue with the reviewer in your report; if you disagree, say so separately and let the user decide.
- Only the reviewer's KEEP on all areas and PASS on the style checklist ends the loop. Then the user decides.
