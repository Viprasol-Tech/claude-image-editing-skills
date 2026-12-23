---
name: product-photos
description: "Prepare e-commerce product photos on the user's own computer - Amazon main images on pure white (255,255,255) with the product filling about 85% and at least 1000 px on the longest side for zoom, Shopify images (2048x2048 shows best, under 20 MB, one ratio per store), consistent square crops with padding, trimming and re-centring, local background removal with rembg and choosing a model whose licence allows commercial use (the 2026 default bria-rmbg needs a paid licence), and what ImageMagick alone can do for plain studio backgrounds. Use when someone asks to make product photos white-background, remove a background, batch-crop a catalogue to the same size, meet Amazon or Shopify image rules, or fix inconsistent product image sizes."
allowed-tools: Bash(python ${CLAUDE_SKILL_DIR}/../image-inspect/scripts/img_inspect.py *) Bash(python ${CLAUDE_SKILL_DIR}/../platform-exports/scripts/img_platform.py *)
---

# Product photos that pass the rules

Facts checked 23 December 2026; sources in [reference.md](reference.md). Amazon's help pages need a seller login,
so their wording was checked through search snippets: confirm the current style guide for the category in
Seller Central before a large batch.

## Rules that matter

| Store | Rule |
|---|---|
| Amazon main image | Pure white background (RGB 255,255,255); product fills about 85% of the frame; longest side at least 1000 px enables zoom, at most 10,000 px; JPEG or PNG; category style guides add rules |
| Shopify | Up to 5000x5000 (25 megapixels) and under 20 MB; 2048x2048 "usually displays best" for square images; keep one ratio across a collection |

Check a file: `python ${CLAUDE_SKILL_DIR}/../platform-exports/scripts/img_platform.py check item.jpg --for amazon-main`.

## Square, centred, on white (ImageMagick 7)

For a product shot on a plain light background:

```
magick item.jpg -auto-orient -fuzz 8% -trim +repage \
  -resize 1700x1700 -background white -gravity center -extent 2000x2000 \
  -strip -quality 90 item-amazon.jpg
```

If the inspector shows a Display P3 or Adobe RGB profile (common for phone shots), add `-profile sRGB.icc` before
`-strip` (see `colour-management`); `-colorspace sRGB` does not convert those colours.

- `-trim` removes the plain border around the product; `-fuzz 8%` lets it treat near-white as white. Raise it for
  grey backdrops, lower it if the product's own edges get cut.
- Resizing the product to 1700 px inside a 2000 px canvas makes it fill 85%.
- Run it on one photo, look, then batch into a new folder (see `resize-crop`).

This is not background removal: shadows and a grey sweep stay grey. For that, see below.

## Remove the background locally (rembg)

rembg runs on the user's computer; nothing is uploaded. It needs Python 3.12 to 3.14 and downloads a model on
first use (into `~/.rembg/models/`, or `REMBG_HOME`).

```
pip install "rembg[cpu,cli]"
rembg i -m birefnet-general item.jpg item-cut.png
magick item-cut.png -background white -alpha remove -alpha off -fuzz 2% -trim +repage \
  -resize 1700x1700 -gravity center -extent 2000x2000 -quality 90 item-amazon.jpg
```

**Pick the model on purpose.** Since 2026 rembg's default model is `bria-rmbg`, whose licence requires a paid
agreement for commercial use. For a shop, choose a model explicitly (`-m birefnet-general`, `-m u2net`) and check
that model's licence before selling with it. `-m isnet-anime` suits illustrations.

Edges around hair, glass and fur are where every model struggles. Look at each cut-out at 100% zoom before
publishing a catalogue.

## Plain backgrounds without a model

For a product on an evenly lit, single-colour backdrop, ImageMagick can make the backdrop transparent:

```
magick item.jpg -alpha set -fuzz 10% -fill none -draw "color 0,0 floodfill" item-cut.png
```

This fills from the top-left corner outwards. It fails on shadows, gradients and products the same colour as
the backdrop; use rembg then.

## Batch a catalogue

Process into a new folder (`shopt -s nocaseglob` in bash so `.JPG` files are included), keep originals, and check a sample of outputs with the inspector and `check`. If
sizes vary wildly in the source, sort out the small ones (under 1000 px) first: enlarging them will not pass a
reviewer's eye even if it passes the pixel count.
