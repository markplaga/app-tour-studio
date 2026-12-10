#!/usr/bin/env python3
"""Play a JSON cue file against a web app in headless Chromium and record it.

    python3 tools/cue_runner.py cues/example-flipbook.json [--out footage/] [--show-cursor/--no-cursor]

Writes <out>/<name>.webm (the recording) and <out>/<name>.marks.json (when and
where each zoom callout or label should go, in seconds from the start of the
recording and in page pixels).

Cue file:
{
  "name": "s04-drop-it-in",
  "url": "http://localhost:8765/index.html",
  "viewport": [1920, 1080],          # video size (1080x1920 for vertical-native scenes)
  "zoom": 1.5,                       # page zoom: 1.5 lays the app out like a 1280x720 window, drawn sharp at 1920x1080
  "routes": [                        # serve blocked CDN files from disk
    {"pattern": "**/jspdf.umd.min.js", "file": "node_modules/jspdf/dist/jspdf.umd.min.js"}
  ],
  "fake_camera": null,               # path to a .y4m/.mjpeg clip for camera apps
  "wait_until": "load",              # or "networkidle" / "domcontentloaded"
  "lead_in_ms": 600,                 # still frames before the first event
  "tail_ms": 800,                    # still frames after the last event
  "events": [
    {"type": "wait", "ms": 500},
    {"type": "upload", "selector": "input[type=file]", "file": "assets/cake.gif"},
    {"type": "click", "selector": "text=Picture left"},
    {"type": "type", "selector": "#title", "text": "Happy Birthday", "delay": 70},   # clears the field first; "clear": false to append
    {"type": "fill", "selector": "#start", "text": "1.5"},
    {"type": "select", "selector": "#slipSize", "value": "pocket"},
    {"type": "hover", "selector": "text=Download PDF"},
    {"type": "drag", "selector": "input[type=range]", "to_fraction": 0.8},
    {"type": "scroll", "selector": "text=Print sheets"},
    {"type": "press", "key": "Escape"},
    {"type": "mark", "name": "zoom-chips", "selector": ".chips", "kind": "zoom", "hold_ms": 1800},
    {"type": "label", "text": "TITLE COVER", "hold_ms": 1500},
    {"type": "eval", "js": "window.scrollTo(0,0)"}
  ]
}
Selectors are Playwright selectors (CSS, text=..., role=...). File paths are
relative to the cue file. "mark" and "label" events change nothing on the page;
they are written to marks.json for the editor (HyperFrames) to animate.
"""
import argparse
import asyncio
import json
import os
import shutil
import sys
import time
from pathlib import Path

from playwright.async_api import async_playwright

CURSOR_JS = r"""
(() => {
  if (window.__cueCursor) return;
  const make = () => {
    const c = document.createElement('div');
    c.id = '__cue_cursor';
    c.style.cssText = 'position:fixed;left:0;top:0;width:22px;height:22px;margin:-3px 0 0 -3px;' +
      'pointer-events:none;z-index:2147483647;transition:transform .08s ease-out;';
    c.innerHTML = '<svg width="22" height="22" viewBox="0 0 22 22"><path d="M3 2 L3 18 L7.5 13.8 L10.6 20.5 L13.4 19.2 L10.4 12.7 L16.5 12.4 Z" ' +
      'fill="#1f1d1a" stroke="#fff" stroke-width="1.6" stroke-linejoin="round"/></svg>';
    const ring = document.createElement('div');
    ring.style.cssText = 'position:fixed;width:34px;height:34px;margin:-17px 0 0 -17px;border-radius:50%;' +
      'border:3px solid rgba(184,69,42,.85);pointer-events:none;z-index:2147483646;opacity:0;transform:scale(.4);' +
      'transition:opacity .25s, transform .25s;';
    document.documentElement.append(c, ring);
    window.__cueCursor = {
      move(x, y) { c.style.left = x + 'px'; c.style.top = y + 'px'; },
      click(x, y) {
        ring.style.left = x + 'px'; ring.style.top = y + 'px';
        ring.style.transition = 'none'; ring.style.opacity = '1'; ring.style.transform = 'scale(.4)';
        requestAnimationFrame(() => { ring.style.transition = 'opacity .35s, transform .35s';
          ring.style.opacity = '0'; ring.style.transform = 'scale(1.3)'; });
      }
    };
  };
  if (document.documentElement) make(); else document.addEventListener('DOMContentLoaded', make);
})();
"""


