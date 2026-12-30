"""Render ELEGANCE from an Android checkout with Pillow. Optional argument: 720p preview GIF."""
import io
import sys
from math import cos, sin, tau
from pathlib import Path
from zipfile import ZipFile, ZipInfo

from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

HERE = Path(__file__).resolve().parent
WIDTH, HEIGHT = 400, 416
# Only store the centered artwork. BootAnimation clears the surrounding area to black.
SCALES = {1280: 1, 1920: 1.5, 2560: 2}
FPS, INTRO, LOOP = 25, 50, 100
S = 4
FONT = HERE.parents[2] / 'external/google-fonts/lustria/Lustria-Regular.ttf'
GOLD = (244, 207, 153)


def smooth(x):
    x = max(0, min(1, x))
    return x*x*(3-2*x)


def subtitle(scale):
    mask = Image.new('L', (WIDTH*S, 40*S))
    draw = ImageDraw.Draw(mask)
    font = ImageFont.truetype(str(FONT), 24*S)
    for i, letter in enumerate('ELEGANCE'):
        draw.text(((WIDTH/2 + (i-3.5)*30)*S, 20*S), letter, font=font,
                  fill=255, anchor='mm')
    for side in (-1, 1):
        for x in range(139, 184):
            cx = (WIDTH//2 + side*x)*S
            draw.line((cx, 20*S, cx+S, 20*S), round(200*((184-x)/45)**.65), S)
    return mask.resize((int(WIDTH*scale), int(40*scale)), Image.LANCZOS)


def emblem(index, scale=1):
    # Two translucent bands echo the woven rosette in Settings. Their
    # undulations travel in opposite directions over one complete cycle.
    phase = tau*((index-INTRO) % LOOP)/LOOP
    rise = smooth(index/27)
    extent = smooth(index/24)
    size = 248
    result = Image.new('RGB', (int(size*scale), int(size*scale)))
    for band, color in enumerate(((100, 178, 255), (183, 118, 255))):
        ink = Image.new('L', (size*S, size*S))
        draw = ImageDraw.Draw(ink)
        travel = phase if band else -phase
        for j in range(15):
            offset = j/14 - .5
            points = []
            for k in range(round(480*extent)+1):
                a = tau*(k/480 - extent/2) + travel - tau/4
                r = 77 + 10*band + offset*17 + 10*sin(7*a + travel + 3*offset)
                r += 4*cos(4*a - travel + offset)
                r *= .46 + .54*rise
                points.append((round((size/2 + r*cos(a))*S),
                               round((size/2 + r*sin(a))*S)))
            draw.line(points, fill=round(140+110*(2*offset)**4), width=4 if j in (0,14) else 2)
        fine = ink.resize(result.size, Image.LANCZOS)
        light = ImageChops.add(fine, fine.filter(ImageFilter.GaussianBlur(3*scale)), scale=1.15)
        layer = Image.new('RGB', result.size)
        layer.paste(color, (0, 0), light)
        result = ImageChops.add(result, layer)
    return result


def render(index, logo, caption, scale):
    canvas = Image.new('RGB', (int(WIDTH*scale), int(HEIGHT*scale)))
    ring = emblem(index, scale)
    canvas.paste(ring, ((canvas.width-ring.width)//2, 0))
    # Reveal from the center without changing the original contours.
    mask = Image.new('L', (logo.width, 1))
    mask.putdata([round(255*smooth((index-11-abs(x-logo.width/2)/(13*scale))/13))
                  for x in range(logo.width)])
    revealed = ImageChops.multiply(logo, mask.resize(logo.size))
    canvas.paste(revealed, ((canvas.width-logo.width)//2, round(269*scale)))
    fade = smooth((index-27)/21)
    y = round((361 + 8*(1-fade))*scale)
    canvas.paste(tuple(round(v*fade) for v in GOLD), (0, y, canvas.width, y+caption.height), caption)
    return canvas


def palette(logo):
    # Share one palette across frames so the lettering stays stable during motion.
    shades = [v for _, v in logo.getcolors()]
    colors = [(v, v, v) for v in shades]
    colors.extend((v, v, v) for v in range(8, 255, 6)
                  if all(abs(v-shade) > 7 for shade in shades))
    colors.extend(tuple(round(c*i/47) for c in GOLD) for i in range(1, 48))
    sample = emblem(INTRO).quantize(128)
    table = Image.new('P', (1, 1))
    entries = [v for rgb in colors for v in rgb] + sample.getpalette()[:128*3]
    table.putpalette(entries + [0]*(768-len(entries)))
    return table


def generate(resolution, scale, logo, table, preview_path=None):
    width, height = int(WIDTH*scale), int(HEIGHT*scale)
    caption = subtitle(scale)
    logo = logo.resize((int(logo.width*scale), int(logo.height*scale)), Image.LANCZOS)
    preview = []
    # Finish the entire archive before replacing the build input.
    output = HERE / f'{resolution}.zip'
    temp = output.with_suffix('.zip.tmp')
    with ZipFile(temp, 'w') as archive:
        desc = f'{width} {height} {FPS}\np 1 0 part0\np 0 0 part1\n'
        archive.writestr(ZipInfo('desc.txt'), desc)
        for index in range(INTRO+LOOP):
            frame = render(index, logo, caption, scale)
            data = io.BytesIO()
            indexed = frame.quantize(palette=table, dither=Image.NONE)
            indexed.save(data, format='PNG')
            part, number = (0, index) if index < INTRO else (1, index-INTRO)
            archive.writestr(ZipInfo(f'part{part}/{number:04d}.png'), data.getvalue())
            if preview_path:
                screen = Image.new('RGB', (360, 760))
                screen.paste(indexed.convert('RGB').resize((width//2, height//2), Image.LANCZOS),
                             ((720-width)//4, (1520-height)//4))
                preview.append(screen)
    temp.replace(output)
    if preview:
        preview[0].save(preview_path, save_all=True, append_images=preview[1:]+preview[INTRO:],
                        duration=1000//FPS, loop=0)


if __name__ == '__main__':
    # Extracted from the previous 1920.zip, part0/00100.png, without the loading captions.
    with Image.open(HERE / 'wordmark.png') as logo:
        table = palette(logo)
        for resolution, scale in SCALES.items():
            preview = sys.argv[1] if scale == 1 and len(sys.argv) > 1 else None
            generate(resolution, scale, logo, table, preview)
