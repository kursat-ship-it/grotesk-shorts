# Agent instructions

This repository makes Turkish dark-humor grotesque storybook Shorts entirely in code.

Two documents govern every piece of work. Read both in full before the first action of a session.

1. **[PROMPT.md](PROMPT.md): style and method.** It decides the look, the gates, the tech stack, the frame rates and the deliverables. It is authoritative. Nothing in the quality documents changes the style or the method. Where a quality rule seems to conflict with PROMPT.md, PROMPT.md wins and the conflict is noted in the take log.
2. **[QUALITY.md](QUALITY.md): quality workflow.** It decides how work is checked, revised and approved at each gate of PROMPT.md. It links to the detailed files in [quality/](quality/).

## How the two fit together

- Follow the gates of PROMPT.md in order. Inside each gate, run the quality loop in QUALITY.md before showing anything to the user.
- Stop and wait for the user only where PROMPT.md asks for a confirmation, or where QUALITY.md lists a stop condition. Everything else in the quality loop runs without asking.
- Communicate with the user in Turkish, as PROMPT.md says. Code, comments, logs and these documents stay in English.

## Working files

- `versions/vN/`: one folder per take. Never overwrite a take. The take the user approved is the base for the next change.
- `tools/`: check scripts used by the quality loop.
- `versions/TAKES.md`: the take log, one line per round (see quality/revision.md).
