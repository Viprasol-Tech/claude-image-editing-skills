#!/usr/bin/env python3
"""Check an image against a platform's documented size and file limits, and plan the ImageMagick command.
Part of claude-image-editing-skills by Viprasol Tech Private Limited.

  python img_platform.py list
  python img_platform.py check thumb.jpg --for youtube-thumbnail
  python img_platform.py plan photo.jpg --for instagram-portrait --mode fill --gravity north
  python img_platform.py plan thumb.png --for youtube-thumbnail --text --shell powershell
  python img_platform.py --self-test

`check` reads the file headers with img_inspect.py (standard library only) and compares them with the
target: pixel size, aspect ratio, file size, format, colour profile, location data and rotation tags.
`plan` prints one `magick` (ImageMagick 7) command that writes a compliant file next to the original, never
over it. Quoting is for bash, zsh and Git Bash by default; `--shell powershell` quotes for PowerShell.
Nothing is run, written or sent by this script.
Exit codes: 0 fits, 1 does not fit (or file unreadable), 2 usage error.
"""
from __future__ import annotations

import argparse
import os
import shlex
import struct
import sys
from fractions import Fraction

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "image-inspect", "scripts"))
import img_inspect  # noqa: E402

MB = 1024 * 1024
J, P, W, G = "JPEG", "PNG", "WebP", "GIF"
YT = "support.google.com/youtube/answer/72431"
IG = "developers.facebook.com/docs/instagram-platform/instagram-graph-api/reference/ig-user/media"
LI = "linkedin.com/help/linkedin/answer/a563309"


def spec(label, w, h, src, *, formats=(J, P), max_bytes=None, min_w=None, min_h=None, max_side=None,
         ok_from=None, tol=0.02, note=""):
    """w x h: recommended export. min_w/min_h: documented minimums (FAIL below them). max_side: documented
    maximum for the longest side. ok_from: smallest long side the platform itself calls fine (no 'soft' warning
    above it). tol: aspect tolerance; None means any ratio is allowed."""
    return dict(label=label, w=w, h=h, src=src, formats=formats, max_bytes=max_bytes, min_w=min_w, min_h=min_h,
                max_side=max_side, ok_from=ok_from or max(w, h), tol=tol, note=note)


