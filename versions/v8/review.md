# v8 — Gate 4, blind review round 7 (rolling wheel, pıt on the cut)

Reviewer: fresh general-purpose subagent, no shared context. Prompt: versions/v8/review_prompt.txt (verbatim).
Wrapper: same as v4 with the rv8 scratch folder.

Maker's note (not shown to the reviewer): the wheel does rotate, 1.8 deg per frame (angle = travel / R, 55 deg/s at 286 px/s);
the reviewer compared stills 10 frames apart (18 deg) and read the 5-bolt hub as unchanged.

## Raw answer (as received, extracted from the reviewer's hand-back)

MOTION: NOT SEEN. I cannot play video in real time. I decoded all 165 frames (540x960, 30 fps, 5.5 s), stepped through them and measured frame-to-frame differences. Timing judgements come from that, not from watching it play.
SOUND: NOT HEARD. I cannot listen. I measured the WAV (48 kHz mono, 5.5 s) as a waveform and spectrum: loudness every 50 ms, energy per frequency band, and peaks. Everything under SOUND ALONE is worked out from those numbers.

FIRST IMPRESSION: A tiny hedgehog guard stands with his back to the left in a car park lit by a sharp diagonal beam. A white "KEMAL LASTİK" truck backs in from the left, beeping, and its wheel slides over him without him ever noticing. Silence, then a cut to an overhead view of a tyre print with his flattened cap and one bent gold spine. You get the joke (his own company runs him over). It lands as a neat illustrated cutaway rather than a shock, because you never see the wheel actually touch him.

SOUND ALONE (from the measurements):
- 0.00–3.50: a steady hum around 100 Hz throughout, probably fluorescent-light buzz or room tone. Short bright clicks at 0.14, 0.45, 0.87, 1.20, 2.30, 2.40, 3.10 and 3.45 s, probably water drips or crackle.
- A 1180 Hz reversing beep, about 0.2 s on and 0.2 s off, eight beeps: 0.50, 0.90, 1.30, 1.70, 2.10, 2.50, 2.90 and 3.30 s.
- A low rumble (20–80 Hz) that grows by about 15 dB from 0.0 to 3.4 s. This reads as the truck engine getting closer.
- 3.53–3.98: the sound drops about 20 dB to near silence (about 0.45 s, as the script asks), with only a faint low hum left.
- 4.00: one sharp hit with most energy at 250–900 Hz. This is the "pıt". It is about as loud as the earlier drip clicks, so it is not "minicik" (tiny).
- 4.05–5.50: the hum returns with irregular bright clicks at 4.30, 4.45, 4.64, 4.71, 4.84, 5.16 and 5.36 s, probably drips or crackle under the close-up.
- No accordion sting and no voice, which matches the brief: the voiceover is not recorded yet.

FRAME SHEETS:
- Note: sheet_ending_a.png steps every 6 frames, not "full cadence" as the prompt says. sheet_ending_b.png steps every 3 frames.
- Weakest frame: f114–f117 (3.80–3.90 s). Kemal has simply vanished. The wheel sits still on clean floor with no cap, spine, squash or mark. The death happens off-screen between f108 and f114, and this frame shows an empty truck.
- Weakest transition: f105→f114 (3.50–3.80 s), where the wheel "meets" Kemal. It is a layer passing in front of him, not contact. The wheel does not turn (the hub bolts point the same way at f90, f100 and f108), so the truck slides like a cut-out. Kemal is covered over about 6 frames with no squash, recoil or impact frame.
- Weakest silhouette: Kemal at 0.00–3.50 s, about 140 px tall in a 960 px frame. Only the cap, spines and nose read. From f90 to f105 his dark spines merge into the dark-brown tyre behind him, and his outline almost disappears exactly when it matters.

