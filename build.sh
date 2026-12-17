#!/bin/sh
# Builds the gooseberry-desktop packages into dist/ (unsigned).
# Needs: dpkg-dev, debhelper.
set -eu
cd "$(dirname "$0")"
dpkg-buildpackage -us -uc -b "$@"
mkdir -p dist
v=$(dpkg-parsechangelog -S Version)
for f in ../gooseberry-desktop_"$v"_*.buildinfo ../gooseberry-desktop_"$v"_*.changes \
         ../gooseberry-desktop_"$v"_all.deb ../gooseberry-base_"$v"_all.deb ../gooseberry-archive-keyring_"$v"_all.deb \
         ../gooseberry-settings_"$v"_all.deb \
         ../gooseberry-theme_"$v"_all.deb ../gooseberry-boot_"$v"_all.deb ../gooseberry-welcome_"$v"_all.deb; do
	[ -e "$f" ] && mv "$f" dist/
done
ls -l dist
