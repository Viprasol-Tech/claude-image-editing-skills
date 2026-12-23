#!/usr/bin/env python3
"""Inspect an image without decoding it: format, size, location data, rotation, colour profile.
Part of claude-image-editing-skills by Viprasol Tech Private Limited.

  python img_inspect.py photo.jpg
  python img_inspect.py photo.jpg thumb.png --json
  python img_inspect.py --self-test

Reads the file (up to 256 MB) with the Python standard library (3.10+) and parses its headers without
decoding any pixels: JPEG, PNG, WebP, GIF, and AVIF/HEIC (best effort). Nothing is written or sent anywhere.
Reports: width and height as stored, the EXIF Orientation tag and the size as displayed,
whether EXIF, GPS, XMP, IPTC or C2PA Content Credentials are present, the embedded colour
profile's name, alpha, bit depth, JPEG chroma subsampling, progressive JPEG and CMYK.
Exit codes: 0 read, 1 at least one file could not be read, 2 usage error.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import struct
import sys
import zlib

MAX_BYTES = 256 * 1024 * 1024          # refuse to read bigger files whole
# EXIF tag 274 values as exiftool names them
ORIENTATION_NAMES = {1: "normal", 2: "mirrored", 3: "rotated 180", 4: "mirrored vertically",
                     5: "mirrored + rotated 270 CW", 6: "rotated 90 CW", 7: "mirrored + rotated 90 CW",
                     8: "rotated 270 CW"}
GPS_COORD_TAGS = {0x0002, 0x0004}      # GPSLatitude, GPSLongitude


def new_report(path: str, size: int) -> dict:
    return {"file": path, "bytes": size, "format": None, "width": None, "height": None,
            "display_width": None, "display_height": None, "orientation": None,
            "exif": False, "gps": False, "gps_coordinates": False, "xmp": False, "xmp_gps": False,
            "iptc": False, "c2pa": False, "icc": None, "colour": None, "alpha": None,
            "bit_depth": None, "progressive": None, "subsampling": None, "animated": None,
            "notes": []}


# ---------- EXIF (TIFF structure) ----------

def parse_exif(tiff: bytes, rep: dict) -> None:
    """Read Orientation and GPS presence from a TIFF-structured EXIF block."""
    rep["exif"] = True
    if len(tiff) < 8 or tiff[:2] not in (b"II", b"MM"):
        rep["notes"].append("EXIF block present but not readable")
        return
    end = "<" if tiff[:2] == b"II" else ">"
    try:
        (ifd0,) = struct.unpack(end + "I", tiff[4:8])
        entries = read_ifd(tiff, ifd0, end)
    except (struct.error, ValueError):
        rep["notes"].append("EXIF block present but damaged")
        return
    if 0x0112 in entries:
        typ, count, raw = entries[0x0112]
        if typ == 3 and count >= 1:
            rep["orientation"] = struct.unpack(end + "H", raw[:2])[0]
    if 0x8825 in entries:
        rep["gps"] = True
        typ, count, raw = entries[0x8825]
        try:
            (off,) = struct.unpack(end + "I", raw[:4])
            gps = read_ifd(tiff, off, end)
            rep["gps_coordinates"] = bool(GPS_COORD_TAGS & set(gps))
        except (struct.error, ValueError):
            rep["notes"].append("GPS block present but damaged")


def read_ifd(tiff: bytes, offset: int, end: str) -> dict:
    if offset < 8 or offset + 2 > len(tiff):
        raise ValueError("IFD offset out of range")
    (n,) = struct.unpack(end + "H", tiff[offset:offset + 2])
    if n > 1000:
        raise ValueError("implausible IFD")
    out = {}
    for i in range(n):
        p = offset + 2 + 12 * i
        if p + 12 > len(tiff):
            raise ValueError("IFD runs past the block")
        tag, typ, count = struct.unpack(end + "HHI", tiff[p:p + 8])
        out[tag] = (typ, count, tiff[p + 8:p + 12])
    return out


# ---------- ICC ----------

def icc_name(profile: bytes) -> str:
    """Return the profile description, or the colour space signature if there is none."""
    if len(profile) < 132:
        return "unreadable profile"
    space = profile[16:20].decode("latin-1").strip()
    (count,) = struct.unpack(">I", profile[128:132])
    for i in range(min(count, 200)):
        p = 132 + 12 * i
        if p + 12 > len(profile):
            break
        sig, off, size = struct.unpack(">4sII", profile[p:p + 12])
        if sig != b"desc" or off + size > len(profile):
            continue
        tag = profile[off:off + size]
        if tag[:4] == b"desc" and len(tag) >= 12:              # ICC v2 textDescriptionType
            (n,) = struct.unpack(">I", tag[8:12])
            return tag[12:12 + n].split(b"\0")[0].decode("latin-1", "replace").strip()
        if tag[:4] == b"mluc" and len(tag) >= 28:              # ICC v4 multiLocalizedUnicodeType
            (n_rec,) = struct.unpack(">I", tag[8:12])
            if n_rec:
                ln, lo = struct.unpack(">II", tag[20:28])
                return tag[lo:lo + ln].decode("utf-16-be", "replace").strip("\0 ")
    return f"unnamed {space} profile"


def classify_icc(rep: dict) -> None:
    name = (rep["icc"] or "").lower()
    if not name:
        return
    if "srgb" in name or "iec61966" in name:
        return
    if any(k in name for k in ("p3", "adobe rgb", "prophoto", "rec2020", "bt.2020", "wide")):
        rep["notes"].append(f"wide-gamut profile '{rep['icc']}': convert to sRGB for the web "
                            "or colours may look dull where profiles are ignored")
    elif "cmyk" in name or rep["colour"] == "CMYK":
        rep["notes"].append(f"print profile '{rep['icc']}': convert to sRGB before posting online")


# ---------- JPEG ----------

SOF = {0xC0, 0xC1, 0xC2, 0xC3, 0xC5, 0xC6, 0xC7, 0xC9, 0xCA, 0xCB, 0xCD, 0xCE, 0xCF}


def parse_jpeg(d: bytes, rep: dict) -> None:
    rep["format"] = "JPEG"
    icc_parts: dict[int, bytes] = {}
    p = 2
    while p + 4 <= len(d):
        if d[p] != 0xFF:
            raise ValueError("JPEG marker expected")
        m = d[p + 1]
        if m == 0xFF:                       # fill byte
            p += 1
            continue
        if m in (0xD8, 0x01) or 0xD0 <= m <= 0xD7:
            p += 2
            continue
        if m in (0xD9, 0xDA):               # end of image / start of scan: metadata is over
            break
        (ln,) = struct.unpack(">H", d[p + 2:p + 4])
        if ln < 2 or p + 2 + ln > len(d):
            raise ValueError("JPEG is cut off or damaged")
        seg = d[p + 4:p + 2 + ln]
        if m == 0xE1 and seg.startswith(b"Exif\0\0"):
            parse_exif(seg[6:], rep)
        elif m == 0xE1 and seg.startswith(b"http://ns.adobe.com/xap/1.0/\0"):
            note_xmp(seg[29:], rep)
        elif m == 0xE2 and seg.startswith(b"ICC_PROFILE\0") and len(seg) > 14:
            icc_parts[seg[12]] = seg[14:]
        elif m == 0xED and seg.startswith(b"Photoshop 3.0\0") and b"8BIM\x04\x04" in seg:
            rep["iptc"] = True
        elif m == 0xEB and (b"c2pa" in seg or b"jumb" in seg):
            rep["c2pa"] = True
        elif m in SOF and len(seg) >= 6:
            rep["bit_depth"] = seg[0]
            rep["height"], rep["width"] = struct.unpack(">HH", seg[1:5])
            comps = seg[5]
            rep["progressive"] = m in (0xC2, 0xC6, 0xCA, 0xCE)
            rep["colour"] = {1: "grey", 3: "YCbCr", 4: "CMYK"}.get(comps, f"{comps} channels")
            if comps == 3 and len(seg) >= 6 + 9:
                f = [(seg[7 + 3 * i] >> 4, seg[7 + 3 * i] & 15) for i in range(3)]
                ch = max(f[1][0], f[2][0]) or 1
                cv = max(f[1][1], f[2][1]) or 1
                h, v = f[0][0] // ch, f[0][1] // cv
                rep["subsampling"] = {(1, 1): "4:4:4", (2, 1): "4:2:2", (2, 2): "4:2:0",
                                      (1, 2): "4:4:0", (4, 1): "4:1:1"}.get((h, v), f"{h}x{v}")
        p += 2 + ln
    if icc_parts:
        rep["icc"] = icc_name(b"".join(icc_parts[k] for k in sorted(icc_parts)))
    rep["alpha"] = False
    if rep["colour"] == "CMYK":
        rep["notes"].append("CMYK JPEG: many browsers and sites show it with wrong colours; convert to sRGB")


def note_xmp(xmp: bytes, rep: dict) -> None:
    rep["xmp"] = True
    if re.search(rb"exif:GPS(Latitude|Longitude)", xmp):
        rep["xmp_gps"] = True
    if b"c2pa" in xmp.lower() and b"provenance" in xmp.lower():
        rep["c2pa"] = True


# ---------- PNG ----------

def parse_png(d: bytes, rep: dict) -> None:
    rep["format"] = "PNG"
    p = 8
    frames = False
    trns = False
    while p + 8 <= len(d):
        ln, typ = struct.unpack(">I4s", d[p:p + 8])
        body = d[p + 8:p + 8 + ln]
        if typ == b"IHDR":
            rep["width"], rep["height"], depth, ctype = struct.unpack(">IIBB", body[:10])
            rep["bit_depth"] = depth
            rep["colour"] = {0: "grey", 2: "RGB", 3: "palette", 4: "grey+alpha", 6: "RGBA"}.get(ctype)
            rep["alpha"] = ctype in (4, 6)
        elif typ == b"iCCP":
            name, _, rest = body.partition(b"\0")
            try:
                rep["icc"] = icc_name(zlib.decompress(rest[1:]))
            except zlib.error:
                rep["icc"] = name.decode("latin-1", "replace") or "unreadable profile"
        elif typ == b"sRGB" and not rep["icc"]:
            rep["icc"] = "sRGB (chunk)"
        elif typ == b"eXIf":
            parse_exif(body, rep)
        elif typ == b"iTXt" and body.startswith(b"XML:com.adobe.xmp\0"):
            note_xmp(body, rep)
        elif typ in (b"tEXt", b"zTXt") and body.startswith(b"Raw profile type exif"):
            rep["exif"] = True
            rep["notes"].append("EXIF stored in an old text chunk; GPS could not be checked")
        elif typ == b"caBX":
            rep["c2pa"] = True
        elif typ == b"acTL":
            frames = True
        elif typ == b"tRNS":
            trns = True
        elif typ == b"IEND":
            break
        p += 12 + ln
    rep["animated"] = frames
    if trns:
        rep["alpha"] = True
    if rep["bit_depth"] == 16:
        rep["notes"].append("16-bit PNG: large file; 8 bits is enough for the web")


# ---------- WebP ----------

def parse_webp(d: bytes, rep: dict) -> None:
    rep["format"] = "WebP"
    rep["alpha"] = False
    p = 12
    while p + 8 <= len(d):
        typ, ln = struct.unpack("<4sI", d[p:p + 8])
        body = d[p + 8:p + 8 + ln]
        if typ == b"VP8X" and len(body) >= 10:
            flags = body[0]
            rep["alpha"] = bool(flags & 0x10)
            rep["animated"] = bool(flags & 0x02)
            rep["width"] = 1 + int.from_bytes(body[4:7], "little")
            rep["height"] = 1 + int.from_bytes(body[7:10], "little")
        elif typ == b"VP8 " and len(body) >= 10 and rep["width"] is None:
            if body[3:6] != b"\x9d\x01\x2a":
                raise ValueError("bad VP8 start code")
            w, h = struct.unpack("<HH", body[6:10])
            rep["width"], rep["height"] = w & 0x3FFF, h & 0x3FFF
        elif typ == b"VP8L" and len(body) >= 5:
            if body[0] != 0x2F:
                raise ValueError("bad VP8L signature")
            bits = int.from_bytes(body[1:5], "little")
            if rep["width"] is None:
                rep["width"], rep["height"] = 1 + (bits & 0x3FFF), 1 + ((bits >> 14) & 0x3FFF)
            rep["alpha"] = rep["alpha"] or bool((bits >> 28) & 1)
        elif typ == b"ICCP":
            rep["icc"] = icc_name(body)
        elif typ == b"EXIF":
            parse_exif(body[6:] if body.startswith(b"Exif\0\0") else body, rep)
        elif typ == b"XMP ":
            note_xmp(body, rep)
        elif typ == b"ALPH":
            rep["alpha"] = True
        p += 8 + ln + (ln & 1)
    rep["colour"] = "RGB"
    rep["bit_depth"] = 8


# ---------- GIF ----------

def parse_gif(d: bytes, rep: dict) -> None:
    rep["format"] = "GIF"
    rep["width"], rep["height"] = struct.unpack("<HH", d[6:10])
    rep["colour"], rep["bit_depth"] = "palette", 8
    gce = [m.start() for m in re.finditer(b"\x21\xF9\x04", d)]
    rep["animated"] = len(gce) > 1                      # more than one graphic control block
    rep["alpha"] = any(i + 3 < len(d) and d[i + 3] & 1 for i in gce)   # transparency flag


# ---------- AVIF / HEIC (ISO base media), best effort ----------

def parse_heif(d: bytes, rep: dict, brand: bytes) -> None:
    rep["format"] = "AVIF" if brand in (b"avif", b"avis") else "HEIC"
    sizes = []
    for m in re.finditer(rb"ispe", d):
        q = m.end() + 4                               # skip version/flags
        if q + 8 <= len(d):
            sizes.append(struct.unpack(">II", d[q:q + 8]))
    if sizes:
        rep["width"], rep["height"] = max(sizes, key=lambda s: s[0] * s[1])
        if len(sizes) > 1:
            rep["notes"].append("several image items (tiles, thumbnail or depth map); largest shown")
    head = d
    if re.search(rb"infe.{4,12}Exif", head, re.S):
        rep["exif"] = True
        rep["notes"].append("EXIF item present; GPS is not checked for AVIF/HEIC: verify with exiftool")
    if b"application/rdf+xml" in head or b"<x:xmpmeta" in head:
        rep["xmp"] = True
    colr = head.find(b"colr")
    if colr >= 4 and head[colr + 4:colr + 8] in (b"prof", b"rICC"):
        (size,) = struct.unpack(">I", head[colr - 4:colr])
        rep["icc"] = icc_name(head[colr + 8:colr - 4 + size])
    if b"c2pa" in head:
        rep["c2pa"] = True
    if b"auxC" in head and b"alpha" in head:
        rep["alpha"] = True
    rep["notes"].append("AVIF/HEIC support is best effort")


# ---------- driver ----------

def inspect(path: str) -> dict:
    size = os.path.getsize(path)
    rep = new_report(path, size)
    if size > MAX_BYTES:
        raise ValueError(f"file is larger than {MAX_BYTES // 2**20} MB")
    with open(path, "rb") as fh:
        d = fh.read()
    try:
        parse(d, rep)
    except (struct.error, IndexError) as e:
        raise ValueError(f"damaged or cut-off file ({e})") from None
    if not rep["width"] or not rep["height"]:
        raise ValueError(f"{rep['format']} file without readable dimensions")
    finish(rep)
    return rep


def parse(d: bytes, rep: dict) -> None:
    if d[:3] == b"\xFF\xD8\xFF":
        parse_jpeg(d, rep)
    elif d[:8] == b"\x89PNG\r\n\x1a\n":
        parse_png(d, rep)
    elif d[:4] == b"RIFF" and d[8:12] == b"WEBP":
        parse_webp(d, rep)
    elif d[:6] in (b"GIF87a", b"GIF89a"):
        parse_gif(d, rep)
    elif d[4:8] == b"ftyp" and d[8:12] in (b"avif", b"avis", b"heic", b"heix", b"mif1", b"msf1", b"heis"):
        parse_heif(d, rep, d[8:12])
    else:
        raise ValueError("not a JPEG, PNG, WebP, GIF, AVIF or HEIC file")


def finish(rep: dict) -> None:
    o = rep["orientation"]
    swap = o in (5, 6, 7, 8)
    rep["display_width"] = rep["height"] if swap else rep["width"]
    rep["display_height"] = rep["width"] if swap else rep["height"]
    if o and o != 1:
        rep["notes"].append(f"Orientation {o} ({ORIENTATION_NAMES.get(o, 'invalid')}): run "
                            "magick -auto-orient before stripping metadata or the picture turns")
    if rep["gps"] or rep["xmp_gps"]:
        where = "EXIF" if rep["gps"] else "XMP"
        what = "coordinates" if (rep["gps_coordinates"] or rep["xmp_gps"]) else "a GPS block"
        rep["notes"].append(f"location: {what} in {where}; strip before sharing if the place is private")
    if rep["c2pa"]:
        rep["notes"].append("C2PA Content Credentials present; stripping metadata removes them")
    classify_icc(rep)


def fmt(rep: dict) -> str:
    dims = f"{rep['width']}x{rep['height']}"
    if (rep["display_width"], rep["display_height"]) != (rep["width"], rep["height"]):
        dims += f" (shown as {rep['display_width']}x{rep['display_height']})"
    meta = [k.upper() if k != "c2pa" else "C2PA" for k in ("exif", "xmp", "iptc", "c2pa") if rep[k]]
    lines = [f"{rep['file']}: {rep['format']} {dims}, {rep['bytes'] / 1024:.0f} KB",
             f"  colour {rep['colour'] or 'unknown'}, {rep['bit_depth'] or '?'}-bit, alpha {yn(rep['alpha'])}, "
             f"profile {rep['icc'] or 'none (assume sRGB)'}"]
    if rep["format"] == "JPEG":
        lines.append(f"  progressive {yn(rep['progressive'])}, chroma {rep['subsampling'] or 'n/a'}")
    coords = rep["gps_coordinates"] or rep["xmp_gps"]
    gps = "yes" if coords else ("block without coordinates" if rep["gps"] else "no")
    lines.append(f"  metadata: {', '.join(meta) or 'none'}; GPS {gps}"
                 + ("; animated" if rep["animated"] else ""))
    lines += [f"  - {n}" for n in rep["notes"]]
    return "\n".join(lines)


def yn(v) -> str:
    return "unknown" if v is None else ("yes" if v else "no")


# ---------- self-test with synthetic headers ----------

def _tiff(orientation: int | None, gps: bool) -> bytes:
    entries = []
    if orientation:
        entries.append(struct.pack("<HHI", 0x0112, 3, 1) + struct.pack("<H", orientation) + b"\0\0")
    gps_off = 8 + 2 + 12 * (len(entries) + (1 if gps else 0)) + 4
    if gps:
        entries.append(struct.pack("<HHII", 0x8825, 4, 1, gps_off))
    ifd = struct.pack("<H", len(entries)) + b"".join(entries) + b"\0\0\0\0"
    out = b"II*\0" + struct.pack("<I", 8) + ifd
    if gps:
        out += struct.pack("<H", 1) + struct.pack("<HHII", 0x0002, 5, 3, 0) + b"\0\0\0\0"
    return out


def _icc(desc: str) -> bytes:
    text = desc.encode("latin-1") + b"\0"
    tag = b"desc\0\0\0\0" + struct.pack(">I", len(text)) + text
    hdr = bytearray(128)
    hdr[16:20] = b"RGB "
    table = struct.pack(">I", 1) + struct.pack(">4sII", b"desc", 144, len(tag))
    return bytes(hdr) + table + tag


def _jpeg(w=1280, h=720, orientation=None, gps=False, icc=None, prog=False, sub=(2, 2), comps=3) -> bytes:
    seg = lambda m, body: b"\xFF" + bytes([m]) + struct.pack(">H", len(body) + 2) + body
    out = b"\xFF\xD8"
    if orientation or gps:
        out += seg(0xE1, b"Exif\0\0" + _tiff(orientation, gps))
    if icc:
        out += seg(0xE2, b"ICC_PROFILE\0\x01\x01" + _icc(icc))
    c = 0x11 if sub in ((2, 2), (1, 1), (2, 1)) else (sub[0] << 4) | sub[1]
    comp = bytes([1, (sub[0] << 4) | sub[1], 0, 2, c, 1, 3, c, 1, 4, c, 1][:3 * comps])
    out += seg(0xC2 if prog else 0xC0, bytes([8]) + struct.pack(">HH", h, w) + bytes([comps]) + comp)
    return out + b"\xFF\xDA\x00\x02" + b"\0" * 10 + b"\xFF\xD9"


def _png(w=100, h=50, ctype=6, depth=8, exif=None, icc=None) -> bytes:
    def chunk(t, body):
        return struct.pack(">I", len(body)) + t + body + struct.pack(">I", zlib.crc32(t + body))
    out = b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, depth, ctype, 0, 0, 0))
    if icc:
        out += chunk(b"iCCP", b"icc\0\0" + zlib.compress(_icc(icc)))
    if exif:
        out += chunk(b"eXIf", exif)
    return out + chunk(b"IDAT", zlib.compress(b"\0")) + chunk(b"IEND", b"")


def _webp_vp8x(w, h, flags=0x10, exif=None) -> bytes:
    body = b"VP8X" + struct.pack("<I", 10) + bytes([flags, 0, 0, 0]) + (w - 1).to_bytes(3, "little") + (h - 1).to_bytes(3, "little")
    if exif:
        body += b"EXIF" + struct.pack("<I", len(exif)) + exif + (b"\0" if len(exif) & 1 else b"")
    return b"RIFF" + struct.pack("<I", 4 + len(body)) + b"WEBP" + body


def self_test() -> None:
    import tempfile
    cases = []
    with tempfile.TemporaryDirectory() as tmp:
        def run(name, data):
            p = os.path.join(tmp, name)
            with open(p, "wb") as fh:
                fh.write(data)
            return inspect(p)

        r = run("a.jpg", _jpeg(4032, 3024, orientation=6, gps=True, icc="Display P3", prog=True))
        assert (r["width"], r["height"], r["display_width"], r["display_height"]) == (4032, 3024, 3024, 4032)
        assert r["gps"] and r["gps_coordinates"] and r["orientation"] == 6 and r["progressive"]
        assert r["icc"] == "Display P3" and r["subsampling"] == "4:2:0"
        assert any("wide-gamut" in n for n in r["notes"]) and any("auto-orient" in n for n in r["notes"])
        r = run("s.jpg", _jpeg(64, 64, sub=(1, 2)))       # all components 1x2 is 4:4:4
        assert r["subsampling"] == "4:4:4", r["subsampling"]
        r = run("b.jpg", _jpeg(1280, 720, icc="sRGB IEC61966-2.1", sub=(1, 1)))
        assert not r["gps"] and r["orientation"] is None and r["subsampling"] == "4:4:4" and not r["notes"]
        r = run("c.jpg", _jpeg(800, 600, comps=4))
        assert r["colour"] == "CMYK" and any("CMYK" in n for n in r["notes"])
        r = run("d.png", _png(1200, 630, exif=_tiff(None, True), icc="Adobe RGB (1998)"))
        assert r["format"] == "PNG" and r["alpha"] and r["gps"] and r["icc"] == "Adobe RGB (1998)"
        r = run("e.png", _png(64, 64, ctype=2, depth=16))
        assert not r["alpha"] and any("16-bit" in n for n in r["notes"])
        r = run("f.webp", _webp_vp8x(1080, 1350, exif=b"Exif\0\0" + _tiff(3, False)))
        assert (r["width"], r["height"], r["alpha"], r["orientation"]) == (1080, 1350, True, 3)
        assert (r["display_width"], r["display_height"]) == (1080, 1350)
        vp8l_bits = (1279) | (719 << 14)
        r = run("g.webp", b"RIFF" + struct.pack("<I", 4 + 8 + 6) + b"WEBP" + b"VP8L" + struct.pack("<I", 5)
                + b"\x2f" + vp8l_bits.to_bytes(4, "little") + b"\0")
        assert (r["width"], r["height"], r["alpha"]) == (1280, 720, False)
        r = run("h.gif", b"GIF89a" + struct.pack("<HH", 320, 240) + b"\0" * 20)
        assert (r["format"], r["width"], r["height"]) == ("GIF", 320, 240)
        r = run("i.avif", struct.pack(">I", 24) + b"ftypavif" + b"\0" * 12 + b"....ispe\0\0\0\0" + struct.pack(">II", 1920, 1080))
        assert (r["format"], r["width"], r["height"]) == ("AVIF", 1920, 1080)
        for bad in (b"hello", b"\xFF\xD8\xFF\xE1\x00", _jpeg()[:15], _png()[:20], b"GIF89a\x40\x00",
                    b"GIF89a\x40\x00\x00\x00" + b"\0" * 8):
            try:
                run("bad.bin", bad)
            except (ValueError, struct.error, IndexError):
                cases.append(1)
            else:
                raise AssertionError("damaged file accepted")
        assert json.dumps(r)
    print("self-test passed")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("files", nargs="*")
    ap.add_argument("--json", action="store_true", help="print JSON instead of text")
    ap.add_argument("--self-test", action="store_true")
    a = ap.parse_args(argv)
    if a.self_test:
        self_test()
        return 0
    if not a.files:
        ap.error("give at least one image file")
    out, failed = [], False
    for f in a.files:
        try:
            out.append(inspect(f))
        except (OSError, ValueError, struct.error, IndexError) as e:
            failed = True
            out.append({"file": f, "error": str(e)})
    if a.json:
        print(json.dumps(out if len(out) > 1 else out[0], indent=2))
    else:
        for r in out:
            print(f"{r['file']}: error: {r['error']}" if "error" in r else fmt(r))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
