#!/usr/bin/env python3
"""Build the Gooseberry GTK and Openbox themes.

  theme-src/make-themes.py GREYBIRD_THEMES_DIR ADW_GTK3_DIR

GREYBIRD_THEMES_DIR holds Greybird and Greybird-dark, as installed by
Debian's greybird-gtk-theme package (/usr/share/themes) or unpacked from
it (`apt-get download greybird-gtk-theme; dpkg-deb -x ...`).
ADW_GTK3_DIR holds adw-gtk3 and adw-gtk3-dark, unpacked from a release of
https://github.com/lassekongo83/adw-gtk3 (adw-gtk3vX.Y.tar.xz).

The result replaces theme/usr/share/themes/Gooseberry and Gooseberry-Dark:
- GTK 3 and GTK 4 (gtk-3.0, gtk-4.0) from adw-gtk3: the widgets and the
  greys of GNOME's libadwaita (window #fafafb, views #ffffff, headerbars
  and sidebars #ebebed; dark: #222226, #1d1d20, #2e2e32), so GTK 3 apps
  look like the GTK 4 / libadwaita ones next to them. The accent
  (accent_bg_color, --accent-bg-color) is the Gooseberry green. The
  GTK 3 rules nothing here uses are left out (trim_gtk3): less memory in
  every GTK 3 process.
- GTK 2 and Openbox (gtk-2.0, openbox-3) from Greybird, with Greybird's
  blue turned into the Gooseberry green (every blue keeps its lightness
  steps around the main accent) and its window greys turned into GNOME's.
- Title bars (Openbox frames and GTK headerbars alike) in GNOME's headerbar
  colours, with round title buttons.
The main accent and its shade map to exact values, which cocon-ctrl
replaces when the user picks another accent (theme.conf: accent-light,
accent-shade-light, accent-dark, accent-shade-dark).

Greybird: Copyright 2009-2019 Simon Steinbeiss, Satyajit Sahoo, Pasi
Lallinaho, Carson Black, Maurizio Galli; GPL-2+ or CC-BY-SA-3.0+.
adw-gtk3: Copyright 2021-2026 Lasse Kongo and contributors; LGPL-2.1.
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

# our name -> (Greybird theme, its main blue, its darker shade, adw-gtk3 theme)
THEMES = {
    'Gooseberry': ('Greybird', '#398ee7', '#1a74d3', 'adw-gtk3'),
    'Gooseberry-Dark': ('Greybird-dark', '#145ba6', '#0f4278', 'adw-gtk3-dark'),
}
GREYBIRD_PARTS = ('gtk-2.0', 'openbox-3')
ADW_PARTS = ('gtk-3.0', 'gtk-4.0')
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


# ---------- title bars: GNOME's (Adwaita) ----------
# Flat title bars in the colours of GNOME's headerbars: light grey with
# dark text in the light theme (also mixed mode: light windows, dark top
# bar), dark grey with white text in the dark theme. Openbox frames and
# GTK headerbars (client-side decorations) look the same.
# Greybird's window greys (GTK 2, Openbox menus) -> GNOME's: the window
# background and the sidebars of libadwaita
GREYS = {
    'Gooseberry': {'#cecece': '#fafafb', '#c9d4ca': '#ebebed'},
    'Gooseberry-Dark': {'#3b3e3f': '#222226'},
}
# GNOME's headerbars (libadwaita, adw-gtk3): #ebebed with #2f2f30 text,
# the window colour when the window is not focused
TB_LIGHT = {
    'top': '#ebebed', 'bottom': '#ebebed',          # active
    'itop': '#fafafb', 'ibottom': '#fafafb',        # inactive
    'sep': '#ebebed',
    'border': '#cfcfd2', 'text': '#2f2f30', 'itext': '#949496',
    'sub': '#5e5e62',
    'btn': '#2f2f30', 'btn_hover': '#000000', 'btn_pressed': '#555557',
    'ibtn': '#a8a8ab',
    'close': '#2f2f30', 'close_hover': '#000000', 'close_pressed': '#555557',
    # Mint-Y style hover: the symbol cut out of a filled circle
    'circle': '#8e8e92', 'circle_pressed': '#6e6e72',
    'close_circle': '#e01b24', 'close_circle_pressed': '#a51d2d',
    'hover_bg': 'rgba(0, 0, 0, 0.08)', 'active_bg': 'rgba(0, 0, 0, 0.16)',
    'entry_bg': 'rgba(0, 0, 0, 0.06)', 'entry_fg': '#2e3436',
    'sb': 'rgba(0, 0, 0, 0.30)', 'sb_hover': 'rgba(0, 0, 0, 0.50)',
    'disabled': '#a6a8a8',
}
TB_DARK = {                                          # GNOME's dark headerbar
    'top': '#2e2e32', 'bottom': '#2e2e32',
    'itop': '#222226', 'ibottom': '#222226',
    'sep': '#2e2e32',
    'border': '#0e0e10', 'text': '#ffffff', 'itext': '#909093',
    'sub': '#c0c0c4',
    'btn': '#ffffff', 'btn_hover': '#ffffff', 'btn_pressed': '#c0c0c4',
    'ibtn': '#7a7a7e',
    'close': '#ffffff', 'close_hover': '#ffffff', 'close_pressed': '#c0c0c4',
    'circle': '#a0a0a4', 'circle_pressed': '#c0c0c4',
    'close_circle': '#e01b24', 'close_circle_pressed': '#a51d2d',
    'hover_bg': 'rgba(255, 255, 255, 0.10)', 'active_bg': 'rgba(255, 255, 255, 0.18)',
    'entry_bg': 'rgba(255, 255, 255, 0.08)', 'entry_fg': '#ffffff',
    'sb': 'rgba(255, 255, 255, 0.30)', 'sb_hover': 'rgba(255, 255, 255, 0.50)',
    'disabled': '#7a7a7a',
}
TB_BY_THEME = {'Gooseberry': TB_LIGHT, 'Gooseberry-Dark': TB_DARK}
BTN = 14          # button image size (px): Openbox's button with the title font;
                  # a larger circle lost its right and bottom edge


def button_mask(kind, toggled=False, circle=False):
    """1-bit symbol drawn on the pixel grid (Openbox paints the set
    pixels): Debian's Openbox loads XBM buttons only. The buttons are
    plain symbols like GNOME's; with circle=True (hover and pressed, as
    Linux Mint's Mint-Y) the symbol is cut out of a filled circle, so it
    shows in the title bar colour inside a disc of the hover colour."""
    sym = _symbol(kind, toggled)
    if not circle:
        return sym
    im = Image.new('1', (BTN, BTN), 0)
    px, sp = im.load(), sym.load()
    c, r = (BTN - 1) / 2, BTN / 2 - 0.1
    for y in range(BTN):
        for x in range(BTN):
            if (x - c) ** 2 + (y - c) ** 2 <= r * r and not sp[x, y]:
                px[x, y] = 1
    return im


SMOOTH = 8        # RR_MASK_SCALE of Gooseberry's Openbox


def button_mask_smooth(kind, toggled=False, circle=False):
    """The same symbol SMOOTH times as large, for NAME@8x.xbm: Gooseberry's
    Openbox makes smooth edges from it, Debian's does not look for it and
    draws the 1-bit one. The close cross and the circle are drawn anew; the
    other symbols lie on the pixel grid already."""
    n, c = BTN * SMOOTH, BTN * SMOOTH / 2
    if kind == 'close':
        im = Image.new('1', (n, n), 0)
        d = ImageDraw.Draw(im)
        e, r = 3.1 * SMOOTH, 0.9 * SMOOTH     # half length, half width
        for sx in (1, -1):
            x0, y0, x1, y1, k = c - sx * e, c - e, c + sx * e, c + e, r / 2 ** 0.5
            d.polygon([(x0 - k, y0 + sx * k), (x0 + k, y0 - sx * k),
                       (x1 + k, y1 - sx * k), (x1 - k, y1 + sx * k)], fill=1)
            for x, y in ((x0, y0), (x1, y1)):
                d.ellipse((x - r, y - r, x + r, y + r), fill=1)
    else:
        im = _symbol(kind, toggled).resize((n, n), Image.NEAREST)
    if not circle:
        return im
    disc = Image.new('1', (n, n), 0)
    ImageDraw.Draw(disc).ellipse((1, 1, n - 2, n - 2), fill=1)
    disc.paste(0, (0, 0), im)
    return disc


def save_button(ob, name, kind, toggled=False, circle=False):
    button_mask(kind, toggled, circle).save(os.path.join(ob, name + '.xbm'))
    button_mask_smooth(kind, toggled, circle).save(
        os.path.join(ob, '%s@%dx.xbm' % (name, SMOOTH)))


def openbox_buttons(ob):
    for kind in ('close', 'iconify', 'max', 'desk', 'shade'):
        save_button(ob, kind, kind)
        for v in ('hover', 'pressed', 'disabled'):
            p = os.path.join(ob, '%s_%s.xbm' % (kind, v))
            if os.path.exists(p):
                os.remove(p)
    for kind in ('close', 'iconify', 'max'):
        for v in ('hover', 'pressed'):
            save_button(ob, '%s_%s' % (kind, v), kind, circle=True)
    save_button(ob, 'max_toggled', 'max', True)
    for v in ('hover', 'pressed'):
        save_button(ob, 'max_toggled_' + v, 'max', True, circle=True)
    for kind in ('desk', 'shade'):
        save_button(ob, kind + '_toggled', kind)


def _symbol(kind, toggled=False):
    im = Image.new('1', (BTN, BTN), 0)
    px = im.load()
    lo = (BTN - 8) // 2                     # the symbol's box, 8 x 8
    hi = lo + 7

    def box(x0, y0, x1, y1, top=1):
        for x in range(x0, x1 + 1):
            for t in range(top):
                px[x, y0 + t] = 1
            px[x, y1] = 1
        for y in range(y0, y1 + 1):
            px[x0, y] = 1
            px[x1, y] = 1

    if kind == 'close':
        # two diagonals two pixels wide, crossing on a 2 x 2 centre;
        # symmetric both ways (the pixel on the diagonal and its neighbour
        # towards the vertical middle line)
        c = (lo + hi) / 2
        for y in range(lo, hi + 1):
            for x in range(lo, hi + 1):
                if abs(y - c) - abs(x - c) in (0, 1):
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
        a, b = lo + 2, lo + 5
        for x in range(a, b + 1):
            for y in range(a, b + 1):
                if (x, y) not in ((a, a), (b, a), (a, b), (b, b)):
                    px[x, y] = 1
    return im


# Openbox on-screen display (Alt+Tab): background, text, dimmed text
OSD = {'Gooseberry': ('#ebebed', '#2f2f30', '#6e6e72'),
       'Gooseberry-Dark': ('#303133', '#f4f4f2', '#b0b0b2')}


def openbox_titlebar(dst, t):
    ob = os.path.join(dst, 'openbox-3')
    if not os.path.isdir(ob):
        return
    openbox_buttons(ob)
    tr = os.path.join(ob, 'themerc')
    with open(tr) as fh:
        lines = [l for l in fh.read().splitlines()
                 if not re.match(r'\s*(window\.(active|inactive)\.(title|label|button|border)|'
                                 r'border\.width|padding\.(width|height)|window\.label\.text)', l)]
    new = f"""
