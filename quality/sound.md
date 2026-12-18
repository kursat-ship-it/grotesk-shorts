# Sound checks

Adapted from cpp-3d-styles `references/sound.md`. The voiceover is generated with Gemini TTS (PROMPT.md step 3), and the foley engine, drone bed, stings and dead-air dropouts are as PROMPT.md defines them. These checks decide whether each cue tells the right story.

## Make the action audible

1. **Point of listening.** Whose attention are we following? Which sound should disappear at the decision or before the punchline? A close source has detail, an obstructed one a different spectrum, a distant one a place in the room.
2. **Same surfaces for picture and sound.** Drive each foley event from the animated contact: approach speed, pressure, slip, material and release. A squelch, a scrape and a release are different events.
3. **No identical repeats.** A second hit differs because the surface or the performer changed. Repeating the same pressure shape reads as a machine.
4. **Hear it alone first.** Export the effects stem and listen with the picture hidden. What moved, what touched what, what was it made of, when did it stop? If the listener keeps naming the wrong source, change the sound itself before adjusting its level.
5. **Stems.** Render voice, foley, ambience bed and stings as separate stems. Play a disputed cue alone, in the mix and muted. Compare takes at equal loudness. Listen quietly and in mono.
6. **Leave room.** Keep space for the voice, a small reaction and the dead-air dropouts. The bed must not mask the cue that carries the joke.
7. **Accidents.** Anything that resembles a dropout, a click or digital breakup by accident is fixed at the source. Intended dropouts start and end cleanly on the edit clock.

## Voiceover takes

- Listen to the take alone before any picture. Check the exact words, every Turkish suffix and stress, pauses before punchlines, and both ends of every line for clicks, breaths cut short or trailing noise.
- If a line is wrong, retake it with a new direction rather than stretching or speeding it.
- Keep the accepted take lossless with its script and direction, so the build is reproducible.
- Disclose in the description or credits that the voice is AI-generated.

## Check the encoded mix

Run `tools/export_check.py` and listen to the written mix end to end. Check sync at the first transient and at a late one, both ends of every voice line, and the final decay. Then watch with sound and check that every effect matches its contact frame.
