---
name: image-inspect
description: "Look inside an image file before editing, posting or sending it - real pixel size and the size it is shown at (EXIF Orientation), format, file size, whether it carries GPS location, EXIF, XMP, IPTC or C2PA Content Credentials, its colour profile (sRGB, Display P3, Adobe RGB, CMYK), alpha, bit depth, JPEG chroma subsampling and progressive encoding. Uses a standard-library Python script that reads headers only (JPEG, PNG, WebP, GIF; AVIF and HEIC best effort), so nothing is decoded, changed or uploaded. Use when someone asks what is in a photo, whether it reveals where it was taken, why a picture shows up sideways, why colours look dull after upload, why a file is so big, or before any batch edit."
allowed-tools: Bash(python ${CLAUDE_SKILL_DIR}/scripts/img_inspect.py *)
---

# What is in this image?

Run the inspector first. Most image problems people ask about (sideways photos, washed-out colour, a home
address leaking through GPS, a file rejected for size) are visible in the headers before any pixel is touched.

```
python ${CLAUDE_SKILL_DIR}/scripts/img_inspect.py photo.jpg
python ${CLAUDE_SKILL_DIR}/scripts/img_inspect.py *.jpg --json
```

The script reads only the files named, writes nothing and makes no network calls. It reports:

| Field | What it means for the user |
|---|---|
| `width x height (shown as ...)` | Stored size, and the size after the EXIF Orientation tag is applied. They differ for most phone photos taken in portrait. |
| `orientation` | 1 is normal. 6 and 8 mean the pixels are stored on their side and a viewer rotates them. |
| `GPS` | `yes` means the file holds coordinates for where it was taken. `block without coordinates` holds no position. |
| `EXIF / XMP / IPTC` | Camera, time, author, captions, editing history. |
| `C2PA` | Content Credentials: a signed record of how the image was made or edited. |
| `profile` | The colour space the numbers are in. `none` is read as sRGB by browsers. |
| `chroma 4:2:0` | Colour is stored at a quarter of the resolution. Fine for photos; red text and thin coloured lines blur. |
| `CMYK` | A print file. Browsers and social sites often show it with wrong colours. |

Exit code 1 means at least one file could not be read (damaged, or not an image). A cut-off file can still be
read when its header survived, so exit code 0 does not prove the picture is complete.

## How to answer

1. **Say what you found in plain words**, then what to do. "This photo contains GPS coordinates for where it
   was taken. Strip them before posting" beats a field dump.
2. **Rotation first.** If Orientation is not 1, any edit that drops metadata (`-strip`, many web tools) also
   drops the rotation, and the picture turns sideways. Bake it in with `magick in.jpg -auto-orient ...`
   before anything else. See the `metadata-privacy` skill.
3. **Colour profile.** A Display P3 photo from a recent iPhone, or an Adobe RGB export, looks dull where a site
   ignores the profile. Convert to sRGB for the web (`colour-management`).
4. **Size and format.** Compare with the target using the `platform-exports` skill:
   `python ${CLAUDE_SKILL_DIR}/../platform-exports/scripts/img_platform.py check photo.jpg --for youtube-thumbnail`.
5. **AVIF and HEIC** are read best effort: the size is found, but GPS is not checked. Say so and suggest
   `exiftool -gps:all -a -G1 file.heic` if exiftool is installed.

## Limits to state honestly

- The script reads the whole file (up to 256 MB) but decodes no pixels. Header reading cannot see what is *in* the picture: a street sign, a face, a reflection, a screen. Removing
  GPS does not make a photo anonymous.
- The script trusts the file's own claims. A damaged or deliberately crafted file can lie about its size.
- It does not decode pixels, so it cannot tell whether an image is blurry, noisy or upscaled.

Facts checked 23 December 2026; sources in [reference.md](reference.md).