# Title bars (theme-src/make-themes.py): GNOME's flat headerbar colours
border.width: 1
padding.width: 8
padding.height: 9
window.label.text.justify: center
window.active.border.color: {t['border']}
window.inactive.border.color: {t['border']}
window.active.title.separator.color: {t['sep']}
window.inactive.title.separator.color: {t['sep']}
window.active.title.bg: Flat Gradient Vertical
window.active.title.bg.color: {t['top']}
window.active.title.bg.colorTo: {t['bottom']}
window.inactive.title.bg: Flat Gradient Vertical
window.inactive.title.bg.color: {t['itop']}
window.inactive.title.bg.colorTo: {t['ibottom']}
window.active.label.bg: Parentrelative
window.inactive.label.bg: Parentrelative
window.active.label.text.color: {t['text']}
window.inactive.label.text.color: {t['itext']}
window.active.label.text.font: shadow=n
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
window.active.button.hover.image.color: {t['circle']}
window.active.button.pressed.image.color: {t['circle_pressed']}
window.active.button.disabled.image.color: {t['ibtn']}
window.active.button.toggled.image.color: {t['btn']}
window.active.button.toggled.hover.image.color: {t['circle']}
window.active.button.toggled.pressed.image.color: {t['circle_pressed']}
window.inactive.button.unpressed.image.color: {t['ibtn']}
window.inactive.button.hover.image.color: {t['circle']}
window.inactive.button.pressed.image.color: {t['circle_pressed']}
window.inactive.button.disabled.image.color: {t['ibtn']}
window.inactive.button.toggled.image.color: {t['ibtn']}
window.inactive.button.toggled.hover.image.color: {t['circle']}
window.active.button.close.unpressed.image.color: {t['close']}
window.active.button.close.hover.image.color: {t['close_circle']}
window.active.button.close.pressed.image.color: {t['close_circle_pressed']}
window.inactive.button.close.hover.image.color: {t['close_circle']}
window.inactive.button.close.pressed.image.color: {t['close_circle_pressed']}
"""
    with open(tr, 'w') as fh:
        fh.write('\n'.join(lines).rstrip() + '\n' + new)


def gtk_titlebar_css(t):
    return f"""
