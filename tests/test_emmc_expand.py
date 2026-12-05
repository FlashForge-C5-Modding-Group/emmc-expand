"""Grows a test eMMC image laid out like the Creator 5's (stock GPT, 7.2 GiB)
and checks the result. Linux: python3 -m pytest tests"""

import os
import struct
import sys
import uuid
import zlib

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
import emmc_expand as e  # noqa: E402

STOCK_SECTORS = 15065088
# The stock partitions: (first, last, name)
STOCK = [(2048, 18431, 'kernel'), (18432, 223231, 'rootfs'),
         (223232, 239615, 'kernel2'), (239616, 444415, 'rootfs2'),
         (444416, 446463, 'ota'), (446464, 2543615, 'usershare'),
         (2543616, 14479359, 'userdata')]


def stock_gpt(parts=STOCK):
    """The first 34 sectors of a stock eMMC: protective MBR, header, 8 entries."""
    entries = bytearray(8 * 128)
    for i, (first, last, name) in enumerate(parts):
        struct.pack_into('<16s16sQQQ72s', entries, i * 128,
                         uuid.UUID('EBD0A0A2-B9E5-4433-87C0-68B6B72699C7').bytes_le,
                         uuid.uuid4().bytes_le, first, last, 0,
                         name.encode('utf-16-le'))
    hdr = bytearray(e.GPT_HEADER.pack(
        b'EFI PART', 0x10000, 92, 0, 0, 1, STOCK_SECTORS - 1, 34,
        STOCK_SECTORS - 1, uuid.uuid4().bytes_le, 2, 8, 128,
        zlib.crc32(bytes(entries))))
    struct.pack_into('<I', hdr, 16, zlib.crc32(bytes(hdr)))
    mbr = bytearray(512)
    mbr[446 + 4] = 0xee
    struct.pack_into('<II', mbr, 446 + 8, 1, STOCK_SECTORS - 1)
    mbr[510:512] = b'\x55\xaa'
    raw = bytes(mbr) + bytes(hdr).ljust(512, b'\0') + bytes(entries)
    return raw.ljust(34 * 512, b'\0')


def test_bigger_emmc_grows_userdata_to_the_end(tmp_path):
    disk = 30535680  # a 16 GB eMMC
    img = tmp_path / 'emmc.img'
    with open(img, 'wb') as f:
        f.write(stock_gpt())
        f.truncate(disk * 512)
    with open(img, 'rb') as f:
        gpt = e.Gpt(f.read(34 * 512))
    new_last = e.plan(gpt, disk, 7)
    assert new_last is not None
    with open(img, 'r+b') as f:
        for offset, data in e.rewrite(gpt, disk, 7, new_last):
            f.seek(offset)
            f.write(data)

    with open(img, 'rb') as f:
        raw = f.read(34 * 512)
        f.seek((disk - 33) * 512)
        tail = f.read(33 * 512)
    grown = e.Gpt(raw)  # checksums verified on parse
    assert grown.alt_lba == disk - 1
    assert grown.last_usable == disk - 34
    # userdata ends on a 1 MiB boundary at the end; nothing else moved
    assert [p[1:] for p in grown.used()] == STOCK[:6] + [
        (2543616, new_last, 'userdata')]
    assert (new_last + 1) % 2048 == 0 and disk - 34 - new_last < 2048
    # backup header at the last sector, pointing at its own entry copy
    backup = e.GPT_HEADER.unpack(tail[-512:-512 + 92])
    assert backup[0] == b'EFI PART'
    assert (backup[5], backup[6], backup[10]) == (disk - 1, 1, disk - 33)
    assert tail[:8 * 128] == bytes(grown.entries)
    assert struct.unpack_from('<I', raw, 446 + 12)[0] == disk - 1
    # a second run finds nothing to do
    assert e.plan(grown, disk, 7) is None


def test_stock_size_emmc_is_left_alone():
    assert e.plan(e.Gpt(stock_gpt()), STOCK_SECTORS, 7) is None


def test_refuses_unknown_layouts():
    disk = 30535680
    import pytest
    with pytest.raises(e.Refused, match='not userdata'):
        e.plan(e.Gpt(stock_gpt()), disk, 6)
    moved = STOCK[:6] + [(2543616, 14479359, 'userdata'),
                         (14481408, 14600000, 'extra')]
    with pytest.raises(e.Refused, match='not the last'):
        e.plan(e.Gpt(stock_gpt(moved)), disk, 7)
    broken = bytearray(stock_gpt())
    broken[2 * 512 + 40] ^= 1
    with pytest.raises(e.Refused, match='checksum'):
        e.Gpt(bytes(broken))
