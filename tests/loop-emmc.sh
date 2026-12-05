#!/bin/sh
# Full run on a test eMMC (Linux, as root): a 16 GiB sparse image with the stock
# Creator 5 partition table, attached as a loop device, userdata formatted and
# mounted, then expanded while mounted. Needs python3, sgdisk-free.
set -eu
HERE=$(cd "$(dirname "$0")/.." && pwd)
W=$(mktemp -d)
trap 'umount "$W/mnt" 2>/dev/null; [ -n "${L:-}" ] && losetup -d "$L"; rm -rf "$W"' EXIT
python3 -c "
import sys; sys.path.insert(0, '$HERE/tests'); import test_emmc_expand as t
f = open('$W/emmc.img', 'wb'); f.write(t.stock_gpt()); f.truncate(16 << 30)"
L=$(losetup -fP --show "$W/emmc.img")
sleep 1
mkfs.ext4 -q -F "${L}p7"
mkdir "$W/mnt" && mount "${L}p7" "$W/mnt" && echo kept > "$W/mnt/file"
python3 "$HERE/emmc_expand.py" --mount "$W/mnt"
python3 "$HERE/emmc_expand.py" --mount "$W/mnt"
df -h "$W/mnt" | tail -1
[ "$(cat "$W/mnt/file")" = kept ]
umount "$W/mnt"
e2fsck -fn "${L}p7" >/dev/null
echo "test eMMC expanded, file kept, fsck clean"