/* ---------- Title bars (theme-src/make-themes.py) ----------
 * Flat headerbars and window titles in GNOME's colours, the same as the
 * Openbox frames of the Gooseberry themes; flat buttons, round title
 * buttons. */
.titlebar:not(.selection-mode), headerbar:not(.selection-mode) {{
  background-color: {t['bottom']};
  background-image: none;
  border-color: {t['sep']};
  box-shadow: none;
  color: {t['text']};
  text-shadow: none;
  -gtk-icon-shadow: none;
}}
.titlebar:backdrop:not(.selection-mode), headerbar:backdrop:not(.selection-mode) {{
  background-color: {t['ibottom']};
  background-image: none;
  color: {t['itext']};
  text-shadow: none;
}}
headerbar .title, .titlebar .title {{ color: {t['text']}; font-weight: bold; }}
headerbar .subtitle, .titlebar .subtitle {{ color: {t['sub']}; }}
headerbar:backdrop .title, .titlebar:backdrop .title,
headerbar:backdrop .subtitle, .titlebar:backdrop .subtitle {{ color: {t['itext']}; }}
headerbar label, .titlebar label {{ color: inherit; }}
headerbar button:not(.titlebutton), .titlebar button:not(.titlebutton) {{
  color: {t['text']};
  background-color: transparent;
  background-image: none;
  border-color: transparent;
  box-shadow: none;
  text-shadow: none;
  -gtk-icon-shadow: none;
}}
headerbar button:not(.titlebutton):hover, .titlebar button:not(.titlebutton):hover {{
  background-color: {t['hover_bg']};
}}
headerbar button:not(.titlebutton):active, headerbar button:not(.titlebutton):checked,
.titlebar button:not(.titlebutton):active, .titlebar button:not(.titlebutton):checked {{
  background-image: none;
  background-color: {t['active_bg']};
  box-shadow: none;
}}
headerbar button:not(.titlebutton):backdrop, .titlebar button:not(.titlebutton):backdrop {{
  background-image: none;
  background-color: transparent;
  border-color: transparent;
  box-shadow: none;
  color: {t['itext']};
}}
headerbar button:disabled, .titlebar button:disabled {{ color: {t['disabled']}; }}
headerbar entry, .titlebar entry {{
  background-color: {t['entry_bg']};
  background-image: none;
  color: {t['entry_fg']};
  border-color: transparent;
  box-shadow: none;
}}
headerbar separator, .titlebar separator {{ background-color: transparent; }}
/* a hidden search bar under the headerbar drew its bottom border as a
 * dark line between the headerbar and the window: no border */
