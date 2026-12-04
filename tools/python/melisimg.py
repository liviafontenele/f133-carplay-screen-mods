"""Read and replace images inside Melis UI resource files (apps/Data/*.data).

Layout: u32 at 0x14 points to the image table: u32 count, then count x (u32 offset,
u32 compressed_size). Each image blob starts with a 0x20-byte header
(u32 header_size, u32 width, u32 height, u32 format, u32 method, u32 data_offset, ...)
followed by a zlib stream (method 3).

Pixel formats seen on this device:
  fmt 2: RGB565 little endian, row stride (w*2+3)&~3
  fmt 3: RGB565 little endian + 1 byte alpha (0..31), row stride (w*3+3)&~3
"""
import struct
import zlib

import numpy as np
from PIL import Image

U = lambda b, o: struct.unpack_from('<I', b, o)[0]


def _rgb565(a):
    return (((a[..., 0] * 31 + 127) // 255) << 11) | (((a[..., 1] * 63 + 127) // 255) << 5) | ((a[..., 2] * 31 + 127) // 255)


def encode_fmt3(im):
    a = np.array(im.convert('RGBA')).astype(np.uint32)
    h, w, _ = a.shape
    stride = (w * 3 + 3) & ~3
    a5 = (a[..., 3] * 31 + 127) // 255
    p = np.where(a5 == 0, 0, _rgb565(a))
    out = np.zeros((h, stride), np.uint8)
    out[:, 0:w * 3:3] = p & 0xff
    out[:, 1:w * 3:3] = p >> 8
    out[:, 2:w * 3:3] = a5
    return zlib.compress(out.tobytes(), 9)


def encode_fmt2(im):
    a = np.array(im.convert('RGB')).astype(np.uint32)
    h, w, _ = a.shape
    stride = (w * 2 + 3) & ~3
    out = np.zeros((h, stride), np.uint8)
    p = _rgb565(a)
    out[:, 0:w * 2:2] = p & 0xff
    out[:, 1:w * 2:2] = p >> 8
    return zlib.compress(out.tobytes(), 9)


def images(d):
    img_off = U(d, 0x14)
    n = U(d, img_off)
    tab = [struct.unpack_from('<II', d, img_off + 4 + 8 * k) for k in range(n)]
    return img_off, [d[o:o + U(d, o) + s] for o, s in tab]


def info(blob):
    hs, w, h, fmt, meth = struct.unpack_from('<IIIII', blob, 0)
    return dict(header=hs, w=w, h=h, fmt=fmt, method=meth)


def decode(blob):
    """Return a PIL RGBA image for an image blob."""
    i = info(blob)
    w, h, fmt = i['w'], i['h'], i['fmt']
    raw = np.frombuffer(zlib.decompress(blob[i['header']:]), np.uint8)
    bpp = {2: 2, 3: 3, 1: 4}[fmt]
    stride = (w * bpp + 3) & ~3
    raw = raw[:stride * h].reshape(h, stride)
    if fmt == 1:
        px = raw[:, :w * 4].reshape(h, w, 4)
        return Image.fromarray(px[..., [2, 1, 0, 3]].copy(), 'RGBA')
    p = raw[:, 0:w * bpp:bpp].astype(np.uint16) | (raw[:, 1:w * bpp:bpp].astype(np.uint16) << 8)
    r = ((p >> 11) * 255 // 31).astype(np.uint8)
    g = (((p >> 5) & 63) * 255 // 63).astype(np.uint8)
    b = ((p & 31) * 255 // 31).astype(np.uint8)
    if fmt == 2:
        a = np.full_like(r, 255)
    else:
        a5 = raw[:, 2:w * 3:3].astype(np.uint16)
        a = np.minimum(255, a5 * 255 // 31).astype(np.uint8)
    return Image.fromarray(np.dstack([r, g, b, a]), 'RGBA')


def rebuild(d, blobs):
    img_off = U(d, 0x14)
    out = bytearray(d[:img_off])
    n = len(blobs)
    out += struct.pack('<I', n)
    p = img_off + 4 + 8 * n
    tab = b''
    for b in blobs:
        tab += struct.pack('<II', p, len(b) - U(b, 0))
        p += len(b)
    out += tab
    for b in blobs:
        b = bytearray(b)
        struct.pack_into('<I', b, 0x14, len(out) + U(b, 0))
        out += b
    return bytes(out)


def replace_image(d, idx, im):
    """Replace image `idx` keeping its size and format (2 or 3)."""
    _, blobs = images(d)
    old = blobs[idx]
    i = info(old)
    assert im.size == (i['w'], i['h']) and i['method'] == 3 and i['fmt'] in (2, 3), (im.size, i)
    blobs[idx] = old[:i['header']] + (encode_fmt3(im) if i['fmt'] == 3 else encode_fmt2(im))
    return rebuild(d, blobs)
