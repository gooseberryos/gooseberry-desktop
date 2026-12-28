#!/bin/bash
# Builds Gooseberry's Openbox: Debian's with smooth-title-buttons.patch, as
# binary and source packages (unsigned) in openbox/dist/. It is built in a
# throwaway KVM virtual machine with Debian 13 (as the ISO is), so it
# depends on Debian's packages only, whatever this computer has.
#
# Usage: ./build.sh
#
# When Debian updates openbox (also a security update, 3.6.1-12+deb13uN),
# raise BASE and rebuild: our version sorts above Debian's, so nobody gets
# Debian's update until then. gooseberry-tests fails when that is needed.
# REV: raise it for a change of our own on the same BASE.
#
# Environment: WORK=/var/tmp/gooseberry-vm (image cache), MEM=2048, CPUS=4
# Needs: qemu-system-x86_64, qemu-img, /dev/kvm access, python3, ssh.
set -euo pipefail
BASE=3.6.1-12
REV=1

HERE="$(cd "$(dirname "$0")" && pwd)"
WORK="${WORK:-/var/tmp/gooseberry-vm}"
IMG="$WORK/debian-13-generic-amd64.qcow2"
[ -f "$IMG" ] || { echo "No $IMG (gooseberry-tests/run.sh downloads it)"; exit 2; }
RUN="$(mktemp -d "$WORK/openbox-XXXXXX")"
mkdir "$RUN/seed"
port() { python3 -c 'import socket;s=socket.socket();s.bind(("127.0.0.1",0));print(s.getsockname()[1])'; }
SSH_PORT=$(port); HTTP_PORT=$(port); QEMU_PID=""; HTTP_PID=""
cleanup() {
  [ -z "$QEMU_PID" ] || kill "$QEMU_PID" 2>/dev/null || true
  [ -z "$HTTP_PID" ] || kill "$HTTP_PID" 2>/dev/null || true
  rm -f "$RUN/disk.qcow2"          # the logs stay
}
trap cleanup EXIT
OPTS=(-i "$RUN/key" -o StrictHostKeyChecking=no -o UserKnownHostsFile=/dev/null -o LogLevel=ERROR -o ConnectTimeout=5)
vssh() { ssh "${OPTS[@]}" -p "$SSH_PORT" builder@127.0.0.1 "$@"; }

qemu-img create -q -f qcow2 -F qcow2 -b "$IMG" "$RUN/disk.qcow2" 12G
ssh-keygen -q -t ed25519 -N '' -f "$RUN/key"
echo "instance-id: $(basename "$RUN")" > "$RUN/seed/meta-data"
: > "$RUN/seed/vendor-data"
cat > "$RUN/seed/user-data" <<END
#cloud-config
users:
  - name: builder
    shell: /bin/bash
    sudo: "ALL=(ALL) NOPASSWD:ALL"
    ssh_authorized_keys: ["$(cat "$RUN/key.pub")"]
package_update: false
END
python3 -m http.server "$HTTP_PORT" --bind 127.0.0.1 --directory "$RUN/seed" > "$RUN/http.log" 2>&1 &
HTTP_PID=$!
qemu-system-x86_64 -name gooseberry-openbox-builder -enable-kvm -cpu host -m "${MEM:-2048}" -smp "${CPUS:-4}" \
  -drive file="$RUN/disk.qcow2",if=virtio,format=qcow2 \
  -nic user,model=virtio-net-pci,hostfwd=tcp:127.0.0.1:"$SSH_PORT"-:22 \
  -smbios "type=1,serial=ds=nocloud;s=http://10.0.2.2:$HTTP_PORT/" \
  -display none -serial file:"$RUN/serial.log" &
QEMU_PID=$!
echo "Builder VM started (log: $RUN/build.log)"
for _ in $(seq 100); do vssh true 2>/dev/null && break; sleep 2; done
vssh "cloud-init status --wait" > /dev/null || true
scp -q "${OPTS[@]}" -P "$SSH_PORT" "$HERE/smooth-title-buttons.patch" builder@127.0.0.1:

vssh "BASE=$BASE REV=$REV bash -s" > "$RUN/build.log" 2>&1 <<'END' || { tail -30 "$RUN/build.log"; exit 1; }
set -eux
export DEBIAN_FRONTEND=noninteractive
sudo sed -i 's/^Types: deb$/Types: deb deb-src/' /etc/apt/sources.list.d/*.sources
sudo apt-get update -q
sudo apt-get install -y -q --no-install-recommends dpkg-dev
sudo apt-get build-dep -y -q openbox
mkdir b; cd b
apt-get source -q "openbox=$BASE"
cd openbox-*/
cp ~/smooth-title-buttons.patch debian/patches/
echo smooth-title-buttons.patch >> debian/patches/series
{ cat <<CH
openbox ($BASE+gooseberry$REV) trixie; urgency=medium

  * smooth-title-buttons.patch: title bar buttons with smooth edges, for
    themes that have NAME@8x.xbm pictures.

 -- Niyas C <contact.opensourcefeed@gmail.com>  $(date -R)

CH
cat debian/changelog; } > ../changelog
mv ../changelog debian/changelog
dpkg-buildpackage -us -uc
END
V="$BASE+gooseberry$REV"
mkdir -p "$HERE/dist"
scp -q "${OPTS[@]}" -P "$SSH_PORT" "builder@127.0.0.1:b/openbox_$V*" "builder@127.0.0.1:b/lib*_${V}_amd64.deb" \
  "builder@127.0.0.1:b/openbox_${BASE%%-*}.orig.tar.*" "$HERE/dist/"
rm -f "$HERE"/dist/*-dbgsym_*
ls -l "$HERE/dist"