searchbar, searchbar > revealer > box {{ border-width: 0; box-shadow: none; }}
/* a 1px line between panes (Files' sidebar and content), as in GNOME,
 * not Greybird's wide grip (nor its 8 px padding beside the line) */
paned > separator {{
  min-width: 1px;
  min-height: 1px;
  margin: 0;
  padding: 0;
  border: none;
  background-image: none;
  background-color: {t['border']};
  -gtk-icon-source: none;
  box-shadow: none;
}}
/* thin rounded scrollbars without arrows (the terminal's, list views) */
scrollbar:not(.overlay-indicator) {{
  background-color: transparent;
  background-image: none;
  border: none;
}}
scrollbar:not(.overlay-indicator) button {{ min-width: 0; min-height: 0; padding: 0; border: none; background: none; -gtk-icon-source: none; }}
scrollbar:not(.overlay-indicator) trough {{ background-color: transparent; background-image: none; border: none; }}
scrollbar:not(.overlay-indicator) slider {{
  min-width: 6px;
  min-height: 6px;
  margin: 3px;
  border: none;
  border-radius: 999px;
  background-image: none;
  background-color: {t['sb']};
}}
scrollbar:not(.overlay-indicator) slider:hover {{ background-color: {t['sb_hover']}; }}
/* the selected place in a sidebar: GNOME's flat grey row with dark text
 * (the generic white selected text was unreadable on the grey row) */
