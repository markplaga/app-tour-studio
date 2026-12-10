# App Tour Studio

The reusable parts behind **Mark's Workshop**, the faceless YouTube and Instagram channel where every app Mark builds gets a tour.

Each run of the routine turns one finished app into a launch package: a 3–5 minute landscape tour, two vertical Shorts/Reels, thumbnails, captions, a publish kit, and in-app buttons that let viewers suggest changes and show what they made.

The routine itself is [`skill/app-tour-video/SKILL.md`](skill/app-tour-video/SKILL.md). Claude runs it when Mark says **"run the app tour on &lt;app&gt;"**.

## What's here

| Path | What it is |
| --- | --- |
| `skill/app-tour-video/SKILL.md` | The routine: engagement rules, steps, feedback sweeps, retros |
| `tools/cue_runner.py` | Plays a JSON cue file against an app in headless Chromium and records the footage, with a visible cursor and zoom marks for the edit |
| `cues/example-flipbook.json` | A working cue file for Flipbook Maker |
| `kit/` | The suggestion kit copied into each app's repo: issue forms, CONTRIBUTING, README section, labels, and the Workshop menu |
| `kit/workshop-menu.js` | Drop-in corner menu for any app: Suggest a change, Show what I made, Watch the tour |
| `voice/voice.json` | Channel narrator settings (Kokoro) |
| `brand/brand.json` | Colors, type and layout rules for the video template |
| `tours.md` | Log of every tour: cold-open type, comment question, links. The routine reads it so videos don't repeat themselves |
| `learnings.md` | What each retro found. The routine reads it before writing a new script |

Coming with the first render (the Flipbook Maker pilot): `brand/template/`, the HyperFrames project every tour starts from.

## The community loop

1. A viewer taps **Suggest a change** in an app. GitHub opens a pre-filled suggestion form under their own account.
2. On a feedback sweep, Claude lists suggestions with a recommendation. Mark labels each `approved` or `not-now`.
3. Claude builds approved ones as a pull request that says "Closes #N, suggested by @viewer".
4. Mark merges. The issue closes, GitHub notifies the viewer, and their name goes in the app's README.
5. Good ones become a "You asked, we built it" Short.

Nothing gets built without Mark's label, and nothing gets pushed or posted without his OK.

## Adding the kit to an app

```bash
bash kit/install.sh /path/to/app-repo markplaga/<repo> [https://youtu.be/<tour-id>]
```

It copies the suggestion and bug forms, CONTRIBUTING.md and `workshop-menu.js` into the app, fills in the repo name, and prints the remaining steps:

1. Paste the README section it wrote into the app's README.
2. Add one line before `</body>`:
   `<script src="workshop-menu.js" data-repo="markplaga/<repo>" data-tour="https://youtu.be/<id>"></script>`
3. Create the labels: `bash kit/setup-labels.sh markplaga/<repo>` (needs the GitHub CLI, signed in).
4. Turn on Discussions in the repo settings (Show and tell is one of GitHub's default categories).

Review the diff and push only with Mark's OK.

## Recording footage

```bash
pip install playwright && python -m playwright install chromium
npm install --no-save jspdf@2.5.1                        # only for apps that load jsPDF from a CDN
python3 -m http.server 8765 --directory ../<app-repo> &  # serve the app locally
python3 tools/cue_runner.py cues/example-flipbook.json --out footage
```

Output: `footage/<name>.webm` (1920x1080) and `footage/<name>.marks.json`, which lists when and where each zoom callout and label should go, in video pixels. Cue files support click, type, fill, select, upload, drag (sliders too), hover, scroll, press, eval, mark and label events; see the top of `tools/cue_runner.py`.

- `"zoom": 1.5` makes the app lay out like a laptop window while recording sharp 1920x1080.
- `"routes"` serves files from disk when the workspace can't reach a CDN.
- `"fake_camera"` feeds a video clip in as the webcam for camera apps.
- A visible cursor glides between targets and pulses on clicks; `--no-cursor` turns it off.

Spec: the "App Tour Studio — PRD" doc in Claude.
