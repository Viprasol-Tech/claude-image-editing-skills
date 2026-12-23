#!/usr/bin/env python3
"""Run the ImageMagick recipes from the skills on generated images and check the results.

Needs `magick` (ImageMagick 7) and `exiftool` on PATH. Without them the test is skipped,
unless REQUIRE_TOOLS=1 is set (CI sets it). Part of claude-image-editing-skills by Viprasol Tech.
"""
from __future__ import annotations

import hashlib
import os
import shlex
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1] / "plugins" / "image-studio" / "skills"
sys.path.insert(0, str(ROOT / "image-inspect" / "scripts"))
sys.path.insert(0, str(ROOT / "platform-exports" / "scripts"))
import img_inspect  # noqa: E402
import img_platform  # noqa: E402

MAGICK = shutil.which("magick")
EXIFTOOL = shutil.which("exiftool")


def sh(cmd: str, cwd: Path) -> None:
    r = subprocess.run(cmd, shell=True, cwd=cwd, capture_output=True, text=True, executable=shutil.which("bash"))
    if r.returncode:
        raise AssertionError(f"command failed: {cmd}\n{r.stdout}{r.stderr}")


def info(p: Path) -> dict:
    return img_inspect.inspect(str(p))


def digest(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def main() -> int:
    if not (MAGICK and EXIFTOOL):
        if os.environ.get("REQUIRE_TOOLS") == "1":
            print("magick and exiftool are required")
            return 1
        print("skipped: magick or exiftool not found")
        return 0
    with tempfile.TemporaryDirectory() as tmp:
        d = Path(tmp)
        # A 4032x3024 "phone photo" stored on its side (Orientation 6) with GPS coordinates.
        # ImageMagick writes Orientation only into an existing EXIF block, so exiftool sets it with the GPS.
        sh("magick -size 4032x3024 gradient:red-blue phone.jpg", d)
        sh("exiftool -q -overwrite_original -Orientation#=6 -GPSLatitude=48.8584 -GPSLatitudeRef=N "
           "-GPSLongitude=2.2945 -GPSLongitudeRef=E phone.jpg", d)
        r = info(d / "phone.jpg")
        assert r["orientation"] == 6 and r["gps"] and r["gps_coordinates"], r
        assert (r["display_width"], r["display_height"]) == (3024, 4032)
        original = digest(d / "phone.jpg")

        # metadata-privacy: bake rotation, then strip.
        sh("magick phone.jpg -auto-orient -strip clean.jpg", d)
        r = info(d / "clean.jpg")
        assert not r["gps"] and not r["exif"] and r["orientation"] is None, r
        assert (r["width"], r["height"]) == (3024, 4032), "rotation lost"
        # exiftool route keeps pixels, removes GPS only
        shutil.copy(d / "phone.jpg", d / "gpsfree.jpg")
        sh("exiftool -q -overwrite_original -gps:all= -xmp:geotag= gpsfree.jpg", d)
        r = info(d / "gpsfree.jpg")
        assert not r["gps"] and r["orientation"] == 6, r

        # colour-management: Adobe RGB -> sRGB with real ICC files (colord-data), then the exiftool keep-profile route
        icc = Path("/usr/share/color/icc/colord")
        sh(f"magick -size 600x400 gradient:green-red -profile {icc / 'AdobeRGB1998.icc'} adobe.jpg", d)
        assert "adobe" in (info(d / "adobe.jpg")["icc"] or "").lower(), info(d / "adobe.jpg")
        sh(f"magick adobe.jpg -auto-orient -profile {icc / 'sRGB.icc'} srgb.jpg", d)
        assert "srgb" in (info(d / "srgb.jpg")["icc"] or "").lower(), info(d / "srgb.jpg")
        shutil.copy(d / "phone.jpg", d / "keep.jpg")
        sh(f"exiftool -q -overwrite_original -icc_profile'<='{icc / 'AdobeRGB1998.icc'} keep.jpg", d)
        sh("exiftool -q -all= --icc_profile:all -tagsfromfile @ -orientation -o kept.jpg keep.jpg", d)
        r = info(d / "kept.jpg")
        assert not r["gps"] and r["orientation"] == 6 and "adobe" in (r["icc"] or "").lower(), r

        # resize-crop geometry
        sh("magick phone.jpg -auto-orient -resize 1080x1080 fit.jpg", d)
        r = info(d / "fit.jpg")
        assert max(r["width"], r["height"]) == 1080 and (r["width"], r["height"]) == (810, 1080), r
        sh("magick fit.jpg -resize '2000x2000>' noenlarge.jpg", d)
        assert (info(d / "noenlarge.jpg")["width"], info(d / "noenlarge.jpg")["height"]) == (810, 1080)
        sh("magick phone.jpg -auto-orient -resize '1280x720^' -gravity center -extent 1280x720 fill.jpg", d)
        assert (info(d / "fill.jpg")["width"], info(d / "fill.jpg")["height"]) == (1280, 720)
        sh("magick phone.jpg -auto-orient -resize 1280x720 -background white -gravity center -extent 1280x720 pad.jpg", d)
        assert (info(d / "pad.jpg")["width"], info(d / "pad.jpg")["height"]) == (1280, 720)
        sh("magick phone.jpg -auto-orient -resize 800x800^ -gravity center -extent 800x800 -alpha set "
           "\\( -size 800x800 xc:none -fill white -draw 'circle 400,400 400,0' \\) -compose DstIn -composite avatar.png", d)
        r = info(d / "avatar.png")
        assert (r["width"], r["height"], r["alpha"]) == (800, 800, True), r
        sh("magick -size 1200x300 xc:white -fill black -draw 'rectangle 50,50 1150,250' logo.png", d)
        sh("magick fill.jpg -auto-orient \\( logo.png -resize 400x -alpha set -channel A -evaluate multiply 0.7 +channel \\) "
           "-gravity southeast -geometry +40+40 -composite marked.jpg", d)
        assert info(d / "marked.jpg")["width"] == 1280
        sh("magick montage fit.jpg fill.jpg pad.jpg -auto-orient -thumbnail 300x300 -geometry +6+6 -tile 6x sheet.jpg", d)
        assert info(d / "sheet.jpg")["width"] > 900

        # batch into a new folder, originals untouched
        (d / "batch").mkdir()
        for i in range(3):
            shutil.copy(d / "phone.jpg", d / "batch" / f"p{i}.jpg")
        sh("mkdir -p web && for f in *.jpg; do magick \"$f\" -auto-orient -resize '2048x2048>' -strip -quality 82 \"web/$f\"; done",
           d / "batch")
        for i in range(3):
            assert digest(d / "batch" / f"p{i}.jpg") == original
            r = info(d / "batch" / "web" / f"p{i}.jpg")
            assert max(r["width"], r["height"]) == 2048 and not r["gps"], r

        # metadata-privacy folder loop: upper-case camera names must not be skipped
        (d / "cam").mkdir()
        for n in ("IMG_0001.JPG", "IMG_0002.jpeg", "shot.PNG"):
            sh(f"magick phone.jpg {n}" if not n.endswith("PNG") else f"magick phone.jpg -resize 400x {n}", d)
            shutil.move(str(d / n), str(d / "cam" / n))
        sh("exiftool -q -overwrite_original -GPSLatitude=1 -GPSLatitudeRef=N -GPSLongitude=1 -GPSLongitudeRef=E shot.PNG", d / "cam")
        sh("shopt -s nullglob nocaseglob; mkdir -p clean; n=0; for f in *.jpg *.jpeg *.png; do "
           "magick \"$f\" -auto-orient -strip \"clean/$f\" && n=$((n+1)); done; echo \"$n files cleaned\"", d / "cam")
        for n in ("IMG_0001.JPG", "IMG_0002.jpeg", "shot.PNG"):
            r = info(d / "cam" / "clean" / n)
            assert not r["gps"] and not r["exif"], (n, r)

        # resize-crop: mogrify -path leaves the originals alone
        sh("mkdir -p m && magick mogrify -path m -auto-orient -resize '1000x1000>' cam/IMG_0001.JPG", d)
        assert max(info(d / "m" / "IMG_0001.JPG")["width"], info(d / "m" / "IMG_0001.JPG")["height"]) == 1000

        # product-photos: white square for Amazon, floodfill cut-out
        sh("magick -size 1600x1200 xc:white -fill navy -draw 'rectangle 500,300 1100,900' item.jpg", d)
        sh("magick item.jpg -auto-orient -fuzz 8% -trim +repage -resize 1700x1700 -background white -gravity center "
           "-extent 2000x2000 -strip -quality 90 item-amazon.jpg", d)
        r = info(d / "item-amazon.jpg")
        assert (r["width"], r["height"]) == (2000, 2000), r
        assert not [m for lvl, m in img_platform.check(r, "amazon-main") if lvl == "FAIL"]
        sh("magick item.jpg -alpha set -fuzz 10% -fill none -draw 'color 0,0 floodfill' item-cut.png", d)
        assert info(d / "item-cut.png")["alpha"]

        # formats-compression: transparency to JPEG, fewer colours, no alpha for Google Play
        sh("magick logo.png -background white -flatten logo.jpg", d)
        assert info(d / "logo.jpg")["format"] == "JPEG"
        sh("magick avatar.png -background white -alpha remove -alpha off noalpha.png", d)
        assert not info(d / "noalpha.png")["alpha"]
        sh("magick fill.jpg -colors 256 few.png", d)
        assert info(d / "few.png")["format"] == "PNG"
        cmd = img_platform.plan(info(d / "avatar.png"), "youtube-thumbnail", "fill", "center", 90)
        sh(cmd, d)
        r = info(d / "avatar-youtube-thumbnail.jpg")
        assert not r["alpha"] and r["subsampling"] == "4:4:4", r

        # formats-compression: target file size and chroma
        sh("magick phone.jpg -auto-orient -resize 1280x720^ -gravity center -extent 1280x720 "
           "+noise Gaussian -strip -define jpeg:extent=300KB small.jpg", d)
        assert (d / "small.jpg").stat().st_size <= 300 * 1024, (d / "small.jpg").stat().st_size
        sh("magick fill.jpg fill.png", d)                      # the quality-90 rule applies to non-JPEG sources
        sh("magick fill.png -quality 90 q90.jpg", d)
        assert info(d / "q90.jpg")["subsampling"] == "4:4:4", info(d / "q90.jpg")
        sh("magick fill.png -quality 89 q89.jpg", d)
        assert info(d / "q89.jpg")["subsampling"] == "4:2:0", info(d / "q89.jpg")
        sh("magick fill.png -quality 80 -sampling-factor 4:4:4 thumb.jpg", d)   # the skill's explicit recipe
        assert info(d / "thumb.jpg")["subsampling"] == "4:4:4"
        sh("magick fill.jpg -sampling-factor 4:4:4 -quality 90 text.jpg", d)
        assert info(d / "text.jpg")["subsampling"] == "4:4:4"
        sh("magick fill.jpg -interlace JPEG prog.jpg", d)
        assert info(d / "prog.jpg")["progressive"]
        sh("magick fill.jpg -quality 80 fill.webp", d)
        assert info(d / "fill.webp")["format"] == "WebP"

        # platform-exports: every planned command must run and its output must pass `check`.
        for target in img_platform.SPECS:
            cmd = img_platform.plan(info(d / "phone.jpg"), target, "fill", "center", 85)
            sh(cmd, d)
            out = Path(shlex.split(cmd)[-1])
            out = out if out.is_absolute() else d / out
            problems = img_platform.check(info(out), target)
            fails = [m for lvl, m in problems if lvl == "FAIL"]
            assert not fails, (target, fails)
            assert digest(d / "phone.jpg") == original, "plan overwrote the original"
    print("recipes passed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
