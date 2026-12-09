#!/usr/bin/env python3
"""Build the Gooseberry icon theme: GNOME's icons for the Cocon names.

  theme-src/make-icons.py GNOME_APPS_DIR [ADWAITA_DIR]

GNOME_APPS_DIR is usr/share/icons/hicolor/scalable/apps unpacked from the
Debian packages of the GNOME applications whose icons are used:

  apt-get download nautilus-data gnome-control-center-data \\
      gnome-text-editor loupe gnome-system-monitor totem-common \\
      gnome-connections gnome-screenshot gnome-console gnome-software-common
  for f in *.deb; do dpkg-deb -x "$f" x; done
  theme-src/make-icons.py x/usr/share/icons/hicolor/scalable/apps

ADWAITA_DIR is the Adwaita icon theme (default /usr/share/icons/Adwaita).

Cocon asks for its own icon names (cocon-files, cocon-wifi, ...). The
result, theme/usr/share/icons/Gooseberry, answers them with the standard
GNOME icons, so the desktop looks like GNOME:

- applications (Files, Settings, Text Editor, ...): the icon of the
  matching GNOME application, unchanged;
- interface icons (categories, settings pages, sound, Wi-Fi, ...): the
  Adwaita symbolic icon of the same meaning, in GNOME's mid grey
  (#77767b), which reads on light and dark backgrounds alike (Cocon loads
  these names as normal icons, so GTK does not recolour them).

The theme inherits Adwaita and hicolor for everything else.
"""
import os
import re
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(os.path.dirname(HERE), 'theme', 'usr', 'share', 'icons', 'Gooseberry')
GREY = '#77767b'

# Cocon name -> GNOME application icon (file in GNOME_APPS_DIR)
APPS = {
    'cocon-files': 'org.gnome.Nautilus',
    'cocon-prefs': 'org.gnome.Settings',
    'cocon-edit': 'org.gnome.TextEditor',
    'cocon-image': 'org.gnome.Loupe',
    'cocon-mon': 'org.gnome.SystemMonitor',
    'cocon-player': 'org.gnome.Totem',
    'cocon-remote': 'org.gnome.Connections',
    'cocon-shot': 'org.gnome.Screenshot',
    'cocon-terminal': 'org.gnome.Console',
    # the Optional Features launcher of gooseberry-welcome
    'system-software-install': 'org.gnome.Software',
}

# Cocon name -> Adwaita symbolic icon (without -symbolic)
SYMBOLIC = {
    'cocon-dash': 'view-app-grid',
    'cocon-dock': 'view-app-grid',
    'cocon-logout': 'system-log-out',
    'cocon-battery': 'battery-level-80',
    'cocon-battery-low': 'battery-caution',
    'cocon-battery-caution': 'battery-caution',
    'cocon-bluetooth-off': 'bluetooth-disabled',
    'cocon-wifi-signal-none': 'network-wireless-signal-none',
    'cocon-wired-off': 'network-wired-disconnected',
    'cocon-bluetooth': 'bluetooth-active',
    'cocon-brightness': 'display-brightness',
    'cocon-camera': 'camera-photo',
    'cocon-cat-accessories': 'applications-utilities',
    'cocon-cat-all': 'view-app-grid',
    'cocon-cat-development': 'applications-engineering',
    'cocon-cat-games': 'applications-games',
    'cocon-cat-graphics': 'applications-graphics',
    'cocon-cat-internet': 'web-browser',
    'cocon-cat-multimedia': 'applications-multimedia',
    'cocon-cat-office': 'x-office-document',
    'cocon-cat-system': 'applications-system',
    'cocon-dark': 'weather-clear-night',
    'cocon-disc': 'media-optical',
    'cocon-disk': 'drive-harddisk',
    'cocon-display': 'video-display',
    'cocon-folder': 'folder',
    'cocon-forum': 'system-users',
    'cocon-graphics': 'applications-graphics',
    'cocon-hardware': 'preferences-system-devices',
    'cocon-help': 'help-browser',
    'cocon-home': 'user-home',
    'cocon-install': 'system-software-install',
    'cocon-lang': 'preferences-desktop-locale',
    'cocon-laptop': 'computer',
    'cocon-light': 'weather-clear',
    'cocon-lock': 'system-lock-screen',
    'cocon-memory': 'media-flash',
    'cocon-news': 'preferences-system-details',
    'cocon-notification': 'preferences-system-notifications',
    'cocon-password': 'dialog-password',
    'cocon-plug': 'ac-adapter',
    'cocon-printer': 'printer',
    'cocon-reboot': 'system-reboot',
    'cocon-server': 'network-server',
    'cocon-shot-area': 'selection-mode',
    'cocon-shot-screen': 'video-display',
    'cocon-shot-window': 'window-new',
    'cocon-shutdown': 'system-shutdown',
    'cocon-sound': 'audio-volume-high',
    'cocon-sound-low': 'audio-volume-low',
    'cocon-sound-muted': 'audio-volume-muted',
    'cocon-storage': 'drive-multidisk',
    'cocon-time': 'preferences-system-time',
    'cocon-update': 'software-update-available',
    'cocon-user': 'avatar-default',
    'cocon-users': 'system-users',
    'cocon-wifi': 'network-wireless',
    'cocon-wifi-signal-ok': 'network-wireless-signal-ok',
    'cocon-wifi-signal-weak': 'network-wireless-signal-weak',
    'cocon-wired': 'network-wired',
}

