#!/usr/bin/env python3
"""Build the Gooseberry GRUB theme into boot/usr/share/grub/themes/gooseberry.

  boot-src/make-grub-theme.py

Background: the dark Gooseberry wallpaper (theme/usr/share/backgrounds),
saved as baseline JPEG, which GRUB reads. Logo: the Plymouth watermark,
so GRUB and the splash show the same image in the same place. Menu
highlight: rounded pieces in the Gooseberry green (GRUB's 9-part pixmap
style, select_*.png). Fonts: GRUB .pf2 files made with grub-mkfont from
DejaVu Sans and DejaVu Sans Mono (Latin, Latin-1, Latin Extended-A and
arrows only, to keep them small).

Needs: python3-pil, grub-common (grub-mkfont), fonts-dejavu-core.
"""
import os
import subprocess

from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
TOP = os.path.dirname(HERE)
OUT = os.path.join(TOP, 'boot', 'usr', 'share', 'grub', 'themes', 'gooseberry')
WALL = os.path.join(TOP, 'theme', 'usr', 'share', 'backgrounds', 'gooseberry', 'gooseberry-dark.jpg')
LOGO = os.path.join(TOP, 'boot', 'usr', 'share', 'plymouth', 'themes', 'gooseberry', 'watermark.png')
FONTS = '/usr/share/fonts/truetype/dejavu'
RANGES = '0x20-0x7e,0xa0-0x17f,0x2190-0x2193,0x2022-0x2022,0x2026-0x2026'

ACCENT = (47, 116, 50)    # #2f7432


def highlight(r=8, alpha=235):
    """select_{nw,n,ne,w,c,e,sw,s,se}.png of a rounded box in the accent"""
    big = Image.new('RGBA', (3 * r, 3 * r), (0, 0, 0, 0))
    ImageDraw.Draw(big).rounded_rectangle((0, 0, 3 * r - 1, 3 * r - 1), r, fill=ACCENT + (alpha,))
    parts = {'nw': (0, 0), 'n': (1, 0), 'ne': (2, 0), 'w': (0, 1), 'c': (1, 1),
             'e': (2, 1), 'sw': (0, 2), 's': (1, 2), 'se': (2, 2)}
    for name, (x, y) in parts.items():
        big.crop((x * r, y * r, x * r + r, y * r + r)).save(os.path.join(OUT, 'select_%s.png' % name))


def item_box(r=8):
    """item_{nw,...,se}.png: transparent pieces as big as the highlight's.
    GRUB indents an entry's text by its box's border; with a box of the same
    size on every entry the text stays put when the selection moves."""
    for name in ('nw', 'n', 'ne', 'w', 'c', 'e', 'sw', 's', 'se'):
        Image.new('RGBA', (r, r), (0, 0, 0, 0)).save(os.path.join(OUT, 'item_%s.png' % name))


def mkfont(src, size, name):
    subprocess.run(['grub-mkfont', '-s', str(size), '-r', RANGES, '-o',
                    os.path.join(OUT, name), os.path.join(FONTS, src)], check=True)


THEME = '''# Gooseberry OS GRUB theme: the dark wallpaper, the logo of the boot
# splash and a centred menu. Built by boot-src/make-grub-theme.py.
title-text: ""
desktop-image: "background.jpg"
desktop-image-scale-method: "crop"
desktop-color: "#0f1316"
# The terminal covers the whole screen: the command line, and the screen
# 05_gooseberry_quiet blanks before the boot splash (no framed wallpaper).
terminal-font: "DejaVu Sans Mono Regular 16"
terminal-left: "0"
terminal-top: "0"
terminal-width: "100%"
terminal-height: "100%"
terminal-border: "0"

+ image {
    left = 50%-48
    top = 22%-48
    width = 96
    height = 96
    file = "logo.png"
}

+ boot_menu {
    left = 50%-320
    top = 36%
    width = 640
    height = 36%
    item_font = "DejaVu Sans Regular 18"
    selected_item_font = "DejaVu Sans Regular 18"
    item_color = "#c9d1d6"
    selected_item_color = "#ffffff"
    icon_width = 0
    icon_height = 0
    item_icon_space = 0
    item_height = 24
    item_padding = 12
    item_spacing = 14
    item_pixmap_style = "item_*.png"
    selected_item_pixmap_style = "select_*.png"
    scrollbar = false
}

+ label {
    id = "__timeout__"
    left = 0
    top = 78%
    width = 100%
    height = 24
    align = "center"
    color = "#8f9aa2"
    font = "DejaVu Sans Regular 14"
    text = "Starting Gooseberry OS in %d seconds"
}

+ label {
    left = 0
    top = 100%-48
    width = 100%
    height = 24
    align = "center"
    color = "#6f7b84"
    font = "DejaVu Sans Regular 14"
    text = "↑ ↓ choose   •   Enter start   •   E edit   •   C command line"
}
'''


def main():
    os.makedirs(OUT, exist_ok=True)
    for f in os.listdir(OUT):
        os.remove(os.path.join(OUT, f))
    Image.open(WALL).convert('RGB').resize((1920, 1080)).save(
        os.path.join(OUT, 'background.jpg'), quality=88, progressive=False, optimize=True)
    Image.open(LOGO).convert('RGBA').resize((96, 96), Image.LANCZOS).save(os.path.join(OUT, 'logo.png'))
    highlight()
    item_box()
    mkfont('DejaVuSans.ttf', 18, 'dejavu_sans_18.pf2')
    mkfont('DejaVuSans.ttf', 14, 'dejavu_sans_14.pf2')
    mkfont('DejaVuSansMono.ttf', 16, 'dejavu_sans_mono_16.pf2')
    with open(os.path.join(OUT, 'theme.txt'), 'w', encoding='utf-8') as fh:
        fh.write(THEME)
    for f in sorted(os.listdir(OUT)):
        print('%8d  %s' % (os.path.getsize(os.path.join(OUT, f)), f))


if __name__ == '__main__':
    main()
