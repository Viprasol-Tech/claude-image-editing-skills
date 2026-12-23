# Security policy

## Reporting a vulnerability

Please report security problems privately through
[GitHub security advisories](https://github.com/Viprasol-Tech/claude-image-editing-skills/security/advisories/new)
or by email to [support@viprasol.com](mailto:support@viprasol.com). Do not open a public issue.
We aim to reply within 3 working days.

## Scope

- The bundled scripts (`img_inspect.py`, `img_platform.py`) read the files you pass in, decode no pixels, make no
  network calls and write nothing.
- Skill instructions that could lead an assistant to overwrite originals, leak location data, or run ImageMagick
  on untrusted files without the limits described in `resize-crop`.
- ImageMagick, exiftool and rembg have their own security processes; report their bugs to them.

## Keep photos private

Photos can carry GPS coordinates, faces and addresses. Never attach a private image to a public issue.
