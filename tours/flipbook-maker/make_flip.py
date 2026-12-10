"""Flip the real printed slips: make_flip.py out.mp4 W H dur"""
import sys, subprocess
from PIL import Image, ImageDraw
out, W, H, dur = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), float(sys.argv[4])
FPS, RATE = 30, 12
slips = [Image.open(f'slips/front-{i:02d}.png').convert('RGB') for i in range(1, 28)]
sw = int(W * 0.8); sh = int(sw * slips[0].height / slips[0].width)
if sh > H * 0.8:
    sh = int(H * 0.8); sw = int(sh * slips[0].width / slips[0].height)
slips = [s.resize((sw, sh), Image.LANCZOS) for s in slips]
x0, y0 = (W - sw) // 2, (H - sh) // 2
base = Image.new('RGB', (W, H), (247, 244, 238)); d = ImageDraw.Draw(base)
for k in range(5, 0, -1):  # edges of the stack underneath
    d.rectangle((x0 + k * 3, y0 + k * 4, x0 + sw + k * 3, y0 + sh + k * 4), fill=(255, 255, 255), outline=(217, 211, 199), width=2)
# sequence: hold, flip, hold, flip again, hold
seq = []
def hold(i, s): seq.extend([i] * int(s * FPS))
def flip():
    for i in range(27):
        seq.extend([i] * int(round(FPS / RATE * (i + 1))) - 0 * 0) if False else None
    n = 27 * FPS / RATE
    seq.extend([min(26, int(k * RATE / FPS)) for k in range(int(n))])
hold(0, 0.6); flip(); hold(26, 0.6); hold(0, 0.25); flip()
hold(26, max(0, dur - len(seq) / FPS))
seq = seq[:int(dur * FPS)]
p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                      '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '18', '-pix_fmt', 'yuv420p', out], stdin=subprocess.PIPE)
cache = {}
for i in seq:
    if i not in cache:
        f = base.copy(); f.paste(slips[i], (x0, y0))
        ImageDraw.Draw(f).rectangle((x0, y0, x0 + sw - 1, y0 + sh - 1), outline=(217, 211, 199), width=2)
        cache[i] = f.tobytes()
    p.stdin.write(cache[i])
p.stdin.close(); p.wait()
print(out, len(seq) / FPS)
