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

from PIL import Image, ImageDraw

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


# ---------- title bars: warm dark grey with round buttons ----------
# The classic GNOME 2 era look (dark gradient title bars over light
# windows, round buttons), drawn here from scratch: Openbox frames and
# GTK headerbars (client-side decorations) look the same in every mode.
TB = {
    'top': '#5b5a54', 'bottom': '#3c3b37',          # active gradient
    'itop': '#4a4945', 'ibottom': '#3c3b37',        # inactive gradient
    'border': '#2b2a27', 'text': '#dfdbd2', 'itext': '#8f8b82',
    'btn': '#c9c5bc', 'btn_hover': '#ffffff', 'btn_pressed': '#9e9a91',
    'ibtn': '#7a7770',
    'close': '#c9c5bc', 'close_hover': '#6cbf5a', 'close_pressed': '#3d8b3a',
}
# GTK's own title buttons (CSD) stay discs with the symbol cut out:
# GTK draws them smooth, in these colours
TB_GTK = dict(TB, btn='#8a877f', btn_hover='#b3b0a7', btn_pressed='#6e6c65',
              ibtn='#5e5d57', close='#55a845', close_hover='#6cbf5a',
              close_pressed='#3d8b3a')
BTN = 16          # button image size (px)


def button_mask(kind, toggled=False):
    """1-bit symbol drawn on the pixel grid (Openbox paints the set
    pixels): Debian's Openbox loads XBM buttons only, and a 1-bit disc
    has jagged edges, so the buttons are plain symbols like GNOME's."""
    im = Image.new('1', (BTN, BTN), 0)
    px = im.load()
    lo, hi = 4, BTN - 5                     # the symbol's box: 4..11

    def box(x0, y0, x1, y1, top=1):
        for x in range(x0, x1 + 1):
            for t in range(top):
                px[x, y0 + t] = 1
            px[x, y1] = 1
        for y in range(y0, y1 + 1):
            px[x0, y] = 1
            px[x1, y] = 1

    if kind == 'close':
        # two diagonals two pixels wide, crossing on a 2 x 2 centre
        for y in range(lo, hi + 1):
            for x in range(lo, hi + 1):
                if abs(x - y) <= 1 and abs(x + y - (lo + hi)) <= 1:
                    px[x, y] = 1            # the centre
                elif x - y in (0, 1) if y < (lo + hi) / 2 else x - y in (0, -1):
                    px[x, y] = 1
                elif x + y - (lo + hi) in (0, 1) if y < (lo + hi) / 2 else x + y - (lo + hi) in (0, -1):
                    px[x, y] = 1
    elif kind == 'iconify':
        for x in range(lo, hi + 1):
            px[x, hi - 1] = 1
            px[x, hi] = 1
    elif kind == 'max':
        if toggled:                         # restore: two windows
            box(lo + 2, lo, hi, hi - 2)
            for x in range(lo, hi - 1):
                for y in range(lo + 2, hi + 1):
                    px[x, y] = 0
            box(lo, lo + 2, hi - 2, hi, top=2)
        else:
            box(lo, lo, hi, hi, top=2)
    elif kind in ('desk', 'shade'):
        for x in range(6, 10):
            for y in range(6, 10):
                if (x, y) not in ((6, 6), (9, 6), (6, 9), (9, 9)):
                    px[x, y] = 1
    return im


