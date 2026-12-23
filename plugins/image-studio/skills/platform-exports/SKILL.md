---
name: platform-exports
description: "Export images at the size, ratio, file limit and format each platform documents, as checked in December 2026 - YouTube thumbnails (now 3840x2160 and up to 50 MB, minimum 640 px wide), Shorts thumbnails, channel banners with the 1235x338 safe area, Instagram feed (1.91:1 to 4:5, 8 MB JPEG through the API) and the unofficial 3:4 profile grid, Stories, TikTok photo posts (WebP or JPEG, 20 MB), X cards and headers, LinkedIn posts and covers, Facebook profile, Open Graph og:image (1200x630, 8 MB), Pinterest 2:3 pins, Shopify and Amazon product images. A script checks a file against a target and prints the ImageMagick command that makes it fit, writing a new file. Use when someone asks what size an image should be for a platform, why an upload was rejected or cropped, how to make one picture work for several sites, or wants a thumbnail, banner, cover, link preview or product photo exported."
allowed-tools: Bash(python ${CLAUDE_SKILL_DIR}/scripts/img_platform.py *) Bash(python ${CLAUDE_SKILL_DIR}/../image-inspect/scripts/img_inspect.py *)
---

# The right size for each platform

Platforms change these numbers, and many "size guides" online are years old. The table in the script holds
only what the platforms document, with the source for each; three figures that only third parties report are
labelled UNOFFICIAL. Facts checked 23 December 2026; sources in [reference.md](reference.md).

```
python ${CLAUDE_SKILL_DIR}/scripts/img_platform.py list
python ${CLAUDE_SKILL_DIR}/scripts/img_platform.py check thumb.png --for youtube-thumbnail
python ${CLAUDE_SKILL_DIR}/scripts/img_platform.py plan photo.jpg --for instagram-portrait --gravity north
```

`check` exits 1 when the file does not fit and prints FAIL and WARN lines. `plan` prints one `magick` command
(ImageMagick 7) that writes `photo-instagram-portrait.jpg` beside the original, plus `# note:` lines to pass on
(colour conversion, transparency, enlargement). It does not run it: show the command, explain the crop, and run
it only when the user agrees.

- Quoting is for bash, zsh and Git Bash; add `--shell powershell` when the user will paste it into PowerShell.
- `--text` for thumbnails with words: JPEG quality 90 with full colour detail (`-sampling-factor 4:4:4`).
- A source smaller than the recommended size is exported at its own size where the platform accepts that
  (YouTube: 1280x720 and up), instead of being blown up.

## The numbers people ask about most

| Target | Export | Limit | Notes |
|---|---|---|---|
| YouTube thumbnail | 3840x2160 (16:9) | 50 MB, JPG or PNG; at least 640 px wide | The old 2 MB limit was raised in late 2025. 1280x720 still works. |
| YouTube Shorts thumbnail | 2160x3840 (9:16) | 50 MB; at least 640 px high | Rolled out from July 2026 |
| YouTube banner | 2560x1440 | 6 MB; at least 2048x1152 | Text and logos inside the central 1235x338 |
| Instagram feed | 1080x1350 (4:5), 1080x1080, 1080x566 | 8 MB JPEG via the API | Ratios from 1.91:1 to 4:5; wider or taller is cropped |
| Instagram profile grid | 1080x1440 (3:4) | | UNOFFICIAL: reported since 2025; keep faces and text in the middle 3:4 |
| TikTok photo post | 1080x1920 (9:16, unofficial) | 20 MB, WebP or JPEG | PNG is not listed |
| X large card | 1200x600 (2:1) | under 5 MB | GIF shows only its first frame |
| LinkedIn post or link | 1200x627 | 3 MB, JPG or PNG | |
| Open Graph `og:image` | 1200x630 | 8 MB | 600x315 is the minimum for the large preview |
| Pinterest pin | 1000x1500 (2:3) | 20 MB | Taller pins may be cut off |
| Amazon main image | longest side 1000 px or more for zoom | | Pure white background, product fills about 85% |

## One picture, many sites

1. Start from the largest original, never from an earlier export.
2. Decide the crop for each ratio by looking at the picture: `--gravity north` keeps heads in portraits,
   `center` suits products. When the subject sits off-centre, crop by hand (see `resize-crop`).
3. Run one `plan` per target and check each output:
   `python ${CLAUDE_SKILL_DIR}/scripts/img_platform.py check photo-og-image.jpg --for og-image`.
4. Keep the originals; every command writes a new file.

## Answering "why was it cropped or rejected?"

- **Cropped**: the ratio is outside what the surface shows. Instagram's feed keeps 1.91:1 to 4:5; the profile
  grid then crops to 3:4. Banners show different parts on TV, desktop and phone.
- **Rejected**: usually file size, format (TikTok photo posts take WebP or JPEG, not PNG; the Instagram API takes
  JPEG) or a minimum size. Run `check`.
- **Blurry after upload**: the platform re-compressed it. Export at the documented size, not larger; for
  thumbnails with text use `--text`, which keeps full colour detail (see `formats-compression`).
- **Colours changed**: the file was Display P3 or Adobe RGB. Convert to sRGB first (`colour-management`).

## Limits to state honestly

The script cannot see where text or faces are, so it cannot check safe areas or tell whether a crop cuts
off someone's head. Look at the result. Platforms change limits without notice: when an upload fails with a
size the table says is fine, trust the platform's message and say the table may be out of date.