class Runner:
    def __init__(self, page, base: Path, show_cursor: bool, zoom: float = 1.0):
        self.page = page
        self.zoom = zoom
        self.base = base
        self.show_cursor = show_cursor
        self.t0 = time.monotonic()
        self.x, self.y = 200.0, 200.0
        self.marks = []

    def now(self):
        return round(time.monotonic() - self.t0, 3)

    async def cursor(self, method, x, y):
        if self.show_cursor:
            # The overlay lives inside the zoomed page, so convert video pixels to page pixels.
            await self.page.evaluate("([m,x,y]) => window.__cueCursor && window.__cueCursor[m](x,y)",
                                     [method, x / self.zoom, y / self.zoom])

    async def glide(self, x, y, ms=450):
        """Move the mouse (and the visible cursor) smoothly to x, y."""
        steps = max(8, int(ms / 16))
        x0, y0 = self.x, self.y
        for i in range(1, steps + 1):
            t = i / steps
            e = t * t * (3 - 2 * t)  # smoothstep
            cx, cy = x0 + (x - x0) * e, y0 + (y - y0) * e
            await self.page.mouse.move(cx, cy)
            await self.cursor('move', cx, cy)
            await self.page.wait_for_timeout(16)
        self.x, self.y = x, y

    async def box(self, selector):
        loc = self.page.locator(selector).first
        await loc.scroll_into_view_if_needed()
        await self.page.wait_for_timeout(120)
        b = await loc.bounding_box()
        if not b:
            raise RuntimeError(f'not visible: {selector}')
        return loc, b

    async def to_center(self, selector, ms=450):
        loc, b = await self.box(selector)
        await self.glide(b['x'] + b['width'] / 2, b['y'] + b['height'] / 2, ms)
        return loc, b

    async def run(self, events):
        for i, ev in enumerate(events):
            kind = ev['type']
            try:
                await getattr(self, 'ev_' + kind)(ev)
            except AttributeError:
                raise SystemExit(f'event {i}: unknown type "{kind}"')
            if 'after_ms' in ev:
                await self.page.wait_for_timeout(ev['after_ms'])

    # ---- events -------------------------------------------------------
    async def ev_wait(self, ev):
        await self.page.wait_for_timeout(ev.get('ms', 500))

    async def ev_click(self, ev):
        loc, b = await self.to_center(ev['selector'], ev.get('move_ms', 450))
        await self.page.wait_for_timeout(ev.get('pause_ms', 180))
        await self.cursor('click', self.x, self.y)
        await self.page.mouse.click(self.x, self.y)
        await self.page.wait_for_timeout(ev.get('settle_ms', 400))

    async def ev_hover(self, ev):
        await self.to_center(ev['selector'], ev.get('move_ms', 450))
        await self.page.wait_for_timeout(ev.get('ms', 600))

    async def ev_type(self, ev):
        await self.ev_click({'selector': ev['selector'], 'settle_ms': 150})
        if ev.get('clear', True):  # replace what's there, like a person selecting it first
            await self.page.locator(ev['selector']).first.select_text()
            await self.page.wait_for_timeout(250)
            await self.page.keyboard.press('Backspace')
            await self.page.wait_for_timeout(200)
        await self.page.keyboard.type(ev['text'], delay=ev.get('delay', 70))
        await self.page.wait_for_timeout(ev.get('settle_ms', 400))

    async def ev_fill(self, ev):
        await self.ev_click({'selector': ev['selector'], 'settle_ms': 100})
        await self.page.locator(ev['selector']).first.fill(str(ev['text']))
        await self.page.wait_for_timeout(ev.get('settle_ms', 400))

    async def ev_select(self, ev):
        await self.to_center(ev['selector'])
        await self.page.locator(ev['selector']).first.select_option(ev['value'])
        await self.page.wait_for_timeout(ev.get('settle_ms', 500))

    async def ev_press(self, ev):
        await self.page.keyboard.press(ev['key'])
        await self.page.wait_for_timeout(ev.get('settle_ms', 300))

    async def ev_upload(self, ev):
        # File pickers can't be filmed; glide to the drop zone, then load the file.
        target = ev.get('zone') or ev['selector']
        try:
            await self.to_center(target)
            await self.cursor('click', self.x, self.y)
        except Exception:
            pass
        files = ev['file'] if isinstance(ev['file'], list) else [ev['file']]
        await self.page.set_input_files(ev['selector'], [str((self.base / f).resolve()) for f in files])
        await self.page.wait_for_timeout(ev.get('settle_ms', 1500))

    async def ev_drag(self, ev):
        loc, b = await self.to_center(ev['selector'])
        await self.page.mouse.down()
        if 'to_fraction' in ev:  # sliders: fraction of the element's width
            tx = b['x'] + b['width'] * float(ev['to_fraction'])
            ty = b['y'] + b['height'] / 2
        elif 'to_selector' in ev:
            _, tb = await self.box(ev['to_selector'])
            tx, ty = tb['x'] + tb['width'] / 2, tb['y'] + tb['height'] / 2
        else:
            tx, ty = self.x + ev.get('dx', 0), self.y + ev.get('dy', 0)
        await self.glide(tx, ty, ev.get('ms', 700))
        await self.page.mouse.up()
        await self.page.wait_for_timeout(ev.get('settle_ms', 400))

    async def ev_scroll(self, ev):
        if 'selector' in ev:
            await self.page.locator(ev['selector']).first.evaluate(
                "(el) => el.scrollIntoView({behavior:'smooth', block:'%s'})" % ev.get('block', 'center'))
        else:
            await self.page.evaluate("(y) => window.scrollBy({top:y, behavior:'smooth'})", ev.get('dy', 400))
        await self.page.wait_for_timeout(ev.get('ms', 900))

    async def ev_eval(self, ev):
        await self.page.evaluate(ev['js'])
        await self.page.wait_for_timeout(ev.get('settle_ms', 200))

    async def ev_mark(self, ev):
        rect = None
        if 'selector' in ev:
            _, b = await self.box(ev['selector'])
            rect = [round(b['x'], 1), round(b['y'], 1), round(b['width'], 1), round(b['height'], 1)]
        elif 'box' in ev:
            rect = ev['box']
        start = self.now()
        await self.page.wait_for_timeout(ev.get('hold_ms', 1500))
        self.marks.append({'name': ev.get('name', f'mark{len(self.marks)+1}'), 'kind': ev.get('kind', 'zoom'),
                           'start': start, 'end': self.now(), 'box': rect, 'text': ev.get('text')})

    async def ev_label(self, ev):
        start = self.now()
        await self.page.wait_for_timeout(ev.get('hold_ms', 1500))
        self.marks.append({'name': ev.get('name', ev['text'].lower().replace(' ', '-')), 'kind': 'label',
                           'start': start, 'end': self.now(), 'box': None, 'text': ev['text']})