def openbox_titlebar(dst):
    ob = os.path.join(dst, 'openbox-3')
    if not os.path.isdir(ob):
        return
    for kind in ('close', 'iconify', 'max', 'desk', 'shade'):
        button_mask(kind).save(os.path.join(ob, kind + '.xbm'))
        for v in ('hover', 'pressed', 'disabled'):
            p = os.path.join(ob, '%s_%s.xbm' % (kind, v))
            if os.path.exists(p):
                os.remove(p)
    button_mask('max', True).save(os.path.join(ob, 'max_toggled.xbm'))
    for kind in ('desk', 'shade'):
        button_mask(kind).save(os.path.join(ob, kind + '_toggled.xbm'))
    tr = os.path.join(ob, 'themerc')
    with open(tr) as fh:
        lines = [l for l in fh.read().splitlines()
                 if not re.match(r'\s*(window\.(active|inactive)\.(title|label|button|border)|'
                                 r'border\.width|padding\.(width|height)|window\.label\.text)', l)]
    t = TB
    new = f"""
# Title bars (theme-src/make-themes.py): warm dark grey, round buttons
border.width: 1
padding.width: 6
padding.height: 5
window.label.text.justify: center
window.active.border.color: {t['border']}
window.inactive.border.color: {t['border']}
window.active.title.separator.color: {t['border']}
window.inactive.title.separator.color: {t['border']}
window.active.title.bg: Raised Gradient Vertical
window.active.title.bg.color: {t['top']}
window.active.title.bg.colorTo: {t['bottom']}
window.inactive.title.bg: Flat Gradient Vertical
window.inactive.title.bg.color: {t['itop']}
window.inactive.title.bg.colorTo: {t['ibottom']}
window.active.label.bg: Parentrelative
window.inactive.label.bg: Parentrelative
window.active.label.text.color: {t['text']}
window.inactive.label.text.color: {t['itext']}
window.active.label.text.font: shadow=y:shadowtint=60:shadowoffset=1
window.inactive.label.text.font: shadow=n
window.active.button.unpressed.bg: Parentrelative
window.active.button.hover.bg: Parentrelative
window.active.button.pressed.bg: Parentrelative
window.active.button.disabled.bg: Parentrelative
window.active.button.toggled.bg: Parentrelative
window.active.button.toggled.hover.bg: Parentrelative
window.active.button.toggled.pressed.bg: Parentrelative
window.inactive.button.unpressed.bg: Parentrelative
window.inactive.button.hover.bg: Parentrelative
window.inactive.button.pressed.bg: Parentrelative
window.inactive.button.disabled.bg: Parentrelative
window.inactive.button.toggled.bg: Parentrelative
window.inactive.button.toggled.hover.bg: Parentrelative
window.active.button.unpressed.image.color: {t['btn']}
window.active.button.hover.image.color: {t['btn_hover']}
window.active.button.pressed.image.color: {t['btn_pressed']}
window.active.button.disabled.image.color: {t['ibtn']}
window.active.button.toggled.image.color: {t['btn']}
window.active.button.toggled.hover.image.color: {t['btn_hover']}
window.active.button.toggled.pressed.image.color: {t['btn_pressed']}
window.inactive.button.unpressed.image.color: {t['ibtn']}
window.inactive.button.hover.image.color: {t['btn_hover']}
window.inactive.button.pressed.image.color: {t['btn_pressed']}
window.inactive.button.disabled.image.color: {t['ibtn']}
window.inactive.button.toggled.image.color: {t['ibtn']}
window.inactive.button.toggled.hover.image.color: {t['btn_hover']}
window.active.button.close.unpressed.image.color: {t['close']}
window.active.button.close.hover.image.color: {t['close_hover']}
window.active.button.close.pressed.image.color: {t['close_pressed']}
window.inactive.button.close.hover.image.color: {t['close_hover']}
window.inactive.button.close.pressed.image.color: {t['close_pressed']}
"""
    with open(tr, 'w') as fh:
        fh.write('\n'.join(lines).rstrip() + '\n' + new)


