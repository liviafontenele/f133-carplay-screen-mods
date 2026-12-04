#!/usr/bin/env python3
"""Build a raw microSD image (80 MB) for the dumper or the flasher boot0.

Card layout (must match RA303_DUMP_SECTOR / RA303_STATUS_SECTOR in ra303_dump.c):
  sector 16 and 256     boot0 (eGON.BT0), the BROM tries both
  sector 65536          FAT16 partition "RA303", 48 MB, containing
                          STATUS.TXT  4 KB, data at absolute sector 65764
                          DUMP.BIN   32 MB, data at absolute sector 65772
                          README.TXT

  mkcard.py dump  boot0_dump.bin                 dump_card.img
  mkcard.py flash boot0_flash.bin  NEW_16MB.bin  flash_card.img

Write the .img to the whole card (not a partition), e.g. on Linux
  sudo dd if=flash_card.img of=/dev/sdX bs=4M conv=fsync
or on macOS
  sudo dd if=flash_card.img of=/dev/rdiskN bs=4m
Needs: mkfs.fat (dosfstools), mcopy (mtools), sfdisk (util-linux).
"""
import os
import struct
import subprocess
import sys
import tempfile

DUMP_SECTOR, STATUS_SECTOR, PART_START = 65772, 65764, 65536

README = {
    'dump': ('SPI NOR DUMPER CARD (read-only).\r\n'
             'Insert, power the screen on and wait about 3 minutes (it may reboot by itself, that is expected).\r\n'
             'STATUS.TXT must show stage=DONE; DUMP.BIN then holds the 16 MB flash in its first half.\r\n'),
    'flash': ('SPI NOR FLASHER CARD. Writes only the ROOTFS window (0x1F0000-0xFE0000), only sectors that differ.\r\n'
              'Turn the phone Bluetooth OFF first. Insert, power on, wait about 3 minutes.\r\n'
              'STATUS.TXT must show stage=DONE and clean=16777216. Then remove the card.\r\n'),
}


def run(*cmd, **kw):
    subprocess.run(cmd, check=True, **kw)


def build(mode, boot0_path, fw_path, out_img):
    boot0 = open(boot0_path, 'rb').read()
    assert boot0[4:12] == b'eGON.BT0', 'not a boot0 image'
    w = struct.unpack(f'<{len(boot0) // 4}I', boot0)
    assert ((sum(w) - w[3] + 0x5F0A6C39) & 0xffffffff) == w[3], 'boot0 checksum invalid'
    fw = open(fw_path, 'rb').read() if fw_path else b''
    if mode == 'flash':
        assert len(fw) == 16 << 20, 'the flasher needs a full 16 MB image'
    with tempfile.TemporaryDirectory() as work:
        open(f'{work}/STATUS.TXT', 'wb').write(b'RA303-STATUS-FIL' * 256)
        open(f'{work}/DUMP.BIN', 'wb').write(fw + b'\x00' * ((32 << 20) - len(fw)))
        open(f'{work}/README.TXT', 'w').write(README[mode])
        part = f'{work}/part.img'
        run('truncate', '-s', '48M', part)
        run('mkfs.fat', '-F', '16', '-n', 'RA303', part, capture_output=True)
        for f in ['STATUS.TXT', 'DUMP.BIN', 'README.TXT']:   # order matters for the sector positions
            run('mcopy', '-i', part, f'{work}/{f}', '::' + f)
        p = open(part, 'rb').read()
    ss = p.find(b'RA303-STATUS-FIL') // 512 + PART_START
    probe = fw[:4096] if fw else None
    ds = (p.find(probe) // 512 + PART_START) if probe else None
    assert ss == STATUS_SECTOR, f'STATUS.TXT landed at {ss}, expected {STATUS_SECTOR}'
    assert ds in (None, DUMP_SECTOR), f'DUMP.BIN landed at {ds}, expected {DUMP_SECTOR}'
    img = bytearray(80 << 20)
    img[16 * 512:16 * 512 + len(boot0)] = boot0
    img[256 * 512:256 * 512 + len(boot0)] = boot0
    img[PART_START * 512:PART_START * 512 + len(p)] = p
    open(out_img, 'wb').write(img)
    run('sh', '-c', f"printf 'label: dos\\nstart={PART_START}, size=98304, type=6, bootable\\n' | sfdisk -q '{out_img}'")
    d = open(out_img, 'rb').read()
    if fw:
        assert d[DUMP_SECTOR * 512:DUMP_SECTOR * 512 + len(fw)] == fw
    print(out_img, 'ok')


if __name__ == '__main__':
    if len(sys.argv) == 4 and sys.argv[1] == 'dump':
        build('dump', sys.argv[2], None, sys.argv[3])
    elif len(sys.argv) == 5 and sys.argv[1] == 'flash':
        build('flash', sys.argv[2], sys.argv[3], sys.argv[4])
    else:
        sys.exit(__doc__)
