# Flipbook Maker tour (pilot)

The first Mark's Workshop tour. These files rebuild it from scratch in a cloud session.

| File | Does |
| --- | --- |
| `make_cake.py`, `make_montage.py` | Draw the birthday-cake animation and the four montage animations (`assets/*.gif`) |
| `cues/*.json` | One recording per scene, run with `tools/cue_runner.py` against Flipbook Maker served locally |
| `narration.json`, `short_narration.json` | The approved narration, scene by scene |
| `tts.py` | Kokoro narration with word timings: `python tts.py <voice> <outdir> 0.94` (Python 3.12 env, see learnings) |
| `make_flip.py` | Flips the real printed slips (cut from the app's PDF) for the cold open |
| `build.py` | Cuts and retimes clips, writes the HyperFrames tour (`tour/index.html`): zooms from cue marks, labels, cards, captions |
| `build_short.py` | Same for the vertical Short A |
| `make_thumbs.py` | Two thumbnails from the real PDF slips |
| `render_all.sh` | Renders both videos and normalizes loudness to -14 LUFS |

Paths in the scripts assume the working folder `/home/claude/fbtour` with `footage/`, `voice/`, `tour/` and `short/` beside them.
