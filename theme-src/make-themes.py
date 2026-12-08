#!/usr/bin/env python3
"""Build the Gooseberry GTK and Openbox themes from Greybird.

  theme-src/make-themes.py GREYBIRD_THEMES_DIR

GREYBIRD_THEMES_DIR holds Greybird and Greybird-dark, as installed by
Debian's greybird-gtk-theme package (/usr/share/themes) or unpacked from
it (`apt-get download greybird-gtk-theme; dpkg-deb -x ...`).

The result replaces theme/usr/share/themes/Gooseberry (from Greybird) and
Gooseberry-Dark (from Greybird-dark): the same title bars, headerbars and
widgets as Greybird, the look openSUSE uses for Xfce (Greybird-Geeko),
with Greybird's blue turned into the Gooseberry green. Every blue colour
(in CSS, gtkrc, the Openbox themerc, SVG and PNG assets) keeps its
lightness steps around the main accent but gets the green hue. The main
accent and its shade map to exact values, which cocon-ctrl replaces when
the user picks another accent (theme.conf: accent-light, accent-shade-light,
accent-dark, accent-shade-dark).

Greybird: Copyright 2009-2019 Simon Steinbeiss, Satyajit Sahoo, Pasi
Lallinaho, Carson Black, Maurizio Galli; GPL-2+ or CC-BY-SA-3.0+.
Needs python3-pil.
"""
import colorsys
import os
import re
import shutil
import sys

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(os.path.dirname(HERE), 'theme', 'usr', 'share', 'themes')

ACCENT = '#2f7432'        # theme.conf accent-light / accent-dark
SHADE = '#25602a'         # theme.conf accent-shade-light / accent-shade-dark

# source theme -> (our name, Greybird's main blue, Greybird's darker shade)
THEMES = {
    'Greybird': ('Gooseberry', '#398ee7', '#1a74d3'),
    'Greybird-dark': ('Gooseberry-Dark', '#145ba6', '#0f4278'),
}
PARTS = ('gtk-2.0', 'gtk-3.0', 'gtk-4.0', 'openbox-3')
TEXT = ('.css', '.rc', 'gtkrc', 'themerc', '.svg')


def hx(c):
    c = c.lstrip('#')
    return tuple(int(c[i:i + 2], 16) / 255 for i in (0, 2, 4))


def to_hex(rgb):
    return '#%02x%02x%02x' % tuple(max(0, min(255, round(v * 255))) for v in rgb)


class Recolor:
    def __init__(self, main, shade):
        self.exact = {main: ACCENT, shade: SHADE}
        self.mh, self.ml, self.ms = colorsys.rgb_to_hls(*hx(main))
        self.ah, self.al, self.as_ = colorsys.rgb_to_hls(*hx(ACCENT))
        self.cache = {}

    def rgb(self, r, g, b):
        """0..1 floats in, 0..1 floats out"""
        h, l, s = colorsys.rgb_to_hls(r, g, b)
        # blues only: hue 185..235 degrees, clearly coloured
        if s < 0.18 or not (185 / 360 <= h <= 235 / 360) or l < 0.04 or l > 0.97:
            return r, g, b
        # lightness: the main blue lands on the accent, darker and lighter
        # shades keep their place between it and black or white
        if l <= self.ml:
            nl = l * self.al / self.ml
        else:
            nl = self.al + (l - self.ml) * (1 - self.al) / (1 - self.ml)
        ns = min(1.0, s * self.as_ / self.ms)
        return colorsys.hls_to_rgb(self.ah, nl, ns)

    def hexcolor(self, c):
        c = c.lower()
        if c in self.exact:
            return self.exact[c]
        if c not in self.cache:
            self.cache[c] = to_hex(self.rgb(*hx(c)))
        return self.cache[c]

    def text(self, s):
        def h6(m):
            return self.hexcolor(m.group(0))

        def h3(m):
            c = m.group(1)
            return self.hexcolor('#' + ''.join(ch * 2 for ch in c))

        def rgba(m):
            fn, args = m.group(1), [a.strip() for a in m.group(2).split(',')]
            try:
                r, g, b = (float(a) / 255 for a in args[:3])
            except ValueError:
                return m.group(0)
            nr, ng, nb = self.rgb(r, g, b)
            vals = [str(round(v * 255)) for v in (nr, ng, nb)] + args[3:]
            return '%s(%s)' % (fn, ', '.join(vals))

        s = re.sub(r'#[0-9a-fA-F]{6}\b', h6, s)
        s = re.sub(r'#([0-9a-fA-F]{3})\b(?![0-9a-fA-F])', h3, s)
        s = re.sub(r'\b(rgba?)\(([^()]*)\)', rgba, s)
        return s

    def png(self, path):
        im = Image.open(path)
        mode = im.mode
        im = im.convert('RGBA')
        px = im.load()
        done = {}
        for y in range(im.height):
            for x in range(im.width):
                r, g, b, a = px[x, y]
                if a == 0:
                    continue
                k = (r, g, b)
                if k not in done:
                    nr, ng, nb = self.rgb(r / 255, g / 255, b / 255)
                    done[k] = tuple(max(0, min(255, round(v * 255))) for v in (nr, ng, nb))
                px[x, y] = done[k] + (a,)
        if mode == 'P':
            im = im.convert('RGBA')
        im.save(path)


