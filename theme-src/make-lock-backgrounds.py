#!/usr/bin/env python3
"""The login and lock screen backgrounds: the dark wallpaper, blurred
and dimmed, so the clock and the prompt read well on it.

  gooseberry-login.jpg  cocon-dm (/etc/xdg/cocon/greeter.conf)
  gooseberry-lock.ppm   cocon-lock (/etc/xdg/cocon/lock.conf): a binary
                        PPM, as the setuid locker links no image library

Small (960 x 540): blurred, it is scaled up without visible loss.
Run from anywhere; writes into theme/usr/share/backgrounds/gooseberry.
"""
import os
from PIL import Image, ImageEnhance, ImageFilter

TOP = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DIR = os.path.join(TOP, 'theme', 'usr', 'share', 'backgrounds', 'gooseberry')

im = Image.open(os.path.join(DIR, 'gooseberry-dark.jpg')).convert('RGB')
im = im.resize((960, 540), Image.LANCZOS).filter(ImageFilter.GaussianBlur(10))
im = ImageEnhance.Brightness(im).enhance(0.72)
im.save(os.path.join(DIR, 'gooseberry-login.jpg'), quality=92)
im.save(os.path.join(DIR, 'gooseberry-lock.ppm'))