# Cocon's own symbolic names -> Adwaita symbolic (unchanged: GTK draws
# them in the text colour); the panel's Activities button is the first
SYMBOLIC_ALIASES = {
    'cocon-dash': 'view-app-grid',
    # the quick settings button at the right end of the top bar: GNOME's
    # power icon
    'cocon-ctrl': 'system-shutdown',
}

# symbolic icons of GNOME applications (in GNOME_APPS_DIR/../../symbolic/apps),
# answering a standard name: GNOME's Settings gear for the settings buttons
GNOME_SYMBOLIC = {
    'preferences-system': 'org.gnome.Settings',
    'utilities-system-monitor': 'org.gnome.SystemMonitor',
}

INDEX = """[Icon Theme]
Name=Gooseberry
Comment=Adwaita, with GNOME's icons for the Cocon desktop
Inherits=Adwaita,hicolor
Directories=scalable/apps,symbolic/apps

[scalable/apps]
Size=48
MinSize=8
MaxSize=512
Context=Applications
Type=Scalable

[symbolic/apps]
Size=16
MinSize=8
MaxSize=512
Context=Applications
Type=Scalable
"""


def find_symbolic(adwaita, name):
    for d in sorted(os.listdir(os.path.join(adwaita, 'symbolic'))):
        p = os.path.join(adwaita, 'symbolic', d, name + '-symbolic.svg')
        if os.path.isfile(p):
            return p
    sys.exit('missing Adwaita icon: %s-symbolic' % name)


def grey(svg):
    # every colour of the symbolic icon (fills and strokes) in GNOME's grey
    svg = re.sub(r'#[0-9a-fA-F]{6}\b|#[0-9a-fA-F]{3}\b', GREY, svg)
    svg = re.sub(r'(fill|stroke)="(?!none)(?!url)[a-z]+"', r'\1="%s"' % GREY, svg)
    # parts without a colour of their own take the default fill: set it
    return re.sub(r'<svg\b', '<svg fill="%s"' % GREY, svg, count=1)


def main():
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    apps = sys.argv[1]
    adwaita = sys.argv[2] if len(sys.argv) > 2 else '/usr/share/icons/Adwaita'
    shutil.rmtree(OUT, ignore_errors=True)
    dst = os.path.join(OUT, 'scalable', 'apps')
    os.makedirs(dst)
    for name, src in APPS.items():
        p = os.path.join(apps, src + '.svg')
        if not os.path.isfile(p):
            sys.exit('missing GNOME icon: ' + p)
        shutil.copyfile(p, os.path.join(dst, name + '.svg'))
    for name, src in SYMBOLIC.items():
        with open(find_symbolic(adwaita, src), encoding='utf-8') as fh:
            svg = fh.read()
        with open(os.path.join(dst, name + '.svg'), 'w', encoding='utf-8') as fh:
            fh.write(grey(svg))
    sym = os.path.join(OUT, 'symbolic', 'apps')
    os.makedirs(sym)
    for name, src in SYMBOLIC_ALIASES.items():
        shutil.copyfile(find_symbolic(adwaita, src),
                        os.path.join(sym, name + '-symbolic.svg'))
    gsym = os.path.join(apps, '..', '..', 'symbolic', 'apps')
    for name, src in GNOME_SYMBOLIC.items():
        p = os.path.join(gsym, src + '-symbolic.svg')
        if not os.path.isfile(p):
            sys.exit('missing GNOME icon: ' + p)
        shutil.copyfile(p, os.path.join(sym, name + '-symbolic.svg'))
    with open(os.path.join(OUT, 'index.theme'), 'w') as fh:
        fh.write(INDEX)
    print('Gooseberry icons: %d GNOME application icons, %d Adwaita symbolic'
          % (len(APPS), len(SYMBOLIC)))


if __name__ == '__main__':
    main()
