# Changelog

All notable changes are listed here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and the project uses
[Semantic Versioning](https://semver.org/).

## [1.0.0] - 2026-12-23

### Added
- `image-studio` Claude Code plugin with 7 skills: `image-inspect`, `platform-exports`, `resize-crop`, `metadata-privacy`, `formats-compression`, `colour-management`, `product-photos`.
- `img_inspect.py`: reads JPEG, PNG, WebP, GIF (AVIF and HEIC best effort) headers for size, rotation, GPS, EXIF,
  XMP, IPTC, C2PA, colour profile, alpha, chroma subsampling and progressive encoding.
- `img_platform.py`: 20 platform targets with sources; checks a file and prints the ImageMagick command that fits it.
- CI runs every recipe with the official ImageMagick 7 build and exiftool.
