---
name: formats-compression
description: "Pick the right image format and shrink files without visible damage, using ImageMagick 7 - JPEG vs PNG vs WebP vs AVIF vs HEIC and where each is accepted (most upload forms want JPEG or PNG; TikTok photo posts take WebP or JPEG; AVIF is rarely accepted for uploads), JPEG quality and chroma subsampling (set -sampling-factor 4:4:4 to keep full colour resolution for text in thumbnails), hitting a file-size limit with -define jpeg:extent, progressive JPEG, lossless PNG optimisation, WebP and AVIF for websites, transparency, and HEIC from iPhones. Use when someone asks why an image is too big, how to get under a size limit, which format to use, why text in a thumbnail looks blurry or blocky, how to convert HEIC or WebP, or how to make images load faster on a website."
allowed-tools: Bash(python ${CLAUDE_SKILL_DIR}/../image-inspect/scripts/img_inspect.py *)
---

# Formats and file size

Facts checked 23 December 2026; sources in [reference.md](reference.md). Commands are ImageMagick 7 (`magick`)
and always write a new file.

## Which format

| Use | Format | Why |
|---|---|---|
| Upload to a social site or form | JPEG (photos) or PNG (graphics, screenshots) | Accepted almost everywhere. YouTube lists JPG and PNG; the Instagram API takes JPEG only. |
| TikTok photo post | JPEG or WebP | PNG is not listed |
| Logo, text, flat colours, transparency | PNG | Lossless; JPEG has no alpha |
| Your own website | WebP or AVIF, with JPEG as a fallback if old browsers matter | About 97% of browsers show both (caniuse, unofficial) |
| Print | TIFF or maximum-quality JPEG in the printer's colour space | Ask the printer |

**AVIF and HEIC** are rarely accepted by upload forms; no platform checked documents AVIF uploads. Convert them:
`magick IMG_0042.heic -auto-orient -quality 90 IMG_0042.jpg` (needs an ImageMagick build with HEIC support:
check `magick -list format | grep -i heic`).

## JPEG quality

- `-quality 82` to `85` suits photos on the web. Above 92 the file grows fast for little gain.
- **Text and thin coloured lines** need full colour resolution (4:4:4). At 4:2:0 colour is stored at half the
  width and height, which smears red and blue text. Set it explicitly:
  `magick thumb.png -quality 90 -sampling-factor 4:4:4 thumb.jpg`.
- Without `-sampling-factor`, ImageMagick keeps a JPEG source's subsampling; for other sources it uses 4:4:4 at
  quality 90 or more and 4:2:0 below. `jpeg:extent` does not follow that rule, so always set it when you use both.
- `-interlace JPEG` makes a progressive JPEG: it appears quickly at low detail, then sharpens. Often slightly
  smaller too. No platform requires it.
- Re-saving a JPEG loses a little each time. Always export from the original.

Check the result: `python ${CLAUDE_SKILL_DIR}/../image-inspect/scripts/img_inspect.py thumb.jpg` shows `chroma 4:4:4`
or `4:2:0` and `progressive yes/no`.

## Get under a size limit

```
magick photo.jpg -auto-orient -resize '2048x2048>' -strip -define jpeg:extent=1900KB photo-small.jpg
```

`jpeg:extent` searches for the highest quality that fits. Leave a margin below the limit (1900KB for a 2 MB
limit). If the quality it lands on is very low, the image is too large: resize first. Shrinking the pixel size
saves far more than lowering the quality.

## PNG

- `magick in.png -strip -define png:compression-level=9 out.png` is lossless; savings are modest.
- Screenshots and flat graphics shrink a lot with fewer colours: `magick in.png -colors 256 out.png` (lossy:
  check gradients for banding).
- 16-bit PNGs (the inspector flags them) can drop to 8 bits for the web: `-depth 8`.
- Google Play screenshots must have no alpha: `magick in.png -background white -alpha remove -alpha off out.png`.

## WebP and AVIF for websites

```
magick photo.jpg -auto-orient -resize '1600x1600>' -quality 80 photo.webp
magick photo.jpg -auto-orient -resize '1600x1600>' -quality 60 photo.avif
```

Quality numbers do not mean the same thing across formats; compare by eye at the size the page shows. Serve
several widths with `srcset` rather than one huge file. Check that the build supports AVIF:
`magick -list format | grep -i avif`.

## Transparency

PNG, WebP and AVIF keep alpha; JPEG cannot. Converting a transparent PNG to JPEG gives a black or white
background depending on the tool; choose it: `magick logo.png -background white -flatten logo.jpg`.
