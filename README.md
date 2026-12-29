# gooseberry-desktop

Debian packages that turn the Cocon desktop into Gooseberry OS.

| Package | Contents |
|---|---|
| `gooseberry-desktop` | Metapackage: Cocon, the settings and the theme |
| `gooseberry-settings` | Default settings (below) |
| `gooseberry-theme` | Gooseberry and Gooseberry-Dark themes (Greybird with the Gooseberry green: GTK 2, 3 and 4, Openbox), wallpapers |
| `gooseberry-boot` | Boot splash (Plymouth) and GRUB theme |

Build with `./build.sh` (needs `dpkg-dev` and `debhelper`). The packages land in `dist/`.
The Cocon package must be 0~hg20261205.r232-12 or later: it brings the `compositor=` key
(patch 0014), the flavor themes (patch 0015), the dark panel and dock (patch 0017) and the
mixed mode (patch 0019).

## Theme

`theme/usr/share/themes/Gooseberry` and `Gooseberry-Dark` are made from Debian's Greybird and
Greybird-dark (package `greybird-gtk-theme`) by `theme-src/make-themes.py`, the way openSUSE
makes Greybird-Geeko: Greybird's widgets, with every blue (CSS, gtkrc, Openbox, PNG and SVG
assets) turned into the Gooseberry green. The title bars are Gooseberry's own, flat in
GNOME's colours, with window buttons in the style of Linux Mint's Mint-Y: the plain symbol at
rest, the symbol in a filled circle on hover (red for close). Openbox frames (XBM buttons: the
symbol cut out of a disc) and the headerbars of GTK applications (client-side decorations)
look the same, in light, mixed and dark mode. The main accent and
its shade map to exactly `#2f7432` and `#25602a`, which cocon-ctrl replaces for another accent.
Regenerate after a Greybird update:

```sh
apt-get download greybird-gtk-theme && dpkg-deb -x greybird-gtk-theme_*.deb /tmp/gb
theme-src/make-themes.py /tmp/gb/usr/share/themes ADW_GTK3_DIR   # adw-gtk3 release, unpacked
```

`theme/usr/share/icons/Gooseberry` is an icon theme that inherits Adwaita and holds Cocon's
application icons with their orange turned into the Gooseberry greens of the brand guide
(`theme-src/make-icons.py`, run on `usr/share/icons/hicolor` of the cocon package).

Three modes (Settings > Appearance, `cocon-ctrl --theme light|mixed|dark`): **mixed**, the
default, has light windows with the dark top bar, dock and wallpaper; **light** and **dark**
make everything light or dark.

## Boot

- Plymouth theme `gooseberry` (script plugin): the logo on black fades in, then breathes;
  below it a short segment glides along a thin track (no percentage: Plymouth's estimate
  knows nothing of the initramfs, so a filling bar crawled and stopped at about two thirds).
  The Plymouth default through a diversion of `plymouthd.defaults`.
- GRUB theme `gooseberry` (`boot-src/make-grub-theme.py`): the dark wallpaper, the logo and
  the menu with a green highlight. The postinst copies it to `/boot/grub/themes`, readable by
  GRUB even with an encrypted root, and `/etc/default/grub.d/gooseberry-splash.cfg` sets
  `GRUB_THEME`, `quiet splash loglevel=3` (no firmware error lines on screen) and `GRUB_GFXPAYLOAD_LINUX=keep` (no video mode switch on the
  way to the splash).
- `/etc/grub.d/05_gooseberry_quiet` hides Debian's "Loading Linux ..." lines between the menu
  and the splash (black text from the start of the boot entry on).
- The initramfs hook `gooseberry-plymouth` leaves out the drivers of graphics chips the
  computer does not have (amdgpu, radeon, nouveau, i915, xe) and so their firmware, which
  Debian's plymouth hook adds for the splash: 94 -> 65 MB on a machine without AMD graphics,
  less for GRUB to read (and decrypt) on a black screen. Not for live systems, MODULES other
  than `most`, or `GOOSEBERRY_INITRAMFS_GPU=all`.