async def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('cue')
    ap.add_argument('--out', default='footage')
    ap.add_argument('--no-cursor', action='store_true')
    args = ap.parse_args()

    cue_path = Path(args.cue).resolve()
    cue = json.loads(cue_path.read_text())
    base = cue_path.parent
    name = cue.get('name') or cue_path.stem
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    w, h = cue.get('viewport', [1920, 1080])
    tmp = out / f'.rec-{name}'
    shutil.rmtree(tmp, ignore_errors=True)

    launch_args = []
    if cue.get('fake_camera'):
        launch_args += ['--use-fake-ui-for-media-stream', '--use-fake-device-for-media-stream',
                        f"--use-file-for-fake-video-capture={(base / cue['fake_camera']).resolve()}"]

    async with async_playwright() as p:
        browser = await p.chromium.launch(args=launch_args)
        zoom = float(cue.get('zoom', 1))
        ctx = await browser.new_context(viewport={'width': w, 'height': h},
                                        record_video_dir=str(tmp), record_video_size={'width': w, 'height': h})
        if zoom != 1:
            await ctx.add_init_script("document.addEventListener('DOMContentLoaded', () => "
                                      "{ document.documentElement.style.zoom = '%s'; });" % zoom)
        if not args.no_cursor:
            await ctx.add_init_script(CURSOR_JS)
        def file_handler(path, ctype):
            # Playwright passes (route, request) to handlers with two parameters,
            # so the handler must take exactly one.
            async def handler(route):
                await route.fulfill(path=path, content_type=ctype)
            return handler

        for r in cue.get('routes', []):
            f = (base / r['file']).resolve()
            if not f.exists():
                raise SystemExit(f"route file not found: {f}")
            await ctx.route(r['pattern'], file_handler(str(f), r.get('content_type', 'application/javascript')))
        errors = []
        page = await ctx.new_page()
        rec_t0 = time.monotonic()  # recording starts when the page is created
        page.on('pageerror', lambda e: errors.append(str(e)))
        page.on('console', lambda m: errors.append(m.text) if m.type == 'error' else None)

        runner = Runner(page, base, not args.no_cursor, zoom)
        await page.goto(cue['url'], wait_until=cue.get('wait_until', 'load'))
        runner.t0 = time.monotonic()  # marks are measured from here
        lead_s = runner.t0 - rec_t0
        await runner.cursor('move', runner.x, runner.y)
        await page.wait_for_timeout(cue.get('lead_in_ms', 600))
        await runner.run(cue.get('events', []))
        await page.wait_for_timeout(cue.get('tail_ms', 800))
        active_s = runner.now()
        video = page.video
        await ctx.close()
        await browser.close()
        src = await video.path()

    dest = out / f'{name}.webm'
    shutil.move(src, dest)
    shutil.rmtree(tmp, ignore_errors=True)
    # Playwright starts recording at page creation, before navigation finished.
    # Record how much of the clip comes before t0 so marks can be shifted.
    marks = {'video': dest.name, 'video_size': [w, h], 'zoom': zoom,
             'note': 'times in seconds from the moment the page finished loading (trim the clip start by lead_trim_s '
                     'to line them up); boxes are [x, y, width, height] in video pixels',
             'lead_trim_s': None, 'marks': runner.marks}
    try:
        import subprocess
        dur = float(subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', str(dest)],
                                   capture_output=True, text=True).stdout.strip() or 0)
        marks['duration_s'] = round(dur, 3)
        marks['lead_trim_s'] = round(lead_s, 3)
    except Exception:
        marks['lead_trim_s'] = round(lead_s, 3)
    (out / f'{name}.marks.json').write_text(json.dumps(marks, indent=1))
    print(f'wrote {dest} and {name}.marks.json ({len(runner.marks)} marks)')
    if errors:
        print('page errors:', *errors[:10], sep='\n  ', file=sys.stderr)


if __name__ == '__main__':
    asyncio.run(main())
