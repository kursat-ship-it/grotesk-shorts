# Revision

Adapted from cpp-3d-styles `references/filmmaking.md`, `references/performance.md` and `references/printing.md`.

## Takes and versions

- Every round is a new folder `versions/vN/` (v1, v2, 2.1, 2.2 …) holding the render and the exact source that produced it.
- Never overwrite a take. The take the user approved is the base.
- User feedback takes precedence over earlier review decisions. A user may value one aspect of a rejected take: borrow only that quality.

## Find the first wrong moment

1. Watch the take once at speed. Write the change a viewer should see.
2. Find three frames: the first divergence, the worst frame and the recovery.
3. Trace backwards from the worst frame. The cause often starts several frames earlier (a shoulder rising before a bad profile).

## Change one cause

- Separate camera, pose, expression, contact and sound. Test one explanation per round.
- A persistent offset across poses points to construction. Drift during a turn points to the pivot. A defect confined to one moment points to timing or deformation.
- Re-render the whole beat, including the shot before and after the join, not only the bad frame.
- Compare old and new side by side at speed. Inspect the frames that got worse, not only the ones that got better.
- If repeated rounds move the problem from one feature to another, revisit the shared pose, pivot or camera.
- If the same defect survives 3 rounds, stop polishing and change the construction.

## Take log

One line per round in `versions/TAKES.md`:

```
| take | gate | defect (time) | cause | change | result: better / worse / same | kept? |
```

## Before showing the user

List the defects yourself. Fix the ones that can be fixed. For the rest, say what they are and why they could not be fixed. Never deliver known weak points as finished.