def build(src_root, src, name, main, shade):
    rc = Recolor(main, shade)
    dst = os.path.join(OUT, name)
    shutil.rmtree(dst, ignore_errors=True)
    os.makedirs(dst)
    for part in PARTS:
        p = os.path.join(src_root, src, part)
        if os.path.isdir(p):
            shutil.copytree(p, os.path.join(dst, part), symlinks=True)
    for d, _, files in os.walk(dst):
        for f in files:
            path = os.path.join(d, f)
            if os.path.islink(path):
                continue
            if f.endswith(TEXT):
                with open(path, encoding='utf-8') as fh:
                    s = fh.read()
                with open(path, 'w', encoding='utf-8') as fh:
                    fh.write(rc.text(s))
            elif f.endswith('.png'):
                rc.png(path)
    # Openbox menus: the selected item in the plain accent (Greybird has a
    # gradient of two blues), so cocon-ctrl recolours it with the accent
    tr = os.path.join(dst, 'openbox-3', 'themerc')
    if os.path.exists(tr):
        with open(tr) as fh:
            t = fh.read()
        t = re.sub(r'(?m)^menu\.items\.active\.bg:.*$', 'menu.items.active.bg: Flat Solid', t)
        t = re.sub(r'(?m)^menu\.items\.active\.bg\.color:.*$', 'menu.items.active.bg.color: ' + ACCENT, t)
        t = re.sub(r'(?m)^menu\.items\.active\.bg\.colorTo:.*\n', '', t)
        t = re.sub(r'(?m)^menu\.items\.active\.bg\.border\.color:.*$',
                   'menu.items.active.bg.border.color: ' + SHADE, t)
        with open(tr, 'w') as fh:
            fh.write(t)
    with open(os.path.join(dst, 'index.theme'), 'w') as fh:
        fh.write('[Desktop Entry]\nType=X-GNOME-Metatheme\nName=%s\n'
                 'Comment=Gooseberry OS theme: Greybird with the Gooseberry green\n'
                 'Encoding=UTF-8\n\n[X-GNOME-Metatheme]\nGtkTheme=%s\n'
                 'IconTheme=Adwaita\nCursorTheme=Adwaita\n'
                 'ButtonLayout=:minimize,maximize,close\n' % (name, name))
    print(name, 'from', src, '(%d blues recoloured)' % len(rc.cache))


def main():
    root = sys.argv[1] if len(sys.argv) > 1 else '/usr/share/themes'
    for src, (name, main_c, shade) in THEMES.items():
        build(root, src, name, main_c, shade)


if __name__ == '__main__':
    main()