# Facts checked 2026-12-23; sources and OFFICIAL/UNOFFICIAL status in ../reference.md.
SPECS = {
    "youtube-thumbnail": spec("YouTube video thumbnail", 3840, 2160, YT, max_bytes=50 * MB, min_w=640, ok_from=1280,
                              note="YouTube recommends 3840x2160; 1280x720 still works"),
    "youtube-shorts-thumbnail": spec("YouTube Shorts thumbnail", 2160, 3840, YT, max_bytes=50 * MB, min_h=640, ok_from=1280,
                                     note="custom Shorts thumbnails rolled out from July 2026"),
    "youtube-banner": spec("YouTube channel banner", 2560, 1440, "support.google.com/youtube/answer/10456525",
                           max_bytes=6 * MB, min_w=2048, min_h=1152,
                           note="keep text and logos inside the central 1235x338; formats not documented, JPEG or PNG is safe"),
    "instagram-square": spec("Instagram feed square", 1080, 1080, IG, formats=(J,), max_bytes=8 * MB, min_w=320, tol=0.01,
                             note="8 MB JPEG is the publishing API limit; the app also takes PNG"),
    "instagram-portrait": spec("Instagram feed portrait 4:5", 1080, 1350, IG, formats=(J,), max_bytes=8 * MB, min_w=320,
                               tol=0.01, note="the tallest ratio the feed shows uncropped"),
    "instagram-landscape": spec("Instagram feed landscape 1.91:1", 1080, 566, IG, formats=(J,), max_bytes=8 * MB,
                                min_w=320, tol=0.01),
    "instagram-story": spec("Instagram Story", 1080, 1920, IG, formats=(J,), max_bytes=8 * MB, min_w=320, tol=0.01,
                            note="9:16 is official; 1080x1920 is the common size (unofficial)"),
    "instagram-grid-3x4": spec("Instagram profile grid 3:4", 1080, 1440, "buffer.com/resources/instagram-grid (unofficial)",
                               formats=(J,), max_bytes=8 * MB, min_w=320, tol=0.01,
                               note="UNOFFICIAL: the 2025 grid crop is reported by third parties only; the API rejects 3:4"),
    "tiktok-photo": spec("TikTok photo post", 1080, 1920, "developers.tiktok.com/doc/content-posting-api-media-requirements",
                         formats=(J, W), max_bytes=20 * MB, tol=0.01,
                         note="TikTok takes WebP or JPEG, not PNG; 1080x1920 is unofficial"),
    "x-card": spec("X summary_large_image card", 1200, 600, "developer.x.com/cards/markup", formats=(J, P, W, G),
                   max_bytes=5 * MB, min_w=300, min_h=157, max_side=4096, note="GIF shows its first frame only; no SVG"),
    "x-header": spec("X header", 1500, 500, "help.x.com", formats=(J, P, G)),
    "x-profile": spec("X profile photo", 400, 400, "help.x.com", formats=(J, P, G), max_bytes=2 * MB, tol=0.01),
    "linkedin-post": spec("LinkedIn post or link image", 1200, 627, LI, max_bytes=3 * MB, min_w=201),
    "linkedin-company-cover": spec("LinkedIn Page cover", 1512, 256, LI, max_bytes=3 * MB, min_w=1512, note="edges may be trimmed"),
    "linkedin-background": spec("LinkedIn profile background", 1584, 396, "linkedin.com/help/linkedin", max_bytes=8 * MB,
                                note="phones crop to the centre"),
    "facebook-profile": spec("Facebook profile picture", 320, 320, "facebook.com/help/125379114252045", tol=0.01,
                             note="shown as a circle at 176-196 px; formats not documented, JPEG or PNG is safe"),
    "og-image": spec("Open Graph link preview (og:image)", 1200, 630, "developers.facebook.com/docs/sharing/webmasters/images",
                     max_bytes=8 * MB, min_w=600, min_h=315,
                     note="600x315 is the minimum for the large preview; JPEG or PNG is the safe choice"),
    "pinterest-pin": spec("Pinterest pin", 1000, 1500, "help.pinterest.com/business/article/pinterest-product-specs",
                          max_bytes=20 * MB, note="taller than 2:3 may be cut off"),
    "shopify-product": spec("Shopify product image", 2048, 2048, "help.shopify.com/en/manual/products/product-media/product-media-types",
                            formats=(J, P, W, G), max_bytes=20 * MB, max_side=5000, tol=None,
                            note="any ratio, but keep one ratio per store; at most 5000x5000 (25 megapixels)"),
    "amazon-main": spec("Amazon main product image", 2000, 2000, "sellercentral.amazon.com/gp/help/external/G9FUUH87RBNXGKB7",
                        max_side=10000, ok_from=1000, tol=None,
                        note="1000 px on the longest side enables zoom; pure white (255,255,255) background; product fills about 85%"),
}

GRAVITIES = ("center", "north", "south", "east", "west", "northeast", "northwest", "southeast", "southwest")


def ratio_text(w: int, h: int) -> str:
    f = Fraction(w, h)
    return f"{f.numerator}:{f.denominator}"


def is_srgb(rep: dict) -> bool:
    icc = (rep["icc"] or "").lower()
    return not icc or "srgb" in icc or "iec61966" in icc


def check(rep: dict, target: str) -> list[tuple[str, str]]:
    """Return (level, message) pairs; level is FAIL or WARN."""
    s = SPECS[target]
    w, h, label = s["w"], s["h"], s["label"]
    out = []
    dw, dh = rep["display_width"], rep["display_height"]
    long_side = max(dw, dh)
    if s["tol"] is not None and abs(dw / dh - w / h) > s["tol"] * (w / h):
        out.append(("FAIL", f"aspect {ratio_text(dw, dh)} ({dw}x{dh}); {label} needs {ratio_text(w, h)}"))
    small = False
    if s["min_w"] and dw < s["min_w"]:
        out.append(("FAIL", f"{dw} px wide; the documented minimum width is {s['min_w']} px"))
        small = True
    if s["min_h"] and dh < s["min_h"]:
        out.append(("FAIL", f"{dh} px high; the documented minimum height is {s['min_h']} px"))
        small = True
    if s["max_side"] and long_side > s["max_side"]:
        out.append(("FAIL", f"{dw}x{dh}; the documented maximum is {s['max_side']} px on the longest side"))
    if not small and long_side < s["ok_from"]:
        if s["tol"] is None:
            out.append(("WARN", f"longest side {long_side} px; {label} recommends at least {s['ok_from']} px"))
        else:
            out.append(("WARN", f"{dw}x{dh} is smaller than the recommended {w}x{h}; it may look soft"))
    elif not s["max_side"] and long_side > 2 * max(w, h):
        out.append(("WARN", f"{dw}x{dh} is much larger than {w}x{h}; the platform will downscale it"))
    if s["max_bytes"] and rep["bytes"] > s["max_bytes"]:
        out.append(("FAIL", f"{rep['bytes'] / MB:.2f} MB; the limit is {s['max_bytes'] / MB:g} MB"))
    if s["formats"] and rep["format"] not in s["formats"]:
        out.append(("FAIL", f"{rep['format']} is not in the documented formats; use {' or '.join(s['formats'])}"))
    if rep["gps_coordinates"] or rep["xmp_gps"]:
        out.append(("WARN", "contains GPS coordinates; strip them unless you mean to share the place"))
    if rep["orientation"] and rep["orientation"] != 1:
        out.append(("WARN", f"EXIF Orientation {rep['orientation']}: bake the rotation in with -auto-orient"))
    if rep["colour"] == "CMYK":
        out.append(("FAIL", "CMYK: convert to sRGB"))
    for n in rep["notes"]:
        if "wide-gamut" in n or "print profile" in n:
            out.append(("WARN", n))
    return out


