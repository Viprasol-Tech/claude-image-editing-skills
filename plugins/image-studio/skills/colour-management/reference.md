# Sources

Checked 23 December 2026. OFFICIAL means the platform's or project's own page; UNOFFICIAL means third parties only.

- `-profile` converts when reached; `+profile` removes; IM assumes sRGB for untagged files:
  https://imagemagick.org/command-line-options/ (OFFICIAL)
- Instagram's API converts other colour spaces to sRGB:
  https://developers.facebook.com/docs/instagram-platform/instagram-graph-api/reference/ig-user/media (OFFICIAL)
- Facebook recommends sRGB JPG: https://www.facebook.com/help/125379114252045 (OFFICIAL)
- ICC sRGB profiles: https://www.color.org/srgbprofiles.xalter (OFFICIAL)
- Profile file locations (colord-data on Debian/Ubuntu, macOS ColorSync, Windows spool\drivers\color) are
  common install paths, not documented guarantees.
