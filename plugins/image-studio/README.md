# Image Studio

Skills for editing images on your own computer with ImageMagick 7: thumbnails and social images at the sizes
each platform documents, location and personal data removed before posting, colours that stay right on the web,
files under size limits, and product photos that pass Amazon and Shopify rules.

## Try it

1. "Is this photo safe to post? Does it show where I live?"
2. "Make this a YouTube thumbnail and an Instagram portrait post, keeping my face in frame."
3. "My iPhone photos look dull on my website. Why?"
4. "Get this under 2 MB without making the text blurry."
5. "Put these 40 product photos on a white square background for Amazon."

## Skills

- **image-inspect**: size and rotation, GPS, EXIF, XMP, IPTC, C2PA, colour profile and JPEG encoding of a file
- **platform-exports**: documented sizes and limits for 20 targets, a check and the command to fit
- **resize-crop**: fit, fill, pad, avatars, watermarks, contact sheets and safe batch jobs
- **metadata-privacy**: removing location and personal data without turning photos sideways
- **formats-compression**: JPEG, PNG, WebP, AVIF and HEIC, quality, chroma and size limits
- **colour-management**: Display P3, Adobe RGB and CMYK to sRGB with ICC profiles
- **product-photos**: white backgrounds, centring, trimming and local background removal

## What it runs, reads and sends

- Runs two Python scripts from this folder: `img_inspect.py` (reads image file headers) and `img_platform.py`
  (compares them with a platform's limits and prints an ImageMagick command). They use only the Python standard
  library (3.10 or newer), print a result and write nothing.
- Other steps are `magick`, `exiftool` or `rembg` commands that Claude shows you and runs only when you agree. They
  read the images you name and write new files; the skills never overwrite an original.
- Nothing is sent anywhere: the scripts make no network calls and need no account or API key. rembg downloads its
  model once from its own project if you choose to install it.
- It edits pictures you already have. It does not generate images.

## Help

ImageMagick 7 (`magick -version`) is needed for edits; exiftool is optional. Questions and problems:
https://github.com/Viprasol-Tech/claude-image-editing-skills/issues (never attach private photos) or support@viprasol.com.
Platform limits change; the skills say when each was checked. MIT licence. Made by Viprasol Tech, https://viprasol.com.