- The GRUB menu entries say "Gooseberry OS GNU/Linux" (gooseberry-base,
  `/etc/default/grub.d/gooseberry-distributor.cfg`): only `grub-mkconfig` gets the name from
  os-release; `grub-install` and the GRUB and shim postinsts keep Debian's, which picks the
  EFI directory `/EFI/debian` that Debian's signed GRUB needs for Secure Boot.

## How the defaults are set

No file of another package is changed.

- In the Cocon session, `/usr/share/gooseberry` comes first in `XDG_DATA_DIRS`
  (`/etc/profile.d/gooseberry-apps.sh`). Its `applications/` folder hides entries that do not
  belong in the app grid (`NoDisplay=true`): picom, Openbox Configuration Manager, Vim, Zutty,
  Xfce Terminal Settings, and Cocon's own Terminal and Cocon Ctrl entries (Xfce Terminal and
  the top bar's quick settings are shown instead). Other desktops keep their full menus.
- `/etc/xdg/gooseberry` comes first in `XDG_CONFIG_DIRS` (`/etc/profile.d/gooseberry-xdg.sh`,
  and `/usr/lib/environment.d/60-gooseberry.conf` for systemd user services). It holds:
  - `openbox/rc.xml`: Debian's file with the Gooseberry theme, Cantarell, and the Cocon keys
    (Super+E Files, Super+A app grid, Alt+F2 search, Ctrl+Alt+T terminal, Super+L lock, Super+H
    minimize, Super+Tab windows, Super+1…9 the dock, Super+Page Up/Down desktops, with Shift
    for the window too, Print, Alt+Print and Shift+Print cocon-shot) and the
    laptop keys for brightness and volume (`/usr/libexec/gooseberry/keys`: brightness through
    logind, as GNOME does, volume through WirePlumber); `popupTime` is 0: the
    desktop switcher is cocon-panel's. Someone with their own `~/.config/openbox/rc.xml` sets
    that there too, else both show;
  - `picom.conf`: shadows, 10 px corners, blur, short fades; GTK 4 popovers (transparent
    menu windows that draw their own shadow) get none of them;
  - `cocon/favorites`: the dock, top first: Files, the web browser, Terminal, Trash,
    Optional Features;
  - `autostart/picom.desktop`: hides the picom package's own autostart entry;
  - `xfce4/xfconf/xfce-perchannel-xml/xfce4-terminal.xml`: xfce4-terminal colours from the GTK
    theme (light or dark with the windows), Monospace 11, no menu bar.
- Files that no package owns:
  - `/etc/xdg/gtk-3.0/settings.ini`: Gooseberry theme, Adwaita icons and cursor, Cantarell 11;
  - `/etc/xdg/cocon/theme.conf`: light and dark themes, wallpapers per mode and accent;
  - `/etc/xdg/cocon/panel.conf` and `dock.conf`: `style=dark` (mixed mode by default), dock on
    the left, 32-pixel icons;
  - `/etc/xdg/cocon/session.conf`: `compositor=gooseberry-compositor`;
  - `/usr/share/X11/xorg.conf.d/50-gooseberry-touchpad.conf`: tap to click and natural scrolling.

A user's own files (`~/.config/...`) always win. On first install the postinst of
`gooseberry-settings` points `x-terminal-emulator` at xfce4-terminal.

## Compositor

`gooseberry-compositor` asks picom (`--diagnostics`) whether OpenGL is hardware accelerated. With
a GPU driver it uses the glx backend (blur, vsync); with a software renderer (llvmpipe, as in
virtual machines) or no OpenGL it uses xrender, without blur: there glx is slow and windows mapped
after picom starts may stay invisible. The backend in use is written to
`$XDG_RUNTIME_DIR/gooseberry-compositor`. A `~/.config/picom.conf` is used as it is.

## Update notifier