def quote(a: str, shell: str) -> str:
    if shell == "powershell":
        return a if a and all(c.isalnum() or c in "._-/\\:" for c in a) else "'" + a.replace("'", "''") + "'"
    return shlex.quote(a)


def safe_path(p: str) -> str:
    """A path that magick cannot mistake for an option."""
    return p if not p.startswith("-") else os.path.join(".", p)


def target_size(rep: dict, s: dict) -> tuple[int, int]:
    """Recommended size, or smaller when the source is smaller and the platform calls a smaller size fine
    (YouTube: 1280x720 works, 3840x2160 recommended). Never enlarge beyond what the platform needs."""
    w, h = s["w"], s["h"]
    long_src, long_t = max(rep["display_width"], rep["display_height"]), max(w, h)
    if s["tol"] is None or s["ok_from"] >= long_t or long_src >= long_t:
        return w, h
    f = max(s["ok_from"], long_src) / long_t
    return round(w * f), round(h * f)


def plan(rep: dict, target: str, mode: str, gravity: str, quality: int, shell: str = "posix") -> str:
    s = SPECS[target]
    w, h = target_size(rep, s)
    src = rep["file"]
    stem, _ext = os.path.splitext(src)
    fmt = s["formats"][0]
    out_ext = {J: ".jpg", P: ".png", W: ".webp", G: ".gif"}[fmt]
    dst = f"{stem}-{target}{out_ext}"
    if os.path.abspath(dst) == os.path.abspath(src):
        dst = f"{stem}-{target}-new{out_ext}"
    args = ["magick", safe_path(src), "-auto-orient"]
    if mode == "fill":       # cover the box, crop the overflow
        args += ["-resize", f"{w}x{h}^", "-gravity", gravity, "-extent", f"{w}x{h}"]
    elif mode == "fit":      # fit inside the box, keep the whole picture, never enlarge
        args += ["-resize", f"{w}x{h}>"]
    else:                    # pad: fit, then add bars to reach the exact size
        args += ["-resize", f"{w}x{h}", "-background", "white", "-gravity", "center", "-extent", f"{w}x{h}"]
    if not is_srgb(rep):
        args += ["-profile", "sRGB.icc"]            # real profile conversion (P3, Adobe RGB, CMYK with a profile)
    elif rep["colour"] == "CMYK":
        args += ["-colorspace", "sRGB"]             # no source profile: rough conversion only
    if rep["alpha"] and out_ext == ".jpg":
        args += ["-background", "white", "-alpha", "remove", "-alpha", "off"]   # JPEG has no transparency
    args.append("-strip")
    if out_ext == ".jpg":
        args += ["-quality", str(quality)]
        # 4:4:4 keeps full colour detail for text; set it explicitly, because jpeg:extent's trial encodes
        # do not apply ImageMagick's own "quality 90+ means 4:4:4" rule
        args += ["-sampling-factor", "4:4:4" if quality >= 90 else "4:2:0"]
        args += ["-interlace", "JPEG"]
        if s["max_bytes"]:
            args += ["-define", f"jpeg:extent={int(s['max_bytes'] * 0.95 / 1024)}KB"]
    elif out_ext == ".webp":
        args += ["-quality", str(quality)]
    elif out_ext == ".png":
        args += ["-define", "png:compression-level=9"]
    args.append(safe_path(dst))
    return " ".join(quote(a, shell) for a in args)


