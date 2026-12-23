# Sources

Checked 23 December 2026. OFFICIAL means the platform's or project's own page; UNOFFICIAL means third parties only.

- GPS lives in its own IFD inside EXIF: https://exiftool.org/TagNames/GPS.html (OFFICIAL)
- `-strip` removes EXIF (including GPS), IPTC, XMP, ICC profiles and comments: https://imagemagick.org/command-line-options/ (OFFICIAL)
- exiftool: `-gps:all=`, `-all=`, keeping the profile with `--icc_profile:all`, `-tagsfromfile @`, the APP14
  Adobe note and `-overwrite_original`: https://exiftool.org/faq.html and https://exiftool.org/exiftool_pod.html (OFFICIAL)
- C2PA Content Credentials are hash-bound to the file; re-encoding or stripping removes them; only durable
  (watermark-backed) credentials survive: https://contentauthenticity.org/blog/durable-content-credentials (OFFICIAL)
- Platforms: no official Meta, Instagram or X statement on stripping uploads was found. Third-party reports
  say copies shown to others are stripped while originals are kept: https://fast.io/resources/social-media-photo-metadata-platforms-strip/ (UNOFFICIAL)
