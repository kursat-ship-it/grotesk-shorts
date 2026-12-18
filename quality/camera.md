# Camera and staging

Adapted from cpp-3d-styles `references/filmmaking.md` (Direct the eye), `references/photography.md` and `references/motion.md`. Camera vocabulary, shot lengths and blur-whips come from PROMPT.md.

## Every shot earns its place

- Decide what each shot reveals, conceals or reinterprets. A wide shot can establish who owns a hand. A side view separates a failed attempt from a retreat. A reverse can show who was listening.
- Try deleting a shot. If nothing is lost about who could see what, leave it out.
- A move should change what we understand. Test a competing angle or a hold.

## Direct the eye

- Block foreground, action and distance together.
- Remove background tangencies by placement and light before anything else.
- Check the ordinary frames leading into and out of the best one, including the widest view and the closest contact.

## Track in screen space

- A well-eased pan plus a well-eased character move can add up to a one-frame leap on screen. Track the subject in screen coordinates as well as in the set.
- Measure the background shift across a move with `tools/motion_check.py --region` on a `--no-boil` render. A sudden change (for example 18, 11, 2, 3 px on consecutive frames) needs a softer camera curve, not a different frame rate.
- 2–3 frame punch-ins and blur-whips are intended; check that what is on either side of them still reads.

## Cuts

- Cut on new evidence. Keep a gesture and its target legible together.
- For a smash-cut into a Gross-Up, check both sides of the cut without the whip: does the viewer know whose face it is and why we are there?
- Preserve geography when reversing the camera.
