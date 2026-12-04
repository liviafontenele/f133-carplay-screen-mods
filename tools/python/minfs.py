"""Minimal reader/patcher for the Melis MinFS image found in the ROOTFS partition.

Only plain (uncompressed) resource files are handled. Executable modules
(attribute 6) are LZMA-compressed and are never touched by these tools.
"""
import struct

ATTR_DIR = 1
SECTOR = 0x1000


def find_minfs(img):
    i = img.find(b'MINFS\x00')
    assert i >= 0, 'MINFS header not found'
    return i


def header(img, base):
    ver = struct.unpack_from('<H', img, base + 6)[0]
    root_off, root_len, count, dlen, datalen, fssize = struct.unpack_from('<6I', img, base + 8)
    return dict(ver=ver, root_off=root_off, root_len=root_len, count=count,
                dlen=dlen, datalen=datalen, fssize=fssize)


def walk(img, base, off, size, path='', out=None):
    """Return every directory entry. `entry` is the entry offset relative to base;
    `doff` the data offset relative to base; `stored`/`unp` the sizes."""
    if out is None:
        out = []
    end = off + size
    p = off
    while p < end:
        doff, stored, unp, rec, attr, nlen, elen = struct.unpack_from('<IIIHHHH', img, base + p)
        name = img[base + p + 20:base + p + 20 + nlen].decode('utf-8', 'replace')
        full = path + '/' + name
        out.append(dict(path=full, entry=p, doff=doff, stored=stored, unp=unp, rec=rec, attr=attr))
        if attr & ATTR_DIR:
            walk(img, base, doff, stored, full, out)
        p += rec
    return out


class Image:
    """A full SPI NOR dump (16 MB) with helpers to read and replace MinFS files.

    Replacement ALWAYS writes the new content into the free area after the last
    file and repoints the directory entry. Bytes of the original data region are
    never modified: doing so produced a device that showed a black screen with
    no boot logo (see docs/07-lessons-learned.md).
    """

    def __init__(self, data):
        self.img = bytearray(data)
        self.orig = bytes(data)
        self.base = find_minfs(self.img)
        self.h = header(self.img, self.base)
        self._reload()
        # the allocator starts after every file that already lives past datalen
        live_end = max(e['doff'] + e['stored'] for e in self.files.values())
        self.ptr = (max(live_end, self.h['datalen']) + SECTOR - 1) & ~(SECTOR - 1)

    def _reload(self):
        ents = walk(self.img, self.base, self.h['root_off'], self.h['root_len'])
        self.dirs = [e for e in ents if e['attr'] & ATTR_DIR]
        self.files = {e['path']: e for e in ents if not e['attr'] & ATTR_DIR}

    def read(self, path):
        e = self.files[path]
        assert e['stored'] == e['unp'], f'{path} is compressed, not supported'
        a = self.base + e['doff']
        return bytes(self.img[a:a + e['stored']])

    def _alloc(self, data):
        a = self.ptr
        assert a + len(data) <= self.h['fssize'], 'not enough free space in ROOTFS'
        self.img[self.base + a:self.base + a + len(data)] = data
        self.ptr = (a + len(data) + SECTOR - 1) & ~(SECTOR - 1)
        return a

    def _point(self, path, off, size):
        e = self.files[path]
        struct.pack_into('<III', self.img, self.base + e['entry'], off, size, size)
        self._reload()

    def put(self, path, data):
        """Store `data` as the new content of `path` (relocated to the free area)."""
        assert path in self.files, f'{path} does not exist in the image'
        off = self._alloc(data)
        self._point(path, off, len(data))
        return off

    def alias(self, path, target):
        """Make `path` share the data of `target` (both entries point to one copy)."""
        t = self.files[target]
        self._point(path, t['doff'], t['stored'])

    def free_bytes(self):
        return self.h['fssize'] - self.ptr

    def check_original_area_untouched(self):
        """Return 4 KB sectors changed inside the original data region,
        ignoring the header and directory sectors (which must change)."""
        meta_end = max([self.h['root_off'] + self.h['root_len']] +
                       [d['doff'] + d['stored'] for d in self.dirs])
        meta_end = (meta_end + SECTOR - 1) & ~(SECTOR - 1)
        bad = []
        for a in range(self.base + meta_end, self.base + self.h['datalen'], SECTOR):
            if self.img[a:a + SECTOR] != self.orig[a:a + SECTOR]:
                bad.append(a)
        return bad