def plan_notes(rep: dict, target: str, mode: str) -> list[str]:
    """Things the user must know before running the planned command."""
    s = SPECS[target]
    w, h = target_size(rep, s)
    notes = []
    if (w, h) != (s["w"], s["h"]):
        notes.append(f"exporting {w}x{h}, not the recommended {s['w']}x{s['h']}: the source is smaller and "
                     f"{s['label']} accepts this size")
    if not is_srgb(rep):
        notes.append(f"the file is in '{rep['icc']}': the command converts it with an sRGB ICC file named "
                     "sRGB.icc in the current folder; copy one there or give its full path (see colour-management)")
    elif rep["colour"] == "CMYK":
        notes.append("CMYK without a profile: colours will only be roughly right; ask for the print profile")
    if rep["alpha"] and s["formats"][0] == J:
        notes.append("the image has transparency and the target is JPEG: transparent areas become white")
    dw, dh = rep["display_width"], rep["display_height"]
    grow = max(w / dw, h / dh) if mode == "fill" else min(w / dw, h / dh)
    if grow > 1.0001 and mode != "fit":
        notes.append(f"the image is enlarged {grow:.1f}x to reach {w}x{h}; that adds no detail")
    return notes


def self_test() -> None:
    global SPECS
    saved = SPECS
    SPECS = dict(saved, t=spec("Test 16:9", 1280, 720, "x", max_bytes=2 * MB, min_w=640, tol=0.01))
    unq = lambda s: s.replace('"', "").replace("'", "")
    base = img_inspect.new_report("a.jpg", 300_000)
    base.update(format="JPEG", width=1280, height=720, display_width=1280, display_height=720, colour="YCbCr", alpha=False)
    assert check(base, "t") == []
    r = dict(base, display_width=1080, display_height=1350, bytes=3 * MB, format="WebP", gps=True,
             gps_coordinates=True, orientation=6)
    msgs = " | ".join(m for _, m in check(r, "t"))
    assert "aspect" in msgs and "3.00 MB" in msgs and "WebP is not in" in msgs and "GPS" in msgs and "Orientation 6" in msgs
    assert not any("GPS" in m for _, m in check(dict(base, gps=True), "t")), "GPS block without coordinates"
    r = dict(base, display_width=600, display_height=338)
    assert any(l == "FAIL" and "minimum width" in m for l, m in check(r, "t"))
    cmd = unq(plan(base, "t", "fill", "north", 85))
    assert "-resize 1280x720^" in cmd and "-extent 1280x720" in cmd and "-gravity north" in cmd
    assert cmd.index("-auto-orient") < cmd.index("-strip") and "jpeg:extent=1945KB" in cmd and cmd.endswith("a-t.jpg")
    assert "-sampling-factor 4:2:0" in cmd and "-sampling-factor 4:4:4" in plan(base, "t", "fill", "north", 90)
    assert "1280x720>" in unq(plan(base, "t", "fit", "center", 85))
    assert "-profile" not in cmd and "-colorspace" not in cmd and plan_notes(base, "t", "fill") == []
    p3 = dict(base, icc="Display P3")
    assert "-profile sRGB.icc -strip" in unq(plan(p3, "t", "fill", "center", 85)) and "sRGB.icc" in plan_notes(p3, "t", "fill")[0]
    alpha = dict(base, file="logo.png", format="PNG", alpha=True)
    assert "-alpha remove -alpha off -strip" in plan(alpha, "youtube-thumbnail", "fill", "center", 85)
    small = dict(base, display_width=640, display_height=360)
    assert "enlarged 2.0x" in plan_notes(small, "t", "fill")[0] and plan_notes(small, "t", "fit") == []
    # quoting: odd file names stay one argument in both shells
    odd = dict(base, file="Mum's a,b;c $x.jpg")
    assert shlex.split(plan(odd, "t", "fill", "center", 85))[1] == "Mum's a,b;c $x.jpg"
    ps = plan(odd, "t", "fill", "center", 85, "powershell")
    assert "'Mum''s a,b;c $x.jpg'" in ps and "'1280x720^'" in ps
    assert plan(dict(base, file="-x.jpg"), "t", "fill", "center", 85).split()[1] in ("./-x.jpg", ".\\\\-x.jpg", "'.\\-x.jpg'")
    # portrait minimum is height; longest-side rules for any-ratio targets
    sh = dict(base, display_width=338, display_height=600)
    assert any("minimum height is 640" in m for _, m in check(sh, "youtube-shorts-thumbnail"))
    assert not [m for l, m in check(dict(base, display_width=800, display_height=1200, bytes=MB), "amazon-main") if l == "FAIL"]
    assert any(l == "WARN" and "1000" in m for l, m in check(dict(base, display_width=900, display_height=600), "amazon-main"))
    assert any(l == "FAIL" and "10000" in m for l, m in check(dict(base, display_width=12000, display_height=12000), "amazon-main"))
    assert any(l == "FAIL" and "5000" in m for l, m in check(dict(base, display_width=6000, display_height=6000), "shopify-product"))
    assert not check(dict(base, display_width=1280, display_height=720), "youtube-thumbnail"), "1280x720 thumbnail is fine"
    assert ".jpg" in plan(dict(base, file="a.avif", format="AVIF"), "og-image", "fill", "center", 85)
    yt = lambda dw, dh: unq(plan(dict(base, display_width=dw, display_height=dh), "youtube-thumbnail", "fill", "center", 85))
    assert "-extent 1280x720" in yt(640, 360) and "-extent 1920x1080" in yt(1920, 1080) and "-extent 3840x2160" in yt(4000, 3000)
    assert "-extent 1080x1350" in unq(plan(dict(base, display_width=500, display_height=600), "instagram-portrait", "fill", "center", 85))
    SPECS = saved
    for k, v in SPECS.items():
        assert v["w"] > 0 and v["h"] > 0 and v["src"] and v["formats"], k
    print("self-test passed")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--self-test", action="store_true")
    sub = ap.add_subparsers(dest="cmd")
    sub.add_parser("list", help="show every target")
    for name in ("check", "plan"):
        p = sub.add_parser(name)
        p.add_argument("file")
        p.add_argument("--for", dest="target", required=True, help="target id from `list`")
        if name == "plan":
            p.add_argument("--mode", choices=("fill", "fit", "pad"), default="fill",
                           help="fill: crop to the exact size (default); fit: keep everything; pad: add bars")
            p.add_argument("--gravity", choices=GRAVITIES, default="center", help="which part to keep when cropping")
            p.add_argument("--quality", type=int, default=85)
            p.add_argument("--text", action="store_true", help="image has text: JPEG quality 90+ (full colour detail)")
            p.add_argument("--shell", choices=("posix", "powershell"), default="posix",
                           help="quote for bash/zsh/Git Bash (default) or PowerShell")
    a = ap.parse_args(argv)
    if a.self_test:
        self_test()
        return 0
    if a.cmd == "list":
        for k, s in SPECS.items():
            size = f"{s['max_bytes'] / MB:g} MB" if s["max_bytes"] else "no documented size limit"
            print(f"{k:28} {s['label']}: {s['w']}x{s['h']} ({ratio_text(s['w'], s['h'])}), {size}, "
                  f"{'/'.join(s['formats'])}" + (f". {s['note']}" if s["note"] else ""))
        return 0
    if a.cmd not in ("check", "plan"):
        ap.print_help()
        return 2
    if a.target not in SPECS:
        print(f"unknown target '{a.target}'; run `list`", file=sys.stderr)
        return 2
    try:
        rep = img_inspect.inspect(a.file)
    except (OSError, ValueError, struct.error, IndexError) as e:
        print(f"{a.file}: error: {e}", file=sys.stderr)
        return 1
    if a.cmd == "plan":
        if not 1 <= a.quality <= 100:
            print("--quality must be 1-100", file=sys.stderr)
            return 2
        quality = max(a.quality, 90) if a.text else a.quality
        for n in plan_notes(rep, a.target, a.mode):
            print(f"# note: {n}")
        print(plan(rep, a.target, a.mode, a.gravity, quality, a.shell))
        return 0
    problems = check(rep, a.target)
    print(f"{a.file}: {rep['format']} {rep['display_width']}x{rep['display_height']}, "
          f"{rep['bytes'] / MB:.2f} MB -> {SPECS[a.target]['label']}")
    for level, msg in problems:
        print(f"  {level}: {msg}")
    fails = any(l == "FAIL" for l, _ in problems)
    print("  does not fit" if fails else "  fits")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
