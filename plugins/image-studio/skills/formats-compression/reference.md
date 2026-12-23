# Sources

Checked 23 December 2026. OFFICIAL means the platform's or project's own page; UNOFFICIAL means third parties only.

- JPEG quality default and "90 or greater, then the chroma channels are not downsampled" (CI shows a JPEG source
  keeps its own subsampling instead, and jpeg:extent trial encodes ignore the rule);
  `-sampling-factor`, `-interlace`: https://imagemagick.org/command-line-options/ (OFFICIAL)
- `jpeg:extent`, `png:compression-level`: https://imagemagick.org/defines/ (OFFICIAL)
- YouTube JPG/PNG: https://support.google.com/youtube/answer/72431; Instagram API JPEG:
  https://developers.facebook.com/docs/instagram-platform/instagram-graph-api/reference/ig-user/media;
  TikTok WebP or JPEG: https://developers.tiktok.com/doc/content-posting-api-media-requirements (OFFICIAL)
- Google Play screenshots JPEG or 24-bit PNG without alpha: https://support.google.com/googleplay/android-developer/answer/9866151 (OFFICIAL)
- Browser support WebP about 97%, AVIF about 97%: https://caniuse.com/webp, https://caniuse.com/avif (UNOFFICIAL)
- No platform checked documents AVIF uploads.
