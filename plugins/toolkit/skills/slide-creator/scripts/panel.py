#!/usr/bin/env python3
"""Compose a portrait image for a media panel (cover__media, slide__media): a background with
screenshots or an illustration placed on it.

usage:
  python3 panel.py OUT.jpg [--bg BACKGROUND] IMAGE[:x0,y0,x1,y1] [IMAGE ...]
  python3 panel.py --selftest

The panel is 832x1080 on the slide, so OUT is 1664x2160 (2x). BACKGROUND (a site's hero or section
background) is scaled to cover it; without --bg the panel is the --ink token colour. Each IMAGE is
cropped to the box in its own pixels when given, then the images are stacked top to bottom, centred,
at one shared width that fits the panel. An opaque image (a screenshot) becomes a rounded card with a
shadow; an image with transparent pixels (an illustration, a logo) is placed as is.
Needs Pillow (pip install pillow).
"""
import sys

try:
    from PIL import Image, ImageDraw, ImageFilter
except ImportError:
    sys.exit('panel.py needs Pillow: pip install pillow')

W, H = 1664, 2160
MAX_W, PAD, GAP, RADIUS = 1340, 120, 80, 28
INK = (26, 33, 48)  # --ink in deck.css


def background(path):
    if not path:
        return Image.new('RGBA', (W, H), INK + (255,))
    b = Image.open(path).convert('RGB')
    k = max(W / b.width, H / b.height)
    b = b.resize((round(b.width * k), round(b.height * k)), Image.LANCZOS)
    x, y = (b.width - W) // 2, (b.height - H) // 2
    return b.crop((x, y, x + W, y + H)).convert('RGBA')


def load(arg):
    path, _, box = arg.partition(':')
    img = Image.open(path).convert('RGBA')
    if box:
        img = img.crop(tuple(int(v) for v in box.split(',')))
    return img


def is_cutout(img):
    return img.getchannel('A').getextrema()[0] < 255


def compose(out, bg, args):
    canvas = background(bg)
    imgs = [load(a) for a in args]
    # one width for every item, as wide as fits: MAX_W, or less when the stack would be too tall
    ratio = sum(i.height / i.width for i in imgs)
    w = int(min(MAX_W, (H - 2 * PAD - GAP * (len(imgs) - 1)) / ratio))
    imgs = [i.resize((w, round(i.height * w / i.width)), Image.LANCZOS) for i in imgs]
    y = (H - sum(i.height for i in imgs) - GAP * (len(imgs) - 1)) // 2
    x = (W - w) // 2
    for img in imgs:
        if not is_cutout(img):
            mask = Image.new('L', img.size, 0)
            ImageDraw.Draw(mask).rounded_rectangle((0, 0, *img.size), RADIUS, fill=255)
            img.putalpha(mask)
            shadow = Image.new('RGBA', canvas.size, (0, 0, 0, 0))
            ImageDraw.Draw(shadow).rounded_rectangle((x, y + 24, x + w, y + 24 + img.height), RADIUS,
                                                     fill=(0, 0, 0, 140))
            canvas.alpha_composite(shadow.filter(ImageFilter.GaussianBlur(36)))
        canvas.alpha_composite(img, (x, y))
        y += img.height + GAP
    canvas.convert('RGB').save(out, quality=86)
    return out


def selftest():
    import os
    import tempfile
    d = tempfile.mkdtemp()
    shot, art, out = (os.path.join(d, n) for n in ('shot.png', 'art.png', 'out.jpg'))
    Image.new('RGB', (1920, 1080), 'white').save(shot)
    Image.new('RGBA', (600, 400), (0, 0, 0, 0)).save(art)
    assert is_cutout(load(art)) and not is_cutout(load(shot))
    assert load(shot + ':100,200,500,400').size == (400, 200)
    compose(out, None, [shot + ':0,0,400,900', shot + ':0,0,400,900'])  # tall stack must shrink to fit
    assert Image.open(out).size == (W, H)
    # the stack is centred, so its top edge sits at y >= PAD: the pixel above it stays background
    px = Image.open(out).convert('RGB').getpixel((W // 2, PAD // 2))
    assert all(abs(a - b) <= 8 for a, b in zip(px, INK)), px  # JPEG rounding
    print('panel selftest ok')


if __name__ == '__main__':
    argv = sys.argv[1:]
    if argv == ['--selftest']:
        selftest()
        sys.exit()
    bg = None
    if '--bg' in argv:
        i = argv.index('--bg')
        bg = argv[i + 1]
        del argv[i:i + 2]
    if len(argv) < 2:
        sys.exit(__doc__)
    print('panel ->', compose(argv[0], bg, argv[1:]))
