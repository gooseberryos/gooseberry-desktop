#!/usr/bin/env python3
"""Build the Gooseberry icon theme from Cocon's application icons.

  theme-src/make-icons.py COCON_HICOLOR_DIR

COCON_HICOLOR_DIR is usr/share/icons/hicolor of the cocon package,
installed (/usr/share/icons/hicolor) or unpacked from the .deb
(`dpkg-deb -x cocon_*.deb x`, then x/usr/share/icons/hicolor).

Cocon draws its icons in the SliTaz orange. The result,
theme/usr/share/icons/Gooseberry, holds a copy of every cocon-* icon
that uses it, with the orange turned into the Gooseberry greens of
BRAND.md (berry-500 for the main colour, berry-700 for its shade).
The theme inherits Adwaita and hicolor for everything else, so only the
Cocon icons change. Needs python3-pil.
"""
import colorsys
import os
import re
import shutil
import sys

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(os.path.dirname(HERE), 'theme', 'usr', 'share', 'icons', 'Gooseberry')

# Cocon orange -> Gooseberry green (exact, for SVG)
EXACT = {
    '#f09609': '#55a845',   # main orange -> berry-500
    '#b86d04': '#2f7432',   # dark orange -> berry-700
    '#f3d3a0': '#c4e6ad',   # light orange -> light berry
}
MAIN_FROM, MAIN_TO = '#f09609', '#55a845'


def hx(c):
    c = c.lstrip('#')
    return tuple(int(c[i:i + 2], 16) / 255 for i in (0, 2, 4))


FH, FL, FS = colorsys.rgb_to_hls(*hx(MAIN_FROM))
TH, TL, TS = colorsys.rgb_to_hls(*hx(MAIN_TO))


def green(r, g, b):
    """0..1 floats; orange and its shades get the green hue"""
    h, l, s = colorsys.rgb_to_hls(r, g, b)
    if s < 0.35 or not (20 / 360 <= h <= 50 / 360) or l < 0.08 or l > 0.95:
        return r, g, b
    nl = l * TL / FL if l <= FL else TL + (l - FL) * (1 - TL) / (1 - FL)
    return colorsys.hls_to_rgb(TH, nl, min(1.0, s * TS / FS))


def svg(src, dst):
    with open(src, encoding='utf-8') as fh:
        s = fh.read()
    t = re.sub(r'#[0-9a-fA-F]{6}\b', lambda m: EXACT.get(m.group(0).lower(), m.group(0)), s)
    if t == s:
        return False
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    with open(dst, 'w', encoding='utf-8') as fh:
        fh.write(t)
    return True


def png(src, dst):
    im = Image.open(src).convert('RGBA')
    px = im.load()
    changed = False
    done = {}
    for y in range(im.height):
        for x in range(im.width):
            r, g, b, a = px[x, y]
            if a == 0:
                continue
            k = (r, g, b)
            if k not in done:
                nr, ng, nb = green(r / 255, g / 255, b / 255)
                done[k] = tuple(max(0, min(255, round(v * 255))) for v in (nr, ng, nb))
            if done[k] != k:
                px[x, y] = done[k] + (a,)
                changed = True
    if not changed:
        return False
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    im.save(dst)
    return True


def main():
    src = sys.argv[1] if len(sys.argv) > 1 else '/usr/share/icons/hicolor'
    shutil.rmtree(OUT, ignore_errors=True)
    dirs = set()
    n = 0
    for d, _, files in os.walk(src):
        for f in sorted(files):
            # symbolic icons are recoloured by GTK, hicolor's serve
            if not f.startswith('cocon-') or '-symbolic' in f or 'symbolic' in d.split(os.sep):
                continue
            rel = os.path.relpath(os.path.join(d, f), src)
            dst = os.path.join(OUT, rel)
            ok = svg(os.path.join(d, f), dst) if f.endswith('.svg') else \
                png(os.path.join(d, f), dst) if f.endswith('.png') else False
            if ok:
                dirs.add(os.path.dirname(rel))
                n += 1
    sections = []
    for d in sorted(dirs):
        size = d.split('/')[0]
        if size == 'scalable':
            sections.append('[%s]\nSize=48\nMinSize=16\nMaxSize=512\nContext=Applications\nType=Scalable\n' % d)
        else:
            sections.append('[%s]\nSize=%s\nContext=Applications\nType=Fixed\n' % (d, size.split('x')[0]))
    with open(os.path.join(OUT, 'index.theme'), 'w') as fh:
        fh.write('[Icon Theme]\nName=Gooseberry\n'
                 'Comment=Adwaita with the Cocon application icons in the Gooseberry green\n'
                 'Inherits=Adwaita,hicolor\nDirectories=%s\n\n%s'
                 % (','.join(sorted(dirs)), '\n'.join(sections)))
    print('Gooseberry icons: %d files in %s' % (n, ', '.join(sorted(dirs))))


if __name__ == '__main__':
    main()
