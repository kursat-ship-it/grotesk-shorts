# Quality tools

Python 3 with numpy and Pillow, plus ffmpeg/ffprobe (the stack PROMPT.md already uses). They support the loop in [QUALITY.md](../QUALITY.md). Numbers locate problems; the decision is always made by watching at speed.

| Tool | What it checks | When |
|---|---|---|
| `contact_sheet.py` | Every frame of a range, labelled with frame and time | Any action, contact, cut or Gross-Up, after every render |
| `motion_check.py` | Frame-to-frame shift of a region, jumps, identical frames | Camera moves, character moves, cuts |
| `rig_check.py` | Segment-length drift and one-frame joint snaps in 2D rigs | Any shot with hands, arms or a turning head |
| `caption_check.py` | Captions over faces, hands, focal points; outside the safe area | Every gate with captions |
| `same_frame.py` | Frame rendered alone equals the same frame rendered in sequence | Once per shot after a change to rigs, boil or simulation |
| `export_check.py` | Frame count, first frame, holds without boil, audio length, LUFS, true peak, silences; writes the mix for a picture-free listen | Every delivered file (draft and master) |
| `side_by_side.py` | Two takes or a take and a reference at the same height and speed | Every revision round, every reference comparison |
| `compare_tracks.py` | Before/after error traces per feature (from cpp-3d-styles, MIT) | When a revision is measured (lip gap, contact distance) |

## Hooks the renderer must provide

These are debug outputs. They do not change the look or the method of PROMPT.md.

| Flag | Output | Used by |
|---|---|---|
| `--no-boil` | Same render with the boil jitter fixed to state 0 | `motion_check.py` (otherwise the intended boil reads as motion everywhere) |
| `--frame N` | Render one frame alone to PNG | `same_frame.py` |
| `--dump-rig rig.csv` | `shot,frame,chain,joint,x,y` per joint, after constraints, before boil jitter | `rig_check.py` |
| `--dump-boxes boxes.jsonl` | Per frame: caption boxes and protected boxes (`face`, `hand`, `focus`) in final pixels | `caption_check.py` |
| `--no-finish` | Same render without the analog finishing pass | Judging construction and contact without grain, blur or chroma shift |

## Typical round

```sh
python3 tools/export_check.py versions/v4/draft.mp4 --fps 30 --audio-only versions/v4/mix.wav
python3 tools/contact_sheet.py versions/v4/draft.mp4 versions/v4/sheet_action.png --start 120 --end 156
python3 tools/motion_check.py versions/v4/draft_noboil.mp4 --start 100 --end 200
python3 tools/rig_check.py versions/v4/rig.csv
python3 tools/caption_check.py versions/v4/boxes.jsonl --safe 60,1300,960,420
python3 tools/side_by_side.py versions/v3/draft.mp4 versions/v4/draft.mp4 versions/v4/cmp_v3_v4.mp4 --labels v3,v4
```