`gooseberry-update-check.timer` (systemd user timer, 15 minutes after login, then every 6 hours)
runs `/usr/libexec/gooseberry/update-check`. It counts what `apt upgrade` would install and shows
one notification per new count. A click on it, on the popup or later in the notification history
under the clock, opens **Software Update** (`gooseberry-software-update.desktop`, also in the app
menu). The panel opens the app itself (cocon-panel hint `x-cocon-open-entry`), so no process
waits for the click. apt's own `apt-daily.timer` refreshes the package lists.

**Software Update** (`/usr/libexec/gooseberry/software-update`, Python and GTK 3) lists the
updates, security first, all ticked, without a password. Update runs
`/usr/libexec/gooseberry/update-helper` as root (pkexec, action `org.gooseberryos.update`): it
refreshes the lists, takes only packages apt itself would upgrade, brings what they need, never
removes a package, and keeps the "installed automatically" marks. A package left out is offered
again next time. The window cannot be closed while it installs, and the helper finishes even if
the session ends.

**Security updates** install on their own, once a day: Debian's `unattended-upgrades`, started by
apt's `apt-daily-upgrade.timer` (`/etc/apt/apt.conf.d/51gooseberry-security`: the Debian security
archive only, never a restart). Not on battery, not on a metered connection, not in the live
session. The switch in Software Update writes or removes `52gooseberry-security-off`.
- Its helper that waits for the shutdown (30 MB) does not run: a drop-in for
  `unattended-upgrades.service` does the same at the shutdown only.
- apt refuses a restart while it installs; for this daily run it does not
  (`/usr/share/gooseberry/apt/security-upgrade.conf`): the restart waits until the package at hand
  is done, the rest is installed the next day.
- `update-check` tells once when a restart is needed (`/run/reboot-required`, a new kernel).

## Openbox

`openbox/` builds Debian's Openbox with `smooth-title-buttons.patch`: title bar buttons get smooth
edges when the theme has `NAME@8x.xbm` next to `NAME.xbm` (Debian's Openbox draws them pixel by
pixel, on or off). `openbox/build.sh` builds it in a throwaway VM; the ISO and the apt repository
take it from `openbox/dist`. Our version sorts above Debian's: rebuild it (`BASE`) whenever Debian
updates openbox; the desktop test fails when that is due.

## Memory

zram-tools gives a compressed swap in RAM (Debian defaults: lz4, half of the RAM).

Nothing stays in memory that the Cocon session does not need:

- `autostart/blueman.desktop` (`NotShowIn=Cocon`): no Blueman applet (34 MiB of Python). cocon-ctrl
  is the Bluetooth pairing agent (cocon patch 0042). Blueman's manager starts the applet while it
  is open; `/usr/lib/systemd/user/blueman-applet.service.d/gooseberry-obex.conf` stops obexd with
  it (10.5 MiB), unless a file is being sent.
- `autostart/print-applet.desktop`: no print queue applet (25 MiB) when Printing is installed.
- `/usr/lib/systemd/system/ModemManager.service.d/gooseberry-on-demand.conf` and
  `/usr/lib/udev/rules.d/80-gooseberry-modem.rules`: ModemManager (6.3 MiB) runs only when a modem
  port is there, at boot or plugged in later.
- `/usr/share/X11/xorg.conf.d/20-gooseberry-no-3d.conf`: no glamor on virtual graphics cards
  without 3D (QEMU, VBoxVGA, Hyper-V, QXL). Xorg refused glamor on llvmpipe anyway; the attempt
  left 27 MiB of LLVM and Mesa pages in Xorg.

Language is not the lever: an empty GTK 3 window takes 8.4 MiB in C and 23.3 MiB in Python, and
the Cocon tools are C already. The savings are in what runs at all.

## Tests

`../gooseberry-tests/run.sh --desktop` installs these packages in a KVM virtual machine with 2 GB of
RAM and checks the compositor, the theme and dark mode, the touchpad (a virtual multi-touch
touchpad), zram, the update notifier and the memory budget.
