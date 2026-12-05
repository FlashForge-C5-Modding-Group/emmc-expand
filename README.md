# eMMC expand

An OpenCreator plugin for a Creator 5 / 5 Pro with a bigger eMMC than stock. It grows `/usr/data` (the
`userdata` partition) to use the whole eMMC.

```sh
oc-plugin install https://github.com/FlashForge-C5-Modding-Group/emmc-expand.git
```

It runs once on install and then at every boot:

1. **Checks that the eMMC is bigger.** Flashing the stock image onto a bigger eMMC leaves the stock partition
   table in place, and that table ends where the stock 7.2 GiB eMMC ends. If the eMMC isn't bigger than its
   partition table, nothing is changed. A stock printer is left exactly as it is.
2. **Grows `userdata` in the partition table** to the end of the eMMC. Only that partition's end moves. The
   kernels, root filesystems, `ota` and `usershare` stay where they are, so booting and updates aren't affected.
3. **Grows the filesystem** with `resize2fs` while `/usr/data` stays mounted. If the kernel won't take the new
   partition size while it's mounted, the next boot finishes it. The log says when a reboot is needed.

Before writing anything it checks the partition table's checksums, that the partition mounted on `/usr/data`
is `userdata`, and that it is the last partition. If anything doesn't match, it leaves the eMMC alone and says why.

## Commands

```sh
oc-plugin logs emmc-expand          # what it did at the last boot
/usr/data/opencreator/plugins/emmc-expand/bin/emmc-expand.sh --check   # report only, change nothing
```

Removing the plugin leaves the eMMC as it is. Partitions are never shrunk.
