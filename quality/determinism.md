# Determinism, clock and export

Adapted from cpp-3d-styles `references/printing.md`. Frame rates, boil rate and encoder settings come from PROMPT.md.

## One clock

- Derive all time from integer frame numbers of the edit (30 fps per PROMPT.md). Camera, characters, boil state, captions and sound events read the same clock.
- The boil cycle is a function of the frame number and a fixed seed, so it is identical on every render.
- One event drives everything that belongs to it: the pose, the prop, its shadow and its sound.
- Use a fixed seed per entity. Never seed from wall-clock time.

## Isolated frame equals sequence frame

A frame rendered alone must be byte-identical to the same frame rendered in sequence. Test this on a few frames per shot with `tools/same_frame.py` (render with `--frame N`). Any state carried between frames (simulations, smoothing) must be warmed up or seeked to the right frame.

## Cuts and audio boundaries

- A cut can take frames 72–95 of an action and place them at frames 48–71 of the edit. The action continues from its own frame 72. Sound for that cut starts at edit frame 48.
- Compute audio sample boundaries by rounding the **cumulative** edit frame × sample rate ÷ fps. Never round per shot.
- Keep the voiceover, SFX and caption timing on the same edit clock.

## Measure before a long render

Measure the most expensive frame at final size. Estimate the full render from it. Test that an interrupted render can resume without changing finished frames.

## Verify the export

After encoding, run `tools/export_check.py` on the delivered file and check:

- First frame is the intended first frame (not black, not a preview frame).
- Duration and frame count match the edit.
- No frozen or duplicated frames except intended holds (deadpan freezes keep the boil moving).
- Audio and picture are in sync at the first transient and a late one.
- Loudness matches PROMPT.md and there is no clipping.

A format check cannot tell which creative revision is on screen. Look at the frames.
