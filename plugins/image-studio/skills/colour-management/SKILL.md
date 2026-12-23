---
name: colour-management
description: "Keep colours right when images move between cameras, phones, editors, print and the web - why Display P3 photos from recent iPhones and Adobe RGB exports look dull or shifted where the profile is ignored or stripped, converting to sRGB with an ICC profile in ImageMagick 7 (-profile, in the right order, before -strip), CMYK print files that show wrong colours online, untagged images treated as sRGB, keeping or replacing embedded profiles, and checking which profile a file carries. Use when someone says colours look washed out, too saturated or different after uploading, exporting or removing metadata, has a CMYK or print PDF image for the web, or asks which colour space to use for social media or a website."
allowed-tools: Bash(python ${CLAUDE_SKILL_DIR}/../image-inspect/scripts/img_inspect.py *)
---

# Colours that survive the trip

An image's numbers mean nothing without a colour space. The embedded ICC profile says which one. Trouble starts
when the profile is wide (Display P3, Adobe RGB) and something along the way ignores or removes it: the same
numbers are then read as sRGB, and the picture looks dull. Facts checked 23 December 2026; sources in
[reference.md](reference.md).

## Check

```
python ${CLAUDE_SKILL_DIR}/../image-inspect/scripts/img_inspect.py photo.jpg
```

`profile none (assume sRGB)` is fine for the web. `Display P3`, `Adobe RGB (1998)`, `ProPhoto` or any CMYK profile
needs converting before upload or before `-strip`.

## Convert to sRGB (ImageMagick 7)

You need an sRGB ICC file. Good sources: the ICC's own `sRGB2014.icc` from color.org, on Linux
`/usr/share/color/icc/colord/sRGB.icc` (package `colord-data`) or `icc-profiles-free`, on macOS
`/System/Library/ColorSync/Profiles/sRGB Profile.icc`, on Windows
`C:\Windows\System32\spool\drivers\color\sRGB Color Space Profile.icm`.

```
magick photo.jpg -auto-orient -profile sRGB.icc photo-srgb.jpg
magick photo.jpg -auto-orient -profile sRGB.icc -strip -quality 90 photo-web.jpg   # convert, then strip
```

- Order matters: each `-profile` converts when it is reached, from the image's current profile. Converting
  after `-strip` does nothing useful, because the source profile is already gone.
- **CMYK without an embedded profile**: give the source profile first, then sRGB:
  `magick print.jpg -profile USWebCoatedSWOP.icc -profile sRGB.icc out.jpg` (ask which press profile the file
  was made for; guessing shifts colours).
- `-colorspace sRGB` alone changes the colour model; it does not do a profile-to-profile conversion. Use
  `-profile` for P3, Adobe RGB and CMYK.

The Instagram publishing API converts other colour spaces to sRGB itself, but its conversion is out of your
control, and many other sites simply ignore the profile. Convert yourself.

## Keep the profile instead

For archives, print, or editors that understand profiles, keep the original. To remove personal metadata
but keep the profile, use exiftool (see `metadata-privacy`):
`exiftool -all= --icc_profile:all -tagsfromfile @ -orientation -o out.jpg in.jpg`.

## Limits to state honestly

- A converted P3 image loses the colours outside sRGB, mostly intense reds and greens. That is the trade for
  looking the same everywhere.
- Screens differ. A file that is correct in sRGB can still look different on an uncalibrated monitor or a phone
  with a warm display mode.
- The inspector reads the profile's name, not its contents; a mislabelled profile cannot be detected.