placessidebar row:selected, .sidebar row:selected {{
  background-image: none;
  background-color: {t['active_bg']};
  border-color: transparent;
}}
placessidebar row:selected, placessidebar row:selected label,
placessidebar row:selected image, .sidebar row:selected label,
.sidebar row:selected image {{ color: {t['text']}; -gtk-icon-shadow: none; }}
placessidebar row:selected:backdrop label, placessidebar row:selected:backdrop image,
.sidebar row:selected:backdrop label, .sidebar row:selected:backdrop image {{ color: {t['itext']}; }}
headerbar button.titlebutton, .titlebar button.titlebutton {{
  min-width: 24px;
  min-height: 24px;
  padding: 0;
  margin: 0 1px;
  border: none;
  border-radius: 50%;
  background-image: none;
  background-color: transparent;
  color: {t['btn']};
  box-shadow: none;
  text-shadow: none;
  -gtk-icon-shadow: none;
}}
headerbar button.titlebutton image, .titlebar button.titlebutton image {{
  color: inherit;
  opacity: 1;
}}
.titlebar button.titlebutton:hover, headerbar button.titlebutton:hover {{
  background-color: {t['circle']};
  color: {t['top']};
}}
/* Greybird's close button is a picture (button.titlebutton.close, more
 * specific than the rules above): the plain symbol instead */
.titlebar button.titlebutton.close, headerbar button.titlebutton.close,
.titlebar button.titlebutton.close:backdrop, headerbar button.titlebutton.close:backdrop {{
  background-image: none;
  background-color: transparent;
}}
.titlebar button.titlebutton.close:hover, headerbar button.titlebutton.close:hover,
.titlebar button.titlebutton.close:active, headerbar button.titlebutton.close:active {{
  background-image: none;
}}
.titlebar button.titlebutton.close:hover, headerbar button.titlebutton.close:hover {{
  background-color: {t['close_circle']};
  color: #ffffff;
}}
.titlebar button.titlebutton.close:active, headerbar button.titlebutton.close:active {{
  background-color: {t['close_circle_pressed']};
  color: #ffffff;
}}
.titlebar button.titlebutton:active, headerbar button.titlebutton:active {{
  background-color: {t['circle_pressed']};
  color: {t['top']};
}}
.titlebar button.titlebutton:backdrop, headerbar button.titlebutton:backdrop {{
  background-color: transparent;
  color: {t['ibtn']};
}}
.titlebar button.titlebutton:backdrop:hover, headerbar button.titlebutton:backdrop:hover {{
  background-color: {t['circle']};
  color: {t['top']};
}}
.titlebar button.titlebutton.close:backdrop:hover, headerbar button.titlebutton.close:backdrop:hover {{
  background-color: {t['close_circle']};
  color: #ffffff;
}}
headerbar button.titlebutton image {{ -gtk-icon-size: 12px; }}
"""


def gtk_titlebar(dst, t):
    # adw-gtk3 draws GNOME's headerbars, buttons, panes, scrollbars and
    # sidebars already: only the round title buttons are ours (the same
    # as the Openbox frames)
    css = gtk_titlebar_css(t)
    css = '\n/* ---------- Title buttons (theme-src/make-themes.py) ---------- */\n' + \
        css[css.index('headerbar button.titlebutton, .titlebar button.titlebutton {'):]
    for part in ('gtk-3.0', 'gtk-4.0'):
        for f in ('gtk.css', 'gtk-dark.css'):
            p = os.path.join(dst, part, f)
            if os.path.isfile(p) and not os.path.islink(p):
                c = css
                if part == 'gtk-3.0':   # GTK 4 only
                    c = c.replace('headerbar button.titlebutton image { -gtk-icon-size: 12px; }\n', '')
                with open(p, 'a', encoding='utf-8') as fh:
                    fh.write(c)


def adw_accent(path):
    """adw-gtk3's blue accent -> the Gooseberry green, as a plain value
    that cocon-ctrl can swap for the user's accent"""
    with open(path, encoding='utf-8') as fh:
        s = fh.read()
    s = s.replace('@define-color accent_bg_color @blue_3;',
                  '@define-color accent_bg_color %s;' % ACCENT)
    s = s.replace('--accent-bg-color: var(--accent-blue);',
                  '--accent-bg-color: %s;' % ACCENT)
    with open(path, 'w', encoding='utf-8') as fh:
        fh.write(s)


# What trim_gtk3 leaves out: apps of other desktops, libhandy widgets that
# no app of ours uses, and the coloured title bar of the old "selection
# mode". Yelp, Evince and GNOME Disks (libhandy too) use the window,
# headerbar, leaflet and status page: those rules stay.
TRIM = re.compile(r"""(?<![\w-])[.\#]?(?:
    geary | nemo | caja | gedit | budgie | xfce4-panel | xfwm |
    viewswitcher | tabbar | tabbox | tab-drag-icon | flap | avatar | keypad |
    preferencespage | storage-bar | (?<=\.)selection-mode
    )""", re.X)
