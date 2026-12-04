#!/bin/sh
# Rebuilds the eval 5 fixtures (two short demo videos and a made-up company logo). Needs ffmpeg and Pillow.
set -e
cd "$(dirname "$0")"
ffmpeg -v error -y -f lavfi -i "testsrc2=size=640x360:rate=12:duration=6" -c:v libx264 -pix_fmt yuv420p -crf 38 demo-routine.mp4
ffmpeg -v error -y -f lavfi -i "testsrc=size=640x360:rate=12:duration=5" -c:v libx264 -pix_fmt yuv420p -crf 38 demo-approval.mp4
python3 - <<'PY'
from PIL import Image, ImageDraw, ImageFont
im = Image.new('RGBA', (720, 160), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
d.rounded_rectangle((8, 20, 128, 140), 24, fill=(42, 92, 170, 255))
d.ellipse((40, 52, 96, 108), fill=(252, 252, 251, 255))
try:
    font = ImageFont.truetype('/System/Library/Fonts/Supplemental/Arial Bold.ttf', 84)
except Exception:
    font = ImageFont.load_default()
d.text((156, 30), 'OrumPay', font=font, fill=(26, 33, 48, 255))
im.save('company-logo.png', optimize=True)
PY
