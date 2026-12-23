---
name: metadata-privacy
description: "Remove location and other personal metadata from photos before sharing, without turning them sideways or changing their colours - where GPS hides (EXIF GPS block, XMP, maker notes, HEIC and PNG eXIf), magick -auto-orient -strip versus exiftool -gps:all= (pixels untouched), keeping the colour profile, verifying the result, batch-cleaning a folder into a new one, and what stripping cannot hide (faces, signs, reflections, screens). Explains that C2PA Content Credentials are removed by stripping and when to keep them, and that platforms' own metadata handling should not be relied on. Use when someone asks to remove GPS or EXIF, make a photo safe to post or sell, check whether a picture reveals their home, clean images for a website, or why a photo turned sideways after removing metadata."
allowed-tools: Bash(python ${CLAUDE_SKILL_DIR}/../image-inspect/scripts/img_inspect.py *)
---

# Remove location and personal data from photos

Check first, clean into a new file, check again. Never overwrite the only copy: the original may be the
user's only record of when and where a photo was taken.

```
python ${CLAUDE_SKILL_DIR}/../image-inspect/scripts/img_inspect.py photo.jpg
```

## Where the data lives

| Place | Holds | Notes |
|---|---|---|
| EXIF GPS block | latitude, longitude, altitude, time | The usual location leak from phones |
| EXIF main | camera, lens, date and time, serial numbers, Orientation | Orientation must be applied before it is removed |
| Maker notes | vendor data inside EXIF | Can repeat location or serial numbers |
| XMP | editing history, captions, sometimes a copy of GPS | Lightroom, Photoshop, phone editors |
| IPTC | captions, keywords, creator, contact details | Press and stock photos |
| ICC profile | the colour space | Not personal; keep it or convert to sRGB |
| C2PA | Content Credentials: signed creation and edit history | Removed by stripping; see below |

## Two ways to clean

**A. Re-encode and drop everything (ImageMagick 7)**, best for web exports:

```
magick photo.jpg -auto-orient -strip photo-clean.jpg
```

- `-auto-orient` first, or a portrait phone photo turns sideways once its Orientation tag is gone.
- `-strip` also removes the colour profile. For a Display P3 or Adobe RGB photo convert first, so colours do
  not shift: `magick photo.jpg -auto-orient -profile sRGB.icc -strip photo-clean.jpg` (see `colour-management`).
- This re-compresses a JPEG. Add `-quality 90` to keep it close to the original.

**B. Remove metadata only, pixels untouched (exiftool)**, best for originals and archives:

```
exiftool -gps:all= -xmp:geotag= -o photo-nogps.jpg photo.jpg     # location only
exiftool -all= --icc_profile:all -tagsfromfile @ -orientation -o photo-clean.jpg photo.jpg   # all but colour profile and rotation
```

`-o` writes a new file. Without it exiftool edits in place and keeps `photo.jpg_original` as a backup;
`-overwrite_original` drops that backup, so use it only when the user has copies. JPEG's APP14 "Adobe" block
is kept by `-all=`; it holds no personal data.

## Verify

Run the inspector on the result. Expect `GPS no` and, for route A, `metadata: none`. `GPS block without
coordinates` means a GPS section with no position in it; it is safe, but stripping it does no harm. For a certain answer
also run `exiftool -a -G1 -s photo-clean.jpg | grep -i -E "gps|location"` if exiftool is installed.

## A folder

Clean into a new folder; originals stay as they are. Pick **one** of these per folder (the second refuses to
overwrite what the first wrote).

```
# bash / zsh: nocaseglob also catches IMG_0001.JPG, nullglob skips patterns with no match
shopt -s nullglob nocaseglob; mkdir -p clean; n=0
for f in *.jpg *.jpeg *.png; do magick "$f" -auto-orient -strip "clean/$f" && n=$((n+1)); done; echo "$n files cleaned"
for f in *.heic; do magick "$f" -auto-orient -strip "clean/${f%.*}.jpg"; done        # HEIC becomes JPEG

# exiftool: pixels untouched, every format it knows, any letter case
exiftool -gps:all= -xmp:geotag= -o clean-exif/ .
```

```
# PowerShell (not case-sensitive)
New-Item -ItemType Directory -Force clean | Out-Null
Get-ChildItem -File | Where-Object Extension -in '.jpg','.jpeg','.png' | ForEach-Object { magick $_.FullName -auto-orient -strip (Join-Path clean $_.Name) }
```

Compare the count with the number of photos in the folder. A file the loop skipped still carries its location.
In zsh use `setopt nullglob nocaseglob` instead of `shopt`.

## Content Credentials (C2PA)

Stripping removes C2PA Content Credentials, the signed record that says a photo came from a camera or was
made with AI. Removing them is not wrong, but say so when the inspector reports them: a news or stock photo,
or an AI-generated image a platform asks to be labelled, may need them kept.

## What stripping does not hide

A clean file can still show where it was taken: street signs, house numbers, landmarks, reflections, a
screen, a car plate, a child's school uniform. Tell the user to look at the picture itself before posting.
Also, do not rely on a platform removing metadata on upload; some keep it, and messaging apps differ by
setting. Clean the file yourself.

Sources in [reference.md](reference.md). Facts checked 23 December 2026.