CSS_TOP = re.compile(r'/\*.*?\*/|\s+|[^{};/]+(?:/(?!\*)[^{};/]*)*[;{]', re.S)


def trim_gtk3(css):
    """The GTK 3 style sheet without the selectors TRIM matches. Every
    GTK 3 process keeps its own copy of the parsed sheet, so the rules
    nothing uses cost memory in each of them. All other text stays as it
    is (cocon-ctrl replaces the accent in it)."""
    out, i = [], 0
    while i < len(css):
        m = CSS_TOP.match(css, i)
        if not m:
            raise ValueError('CSS not understood: %r' % css[i:i + 60])
        i = m.end()
        text = m.group()
        if not text.endswith('{') or text.startswith('/*'):
            out.append(text)
            continue
        depth, start = 1, i
        while depth:
            c = re.compile(r'/\*.*?\*/|[{}]', re.S).search(css, i)
            i = c.end()
            depth += {'{': 1, '}': -1}.get(c.group(), 0)
        body = css[start:i]
        if not text.startswith('@'):    # @keyframes and @media stay whole
            sels = re.split(r',(?![^()]*\))', text[:-1])
            # ":not(.selection-mode)" is a rule for everything else
            keep = [x for x in sels if not TRIM.search(re.sub(r':not\([^()]*\)', '', x))]
            if not keep:
                continue
            if len(keep) < len(sels):
                text = ','.join(keep).strip() + ' {'
        out.append(text + body)
    return re.sub(r'\n{3,}', '\n\n', ''.join(out))


def build(greybird_root, adw_root, name, src, main, shade, adw):
    rc = Recolor(main, shade)
    dst = os.path.join(OUT, name)
    shutil.rmtree(dst, ignore_errors=True)
    os.makedirs(dst)
    for part in GREYBIRD_PARTS:
        p = os.path.join(greybird_root, src, part)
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
                s = rc.text(s)
                for old, new in GREYS[name].items():
                    s = s.replace(old, new)
                with open(path, 'w', encoding='utf-8') as fh:
                    fh.write(s)
            elif f.endswith('.png'):
                rc.png(path)
    for part in ADW_PARTS:
        shutil.copytree(os.path.join(adw_root, adw, part), os.path.join(dst, part), symlinks=True)
        for d, _, files in os.walk(os.path.join(dst, part)):
            for f in files:
                if f.endswith('.css'):
                    adw_accent(os.path.join(d, f))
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
        # The window switcher and the desktop popup: the menus' colours, not
        # dark grey on black
        bg, fg, dim = OSD[name]
        for k, v in (('border.width', '12'), ('border.color', bg), ('bg.color', bg),
                     ('label.text.color', dim), ('active.label.text.color', fg)):
            t = re.sub(r'(?m)^osd\.%s:.*$' % re.escape(k), 'osd.%s: %s' % (k, v), t)
        with open(tr, 'w') as fh:
            fh.write(t)
    t = TB_BY_THEME[name]
    openbox_titlebar(dst, t)
    gtk_titlebar(dst, t)
    for f in ('gtk.css', 'gtk-dark.css'):
        p = os.path.join(dst, 'gtk-3.0', f)
        if os.path.isfile(p) and not os.path.islink(p):
            with open(p, encoding='utf-8') as fh:
                full = fh.read()
            with open(p, 'w', encoding='utf-8') as fh:
                fh.write(trim_gtk3(full))
    with open(os.path.join(dst, 'index.theme'), 'w') as fh:
        fh.write('[Desktop Entry]\nType=X-GNOME-Metatheme\nName=%s\n'
                 'Comment=Gooseberry OS theme: GNOME\'s look (adw-gtk3) with the Gooseberry green\n'
                 'Encoding=UTF-8\n\n[X-GNOME-Metatheme]\nGtkTheme=%s\n'
                 'IconTheme=Adwaita\nCursorTheme=Adwaita\n'
                 'ButtonLayout=appmenu:close\n' % (name, name))
    print(name, 'from', adw, 'and', src, '(%d blues recoloured)' % len(rc.cache))


def main():
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    for name, (src, main_c, shade, adw) in THEMES.items():
        build(sys.argv[1], sys.argv[2], name, src, main_c, shade, adw)


if __name__ == '__main__':
    main()
