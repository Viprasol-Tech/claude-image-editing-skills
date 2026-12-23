---
name: resize-crop
description: "Resize, crop and batch-process images correctly with ImageMagick 7 (magick) on the user's own computer - the geometry flags (fit inside, fill and crop with ^ plus -gravity and -extent, exact size with !, shrink only with >), crop-to-fill for a fixed aspect ratio without stretching faces, padding with bars, square and circle avatars, contact sheets, watermarks, and batch jobs that write to a new folder and never overwrite originals. Covers the Windows convert.exe name clash, -auto-orient before any edit, resampling filters and why upscaling adds no detail, and safe handling of untrusted files (policy.xml limits). Use when someone wants to resize, crop, make thumbnails, square or round images, batch-convert a folder, add a watermark or logo, or asks why an image looks stretched, blurry or sideways after resizing."
allowed-tools: Bash(python ${CLAUDE_SKILL_DIR}/../image-inspect/scripts/img_inspect.py *) Bash(python ${CLAUDE_SKILL_DIR}/../platform-exports/scripts/img_platform.py *)
---

# Resize and crop without surprises

Use ImageMagick 7: the command is `magick`. On Windows never call bare `convert`: `C:\Windows\System32\convert.exe`
is a disk tool that converts FAT volumes to NTFS. ImageMagick 6 commands (`convert in out`) still work in 7 as
`magick in out`; `magick mogrify` edits files **in place**, so avoid it unless the user has a copy.

Check what you start from: `python ${CLAUDE_SKILL_DIR}/../image-inspect/scripts/img_inspect.py photo.jpg`.

## Always

1. **`-auto-orient` first.** It applies the EXIF Orientation to the pixels. Without it a portrait phone photo
   is resized on its side, and later `-strip` makes the rotation disappear.
2. **Write a new file.** Output next to the original (`photo-1080.jpg`) or into a new folder. Never reuse the
   input name. Show the command before running it, and run it only when the user agrees.
3. **Quote paths** with spaces.

## The geometry flags

| Goal | Command | Result |
|---|---|---|
| Fit inside a box, keep everything | `magick in.jpg -auto-orient -resize 1080x1080 out.jpg` | Longest side becomes 1080; no crop |
| Never enlarge | `-resize 1080x1080\>` (Windows: `-resize "1080x1080>"`) | Only shrinks |
| Fill a box exactly, crop the overflow | `-resize '1280x720^' -gravity center -extent 1280x720` | Exact size, no stretching |
| Fit and add bars | `-resize 1280x720 -background white -gravity center -extent 1280x720` | Exact size, whole picture |
| Exact size, distort | `-resize 1280x720!` | Stretches: almost never what anyone wants |
| Width only | `-resize 1080x` | Height follows the aspect ratio |
| Percent | `-resize 50%` | Half size |

In bash, `>` and `^` must be quoted or escaped: `-resize '1080x1080>'`. In PowerShell and cmd use double
quotes; in cmd `^` is also an escape character, so write `"1280x720^"`.

**Gravity decides what survives a crop.** `center` for products; `north` for portraits so heads are not cut;
for faces off-centre, crop by hand with `-crop WxH+X+Y +repage` after looking at the picture.

The `platform-exports` script writes the right fill command for a target:
`python ${CLAUDE_SKILL_DIR}/../platform-exports/scripts/img_platform.py plan photo.jpg --for instagram-portrait --gravity north`.

## Common jobs

Examples are for bash, zsh and Git Bash (Claude Code's shell on Windows). PowerShell versions follow.

```
# Square avatar from the centre
magick in.jpg -auto-orient -resize '800x800^' -gravity center -extent 800x800 avatar.jpg

# Round avatar with transparency (PNG or WebP keeps the alpha; JPEG cannot)
magick in.jpg -auto-orient -resize '800x800^' -gravity center -extent 800x800 -alpha set \
  \( -size 800x800 xc:none -fill white -draw "circle 400,400 400,0" \) -compose DstIn -composite avatar.png

# Logo shrunk to 400 px wide, bottom right, 40 px from the edges, 70% opacity
magick photo.jpg -auto-orient \( logo.png -resize 400x -alpha set -channel A -evaluate multiply 0.7 +channel \) \
  -gravity southeast -geometry +40+40 -composite photo-marked.jpg

# Contact sheet of a folder (written as PNG so a re-run does not include the old sheet)
magick montage *.jpg -auto-orient -thumbnail 300x300 -geometry +6+6 -tile 6x contact-sheet.png
```

```
# PowerShell: brackets are separate quoted arguments, ^ and > inside quotes, ` continues a line
magick in.jpg -auto-orient -resize "800x800^" -gravity center -extent 800x800 -alpha set `
  '(' -size 800x800 xc:none -fill white -draw "circle 400,400 400,0" ')' -compose DstIn -composite avatar.png
magick photo.jpg -auto-orient '(' logo.png -resize 400x -alpha set -channel A -evaluate multiply 0.7 +channel ')' `
  -gravity southeast -geometry +40+40 -composite photo-marked.jpg
```

A file name that starts with `-` looks like an option to magick: write `./-name.jpg`.

## Batch a folder safely

Write into a new folder; the originals stay untouched.

```
# bash / zsh / Git Bash (nocaseglob: also IMG_0001.JPG)
shopt -s nullglob nocaseglob; mkdir -p web
for f in *.jpg *.jpeg; do magick "$f" -auto-orient -resize '2048x2048>' -strip -quality 82 "web/$f"; done

# PowerShell (not case-sensitive)
New-Item -ItemType Directory -Force web | Out-Null
Get-ChildItem *.jpg, *.jpeg | ForEach-Object { magick $_.FullName -auto-orient -resize "2048x2048>" -strip -quality 82 (Join-Path web $_.Name) }
```

`magick mogrify -path web -auto-orient -resize '2048x2048>' *.jpg` is the short form; `-path` is what keeps
it from overwriting the originals. Check one output before running a thousand.

## Quality notes

- **Upscaling adds no detail.** A 640 px image enlarged to 1280 px is blurry, just bigger. Say so; suggest the
  original file or a dedicated upscaler if the user accepts invented detail.
- The default filter for shrinking (Lanczos-like) is good. For pixel art use `-filter point`. After a large
  reduction a light sharpen helps: `-unsharp 0x0.75+0.75+0.008`.
- `-thumbnail` is `-resize` plus dropping metadata and is a little faster for small previews.
- Resizing in sRGB darkens fine detail slightly. For high-quality reductions:
  `magick in.jpg -colorspace RGB -resize 50% -colorspace sRGB out.jpg`.

## Untrusted files

Images from users or the internet can be crafted to exhaust memory or exploit a decoder. In a web service:
keep ImageMagick patched, set resource limits in `policy.xml` (or per command: `-limit memory 256MiB -limit
width 16KP -limit height 16KP -limit time 60`), allow only the formats you need, and never pass PS, EPS, PDF, SVG,
MVG or MSL from strangers to ImageMagick. Check the file with `img_inspect.py` first; it reads headers without
decoding.

- ImageMagick published ten security advisories on 13 December 2026 (MSVG, MVG, FITS, VICAR, PICT and policy
  bypasses). The current release when this was checked was 7.1.2-38: run `magick -version` and update.
- `magick identify -list policy` shows the active policy. The `websafe` template allows only GIF, JPEG, PNG and
  WebP (add AVIF or HEIC explicitly if needed) and can block reading ICC files, which the `-profile sRGB.icc`
  recipes need: test them under the policy you deploy. A user policy can only tighten the system one.

Details and sources in [reference.md](reference.md).
