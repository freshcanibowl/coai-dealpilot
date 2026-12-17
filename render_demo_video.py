"""Render the demo transcript as a terminal-style video using ffmpeg drawtext.
Creates a dark terminal background with green monospace text, revealing lines
progressively, then concat into an mp4. Output: demo_video/dealpilot_demo.mp4
"""
import subprocess, os, sys

ROOT = os.path.dirname(os.path.abspath(__file__))
FF = r'C:\Users\Asus\AppData\Local\Microsoft\WinGet\Packages\Gyan.FFmpeg_Microsoft.Winget.Source_8wekyb3d8bbwe\ffmpeg-9.0.2-full_build\bin\ffmpeg.exe'
TRANSCRIPT = os.path.join(ROOT, 'demo_video', 'demo_transcript.txt')
OUT = os.path.join(ROOT, 'demo_video', 'dealpilot_demo.mp4')
FRAMES = os.path.join(ROOT, 'demo_video', 'frames')

os.makedirs(FRAMES, exist_ok=True)
lines = [l.rstrip() for l in open(TRANSCRIPT, encoding='utf-8').read().splitlines()]
lines = [l[:95] for l in lines]
print('lines:', len(lines))

# Group lines into "screens" of 26 lines; each screen shows cumulative text.
SCREEN = 26
screens = []
start = 0
while start < len(lines):
    end = min(start + SCREEN, len(lines))
    screens.append(lines[max(0, end - SCREEN):end])
    start = end
if len(screens) < 2:
    screens.append(lines[-SCREEN:])
print('screens:', len(screens))

import pathlib
font = r'C\:/Windows/Fonts/consola.ttf'
durations = []
for idx, screen in enumerate(screens):
    img = os.path.join(FRAMES, f's{idx:03d}.png')
    # build drawtext filters: base prompt line + text lines
    parts = []
    y = 40
    for li, txt in enumerate(screen):
        color = '0x33ff66' if txt.startswith(('====', '  Stage', '  CoAi', '  Demo')) else ('0xffffff' if txt.strip().startswith(('gate:', 'real_model', 'tool_calls', '{', '"')) else '0xd0d0d0')
        safe = (txt.replace('\\', '\\\\').replace(':', '\\:').replace("'", "\\'").replace('%', '\\%'))
        fs = 16 if len(safe) < 80 else 14
        parts.append(
            f"drawtext=fontfile='{font}':text='{safe}':fontsize={fs}:fontcolor={color}:x=60:y={y}"
        )
        y += 22
    filt = ','.join(parts) + f",drawtext=fontfile='{font}':text='CoAi DealPilot \\- Cortensor Hackathon \\#5':fontsize=13:fontcolor=0x888888:x=60:y=8"
    dur = 14 if idx < len(screens) - 1 else 10
    subprocess.run([FF, '-f', 'lavfi', '-i', f'color=c=0x1e1e2e:s=1200x640:d={dur}:r=15',
                    '-vf', filt, '-frames:v', str(dur*15), '-y', img],
                   capture_output=True)
    if not os.path.exists(img):
        print('FAILED frame', idx); sys.exit(1)
    durations.append(dur)
    print('rendered screen', idx, '/', len(screens)-1)

# concat frames into video
concat = os.path.join(FRAMES, 'list.txt')
with open(concat, 'w') as f:
    for idx, d in enumerate(durations):
        f.write(f"file 's{idx:03d}.png'\nduration {d}\n")
    f.write(f"file 's{len(screens)-1:03d}.png'\n")
subprocess.run([FF, '-f', 'concat', '-safe', '0', '-i', concat, '-vf',
                'fps=15,format=yuv420p', '-c:v', 'libx264', '-preset', 'medium',
                '-y', OUT], capture_output=True)
print('OUT size:', os.path.getsize(OUT))
