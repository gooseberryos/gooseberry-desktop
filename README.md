# gooseberry-desktop

Debian packages that turn the Cocon desktop into Gooseberry OS.

| Package | Contents |
|---|---|
| `gooseberry-desktop` | Metapackage: Cocon, the settings and the theme |
| `gooseberry-settings` | Default settings (below) |
| `gooseberry-theme` | Gooseberry and Gooseberry-Dark themes (GTK 3 accent layer on Adwaita, Openbox), wallpapers |

Build with `./build.sh` (needs `dpkg-dev` and `debhelper`). The packages land in `dist/`.
The Cocon package must be 0~hg20261205.r232-6 or later: it brings the `compositor=` key
(patch 0014) and the flavor themes (patch 0015).

## How the defaults are set

No file of another package is changed.

- `/etc/xdg/gooseberry` comes first in `XDG_CONFIG_DIRS` (`/etc/profile.d/gooseberry-xdg.sh`,
  and `/usr/lib/environment.d/60-gooseberry.conf` for systemd user services). It holds:
  - `openbox/rc.xml`: Debian's file with the Gooseberry theme, Cantarell, and the Cocon keys
    (Super+E Files, Alt+F2 search, Ctrl+Alt+T terminal, Super+L lock);
  - `picom.conf`: shadows, 10 px corners, blur, short fades;
  - `autostart/picom.desktop`: hides the picom package's own autostart entry.
- Files that no package owns:
  - `/etc/xdg/gtk-3.0/settings.ini`: Gooseberry theme, Adwaita icons and cursor, Cantarell 11;
  - `/etc/xdg/cocon/theme.conf`: light and dark themes, wallpapers and accent for dark mode;
  - `/etc/xdg/cocon/dock.conf`: dock on the left;
  - `/etc/xdg/cocon/session.conf`: `compositor=gooseberry-compositor`;
  - `/usr/share/X11/xorg.conf.d/50-gooseberry-touchpad.conf`: tap to click and natural scrolling.

A user's own files (`~/.config/...`) always win.

## Compositor

`gooseberry-compositor` asks picom (`--diagnostics`) whether OpenGL is hardware accelerated. With
a GPU driver it uses the glx backend (blur, vsync); with a software renderer (llvmpipe, as in
virtual machines) or no OpenGL it uses xrender, without blur: there glx is slow and windows mapped
after picom starts may stay invisible. The backend in use is written to
`$XDG_RUNTIME_DIR/gooseberry-compositor`. A `~/.config/picom.conf` is used as it is.

## Update notifier

`gooseberry-update-check.timer` (systemd user timer, 15 minutes after login, then every 6 hours)
runs `/usr/libexec/gooseberry/update-check`. It counts what `apt upgrade` would install and shows
one notification per new count. apt's own `apt-daily.timer` refreshes the package lists.

## Memory

zram-tools gives a compressed swap in RAM (Debian defaults: lz4, half of the RAM, at most 512 MiB).

## Tests

`../gooseberry-tests/run.sh --desktop` installs these packages in a KVM virtual machine with 2 GB of
RAM and checks the compositor, the theme and dark mode, the touchpad (a virtual multi-touch
touchpad), zram, the update notifier and the memory budget.
