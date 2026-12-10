# Learnings

What retros found, newest first. Read before writing any new script. Keep each lesson to one or two lines with the evidence.

## Production notes

- 2026-12-10: The cloud workspace can't reach github.io or CDNs (cdnjs). Clone the app's repo, serve it locally, and route blocked libraries to npm copies in the cue file.
- 2026-12-10: Features that only appear inside Claude (e.g. Flipbook Maker's "Draw it with Claude") don't exist for viewers on the public site. Show the copy-and-paste route instead.

- 2026-12-10: Kokoro needs Python 3.12 (no 3.13 wheels): `uv venv -p 3.12`, `uv pip install kokoro soundfile`, and run with VIRTUAL_ENV set. Its model downloads need huggingface.co AND *.hf.co allowed in Mark's Capabilities settings.
- 2026-12-10: Pressing Play in an app right after loading a file can be ignored while it's still processing. Give uploads 3-4 s to settle before the next click, and check the clip actually animates before building on it.
- 2026-12-10: Playwright's recording keeps running a couple of seconds after the last event, so the clip start can't be inferred from its length. cue_runner now measures the lead-in directly.
- 2026-12-10: For a physical-output app, the real exported file (the PDF's slips) makes a better stand-in than screen capture, and the thumbnails can be built from it too.
- 2026-12-10: Kokoro at speed 0.94 read the ~540-word Flipbook script in 2:40 (af_heart) / 2:57 (am_michael), about 200 words a minute. Budget scripts at ~200 wpm, not 150.

## Audience lessons

_None yet. The first retro goes here._
