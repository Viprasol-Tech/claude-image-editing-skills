# Sources

Checked 23 December 2026. OFFICIAL means the platform's or project's own page; UNOFFICIAL means third parties only.

- PNG 3rd edition (W3C Recommendation, 24 June 2025): IHDR first, iCCP, eXIf (II/MM TIFF header, one per file),
  colour precedence cICP > iCCP > sRGB. https://www.w3.org/TR/png-3/ (OFFICIAL)
- WebP RIFF container: VP8X flags (ICC 0x20, alpha 0x10, EXIF 0x08, XMP 0x04, animation 0x02), 24-bit canvas
  width-1 and height-1, ICCP/EXIF/XMP chunks. https://developers.google.com/speed/webp/docs/riff_container (OFFICIAL)
- VP8 frame header (start code 9d 01 2a, 14-bit width and height): RFC 6386 section 9.1,
  https://datatracker.ietf.org/doc/html/rfc6386#section-9.1 (OFFICIAL)
- VP8L header (signature 0x2f, 14-bit width-1 and height-1, alpha bit):
  https://developers.google.com/speed/webp/docs/webp_lossless_bitstream_specification (OFFICIAL)
- JPEG segments: APP1 EXIF and XMP, APP2 ICC_PROFILE, APP11 JUMBF (C2PA), APP13 Photoshop/IPTC, APP14 Adobe.
  https://exiftool.org/TagNames/JPEG.html (OFFICIAL). SOF marker layout per ITU-T T.81 (widely documented).
- EXIF Orientation (tag 274) values and GPS IFD (pointer 0x8825; GPSLatitude 0x0002, GPSLongitude 0x0004):
  https://exiftool.org/TagNames/EXIF.html and https://exiftool.org/TagNames/GPS.html (OFFICIAL)
- Browsers apply EXIF orientation by default (`image-orientation: from-image`):
  https://developer.mozilla.org/en-US/docs/Web/CSS/image-orientation (OFFICIAL)
- ImageMagick: at quality 90 or more JPEG chroma is not downsampled when no -sampling-factor is given and the source
  is not a JPEG (a JPEG source keeps its own subsampling; verified in CI). https://imagemagick.org/command-line-options/ (OFFICIAL)