def gtk_titlebar_css():
    t = TB_GTK
    return f"""
/* ---------- Title bars (theme-src/make-themes.py) ----------
 * Warm dark grey headerbars and window titles with round buttons, the
 * colours of the Openbox frames of the Gooseberry themes. */
.titlebar:not(.selection-mode), headerbar:not(.selection-mode) {{
  background-color: {t['bottom']};
  background-image: linear-gradient(to bottom, {t['top']}, {t['bottom']});
  border-color: {t['border']};
  box-shadow: inset 0 1px rgba(255, 255, 255, 0.08);
  color: {t['text']};
  text-shadow: 0 -1px rgba(0, 0, 0, 0.4);
  -gtk-icon-shadow: none;
}}
.titlebar:backdrop:not(.selection-mode), headerbar:backdrop:not(.selection-mode) {{
  background-image: linear-gradient(to bottom, {t['itop']}, {t['ibottom']});
  color: {t['itext']};
  text-shadow: none;
}}
headerbar .title, .titlebar .title {{ color: {t['text']}; font-weight: bold; }}
headerbar .subtitle, .titlebar .subtitle {{ color: #a8a49b; }}
headerbar:backdrop .title, .titlebar:backdrop .title,
headerbar:backdrop .subtitle, .titlebar:backdrop .subtitle {{ color: {t['itext']}; }}
headerbar label, .titlebar label {{ color: inherit; }}
headerbar button:not(.titlebutton), .titlebar button:not(.titlebutton) {{
  color: {t['text']};
  background-color: #4a4945;
  background-image: linear-gradient(to bottom, #625f59, #4a4945);
  border-color: {t['border']};
  box-shadow: inset 0 1px rgba(255, 255, 255, 0.08);
  text-shadow: none;
  -gtk-icon-shadow: none;
}}
headerbar button:not(.titlebutton):hover, .titlebar button:not(.titlebutton):hover {{
  background-image: linear-gradient(to bottom, #6e6b64, #55534e);
}}
headerbar button:not(.titlebutton):active, headerbar button:not(.titlebutton):checked,
.titlebar button:not(.titlebutton):active, .titlebar button:not(.titlebutton):checked {{
  background-image: none;
  background-color: #33322f;
  box-shadow: inset 0 1px 2px rgba(0, 0, 0, 0.4);
}}
headerbar button:not(.titlebutton):backdrop, .titlebar button:not(.titlebutton):backdrop {{
  background-image: none;
  background-color: transparent;
  border-color: transparent;
  box-shadow: none;
  color: {t['itext']};
}}
headerbar button:disabled, .titlebar button:disabled {{ color: #6e6c65; }}
headerbar entry, .titlebar entry {{
  background-color: #2f2e2b;
  background-image: none;
  color: #eeeeec;
  border-color: {t['border']};
  box-shadow: inset 0 1px rgba(0, 0, 0, 0.3);
}}
headerbar separator, .titlebar separator {{ background-color: transparent; }}
headerbar button.titlebutton, .titlebar button.titlebutton {{
  min-width: 18px;
  min-height: 18px;
  padding: 0;
  margin: 0 2px;
  border: none;
  border-radius: 50%;
  background-image: none;
  background-color: {t['btn']};
  color: {t['bottom']};
  box-shadow: none;
  text-shadow: none;
  -gtk-icon-shadow: none;
}}
headerbar button.titlebutton image, .titlebar button.titlebutton image {{
  min-width: 16px;
  min-height: 16px;
  color: {t['bottom']};
  opacity: 1;
}}
.titlebar button.titlebutton.close, .titlebar button.titlebutton.minimize, .titlebar button.titlebutton.maximize,
headerbar button.titlebutton.close, headerbar button.titlebutton.minimize, headerbar button.titlebutton.maximize,
.titlebar button.titlebutton:hover, .titlebar button.titlebutton:active, .titlebar button.titlebutton:backdrop,
headerbar button.titlebutton:hover, headerbar button.titlebutton:active, headerbar button.titlebutton:backdrop {{
  background-image: none;
  border: none;
  box-shadow: none;
}}
.titlebar button.titlebutton:hover, headerbar button.titlebutton:hover {{ background-color: {t['btn_hover']}; }}
.titlebar button.titlebutton:active, headerbar button.titlebutton:active {{ background-color: {t['btn_pressed']}; }}
.titlebar button.titlebutton.close, headerbar button.titlebutton.close {{ background-color: {t['close']}; }}
.titlebar button.titlebutton.close:hover, headerbar button.titlebutton.close:hover {{ background-color: {t['close_hover']}; background-image: none; }}
.titlebar button.titlebutton.close:active, headerbar button.titlebutton.close:active {{ background-color: {t['close_pressed']}; background-image: none; }}
.titlebar button.titlebutton.minimize:hover, headerbar button.titlebutton.minimize:hover,
.titlebar button.titlebutton.maximize:hover, headerbar button.titlebutton.maximize:hover {{ background-image: none; }}
.titlebar button.titlebutton:backdrop, headerbar button.titlebutton:backdrop,
.titlebar button.titlebutton.close:backdrop, headerbar button.titlebutton.close:backdrop,
.titlebar button.titlebutton.minimize:backdrop, headerbar button.titlebutton.minimize:backdrop,
.titlebar button.titlebutton.maximize:backdrop, headerbar button.titlebutton.maximize:backdrop {{
  background-color: {t['ibtn']};
  background-image: none;
  color: {t['bottom']};
}}
.titlebar button.titlebutton:backdrop:hover, headerbar button.titlebutton:backdrop:hover {{ background-color: {t['btn_hover']}; }}
.titlebar button.titlebutton.close:backdrop:hover, headerbar button.titlebutton.close:backdrop:hover {{ background-color: {t['close_hover']}; }}
headerbar button.titlebutton image {{ -gtk-icon-size: 12px; }}
"""


def gtk_titlebar(dst):
    css = gtk_titlebar_css()
    for part in ('gtk-3.0', 'gtk-4.0'):
        for f in ('gtk.css', 'gtk-dark.css'):
            p = os.path.join(dst, part, f)
            if os.path.isfile(p) and not os.path.islink(p):
                c = css
                if part == 'gtk-3.0':   # GTK 4 only
                    c = c.replace('headerbar button.titlebutton image { -gtk-icon-size: 12px; }\n', '')
                with open(p, 'a', encoding='utf-8') as fh:
                    fh.write(c)


# Menus with rounded corners, as GNOME's: the menu window is a GTK
# client-side popup (the session lists _GTK_FRAME_EXTENTS), so GTK draws
# the corners, the border and the shadow itself, picom leaves it alone.
MENU_CSS = """
/* Gooseberry: rounded menus */
.csd.popup decoration { border-radius: 8px; }
.csd menu, .csd .menu, .csd .context-menu { border-radius: 8px; padding: 4px 0; }
.csd menu menuitem, .csd .menu menuitem, .csd .context-menu menuitem { border-radius: 5px; margin: 0 4px; }
"""


def gtk_menu(dst):
    for f in ('gtk.css', 'gtk-dark.css'):
        p = os.path.join(dst, 'gtk-3.0', f)
        if os.path.isfile(p) and not os.path.islink(p):
            with open(p, 'a', encoding='utf-8') as fh:
                fh.write(MENU_CSS)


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
    openbox_titlebar(dst)
    gtk_titlebar(dst)
    gtk_menu(dst)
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