STYLE CHECKLIST:
| item | PASS/FAIL | frame or time | what I see |
|---|---|---|---|
| 1 Ink & boiling line (overall) | PASS | f1–f12 | Outlines are filled, hand-drawn and change every 2 frames. |
| 1a filled variable-width lines, 3–5 px at 1080, tapered | PASS | f1 Kemal crop, f117 truck | About 2 px at this 540 px render, so about 4 px at 1080. The width varies, and the spines taper to points. |
| 1b sepia-black ink, never pure black | PASS | f1 | Darkest pixel is (35,14,0), espresso brown. |
| 1c rust-red fine wrinkle/pore strokes at 70–85% | FAIL | f1–f105 | Not readable at Kemal's size. No rust-red detail lines visible on face or hands. |
| 1d 4-seed boil on 2s, even on frozen poses | PASS | f1 vs f3 difference image | Kemal's outline, the pillar edges, the floor line and the drain grate all shift every 2 frames while he holds still. The 2-frame pattern alternates about 3.0 / 1.2 in mean difference. |
| 2 Dirty watercolour & locked palette (overall) | PASS | f1, f117 | Parchment, slate, moss and brass all present. |
| 2a 5 locked colours | PASS | f1, f117, f140 | Parchment floor and truck, slate shadow, Kemal's skin tone, moss jacket, brass hub stud and gold spine, red captions. |
| 2b wash blotches, ring stains, brush-edge darkening | PASS | f1 wall/floor, f117 truck side | Mottled wall wash, floor puddle stains and grime on the truck. Darkening at brush edges is weak on the truck's flat white side. |
| 3 Grotesque cast (overall) | FAIL | 0.0–3.5 | The character is too small for any grotesque detail to read. |
| 3a lumpy head 40–50% of body, tiny clustered features | FAIL | f1 | The head is roughly 40% of the body, but the features are a few pixels. The clustering cannot be read. |
| 3b silhouette: hunch, veined nose, teeth, gums, bloodshot eyes, stubble, patches | FAIL | f1, f93 | Hunch, nose and one tooth are visible. No gums, bloodshot eyes, pinprick pupils or stubble can be seen. |
| 3c bags, jowls, folds, wrinkles | FAIL | f1 | A faint plum eye bag. Nothing else is visible at this scale. |
| 4 Gross-up smash cut (overall) | PASS | 4.00–5.50 | One gross-up, a hard cut on the "pıt". |
| 4a 1–2 per video, 1.2–1.8 s | PASS | 4.00–5.50 | Lasts 1.5 s. |
| 4b dense detail: pores, capillaries, droplets, teeth, stippling plus cross-hatching, chiaroscuro vignette, creeping zoom, micro-tremor | FAIL | f122–f164 | Present: dense stippling, a zoom of about 9% over 1.4 s, a constant shake, and a sparkle on the gold spine. Missing: no cross-hatching, no wet highlights or droplets, and the vignette is mild. It is a flat, evenly lit overhead view rather than strong light-and-shadow. |
| 5 Sets, hands & props (overall) | FAIL | below | Hands and warped sets fail. |
| 5a asymmetric, warped set with hard diagonal two-tone light | FAIL | f1 | The diagonal warm/slate light split is strong and good. But the pillars and wall panels are ruler-straight and level, not warped. |
| 5b hands: padded knuckles, creases, nails at the fingertip | FAIL | f1 | The hands are about 10 px blobs. None of this can be read. |
| 5c every narrated noun shown as a prop | PASS | f60–f117 | "ses" and "geri vites" are carried by the truck, which is on screen. But nothing in the picture says reverse: no reversing lights, no cab for direction, and the wheel doesn't turn. |
| 6 Analogue finishing (overall) | FAIL | below | Grain fails. |
| 6a soften plus unsharp-mask pale rim | PASS | f1 crop | A faint pale halo is visible around Kemal's outline. |
| 6b chroma 2 px off-register | PASS | f1 crop, pillar edges | Red/cyan fringing is visible. |
| 6c lifted espresso blacks, warm grade, edge vignette | PASS | f1, f140 | Blacks are brown, the grade is warm, the vignette is light. |
| 6d luminance-only 16mm grain | FAIL | f1–f9 background | Grain texture shows in stills, but it is frozen. Flat wall areas differ by 0.00 between consecutive frames. |
| 6e captions burned after the pass, razor-sharp | PASS | f6–f90 | Crisp edges with no blur or colour fringe. |

DECISIONS:
story: REVISE
- 0.0–3.5: Kemal shows no reaction at all to "Arkasından bir ses gelir". He hears a reverse beep for 3 s and never twitches or turns an ear. The deadpan needs at least one held beat in which he notices and doesn't move (for example the sniff from the script line "Mis gibi kauçuk"), or the irony is invisible.
- 3.6–3.9: the moment of death is only implied by covering him up. The empty floor at f114–f117 then contradicts the cap shown in the gross-up.

picture: REVISE
- 3.0–3.8: the wheel slides without turning (the bolt pattern never changes), so the truck reads as a cardboard cut-out.
- 3.0–3.5: Kemal's dark spines blend into the dark tyre.
- 3.6–3.8: no squash and no contact frame.
- 1.40: the caption "gelir:" sits on top of Kemal's body.
- 0.2→0.4: "Arkasından bir ses" jumps vertically between f6 and f12.
- 4.0–5.5: the gross-up is a flat, evenly lit overhead view with no cross-hatching or strong light-and-shadow.
- Throughout: frozen grain, and a straight, unwarped set.

performance: RETHINK
- 0.0–3.5: Kemal does nothing except boil. Over 105 frames of a threat coming at him he shows no weight shift, no breath and no eye or ear move. The only motion is the truck sliding.
- 3.6–3.8: no anticipation and no impact pose. The character performs nothing in his own death scene.
- Can't be KEEP anyway, because I did not see it in real-time motion.

sound: REVISE (cannot be KEEP: not heard)
- 3.53: the engine and beeps cut to silence while the picture still shows the truck rolling until about 3.9 s. The silence comes after the wheel has already swallowed him (about 3.6 s), so it does not set up the hit.
- 4.00: the "pıt" lands on the cut, about 0.3–0.4 s after the visible contact, and is as loud as the background drips, so it is neither tiny nor clearly the crush.
- 0.5–3.4: the beep is a clean, synthetic-sounding steady tone with no echo off the car-park walls.

STRONGEST OBJECTION: 3.50–3.90 — the payoff kill is never shown. The truck's wheel slides, without turning, in front of Kemal and simply covers him (f105→f114). There is no contact, no squash and no reaction, and he is gone with no trace before the silence and the "pıt" arrive. The film's final twist happens off-screen, and the sound is out of step with it.

Temporary files: decoded frames, crops and the difference image are in /tmp/claude-0/s/774884960041/scratchpad/rv8/. No repository files were changed.
