<div align="center">

<img src=".github/social-preview.png" alt="Claude Image Editing Skills: the right size, no hidden location, the right colours." width="100%">

# Claude Image Editing Skills: Thumbnails, Social Sizes, EXIF and Product Photos

Claude Code skills for image editing with ImageMagick, on your own computer.

**Platform sizes · YouTube thumbnails · remove GPS and EXIF · sRGB colour · file-size limits · product photos**<br>
The right size for every platform, no hidden location, and colours that survive the upload.

[![Stars](https://img.shields.io/github/stars/Viprasol-Tech/claude-image-editing-skills?style=for-the-badge&logo=github&color=d9ae58)](https://github.com/Viprasol-Tech/claude-image-editing-skills/stargazers)
[![License: MIT](https://img.shields.io/badge/license-MIT-25342f?style=for-the-badge)](LICENSE)
[![Claude Code](https://img.shields.io/badge/Claude_Code-skills_%2B_plugin-d97757?style=for-the-badge)](https://code.claude.com/docs/en/skills)
[![Skills](https://img.shields.io/badge/skills-7-765820?style=for-the-badge)](#-whats-inside)
[![CI](https://img.shields.io/github/actions/workflow/status/Viprasol-Tech/claude-image-editing-skills/ci.yml?branch=main&style=for-the-badge&label=tests)](https://github.com/Viprasol-Tech/claude-image-editing-skills/actions/workflows/ci.yml)

[Quick start](#-quick-start) · [See it work](#-see-it-work) · [What's inside](#-whats-inside) · [2026 changes](#-what-changed-in-2025-and-2026) · [Questions](#-questions-people-ask) · [Changelog](CHANGELOG.md)

</div>

---

## 💬 Just ask

Talk to Claude Code normally and name your files.

```text
> Is this photo safe to post? Does it show where I live?
> Make this a YouTube thumbnail and an Instagram portrait post. Keep my face in frame.
> My iPhone photos look dull on my website. Why?
> Get this under 2 MB without making the text blurry.
> Put these 40 product photos on a white square background for Amazon.
> Resize this folder for the web, but don't touch the originals.
```

No upload, no account: the files stay on your computer, and every command writes a new file.

## 🔎 See it work

**"Is this photo safe to post?"** It says where it was taken, it is stored on its side, and its colours are
wider than most sites show:

```text
$ python img_inspect.py IMG_2041.jpg
IMG_2041.jpg: JPEG 4032x3024 (shown as 3024x4032), 2344 KB
  colour YCbCr, 8-bit, alpha no, profile Display P3
  progressive no, chroma 4:2:0
  metadata: EXIF; GPS yes
  - Orientation 6 (rotated 90 CW): run magick -auto-orient before stripping metadata or the picture turns
  - location: coordinates in EXIF; strip before sharing if the place is private
  - wide-gamut profile 'Display P3': convert to sRGB for the web or colours may look dull where profiles are ignored
```

**"Can I post this thumbnail on TikTok?"** Not as it is:

```text
$ python img_platform.py check thumbnail.png --for tiktok-photo
thumbnail.png: PNG 1280x720, 0.09 MB -> TikTok photo post
  FAIL: aspect 16:9 (1280x720); TikTok photo post needs 9:16
  WARN: 1280x720 is smaller than the recommended 1080x1920; it may look soft
  FAIL: PNG is not in the documented formats; use JPEG or WebP
  does not fit
```

**"Make it an Instagram portrait post, keep my face."** One command, a new file, rotation and colour handled:

```text
$ python img_platform.py plan IMG_2041.jpg --for instagram-portrait --gravity north
# note: the file is in 'Display P3': the command converts it with an sRGB ICC file named sRGB.icc in the current folder; copy one there or give its full path (see colour-management)
magick IMG_2041.jpg -auto-orient -resize '1080x1350^' -gravity north -extent 1080x1350 -profile sRGB.icc -strip -quality 85 -sampling-factor 4:2:0 -interlace JPEG -define jpeg:extent=7782KB IMG_2041-instagram-portrait.jpg
```

<sub>The phone photo is a synthetic file in the exact layout of a phone camera's (EXIF, GPS, Display P3). CI runs the
ImageMagick and exiftool recipes on real files with the official ImageMagick 7 build: resizing, cropping, privacy
cleaning, colour conversion, compression, product photos and every planned command. Not run in CI: rembg, HEIC and
AVIF conversion, the CMYK press-profile chain and the PowerShell versions.</sub>

## 📦 What's inside

| Skill | What it does |
| --- | --- |
| 🔍 **`image-inspect`** | What is in the file: real and shown size, GPS, EXIF, XMP, IPTC, Content Credentials, colour profile, JPEG encoding. |
| 📐 **`platform-exports`** | Documented sizes and limits for 20 targets, from YouTube thumbnails to Amazon main images, with a check and the command to fit. |
| ✂️ **`resize-crop`** | Fit, fill, pad, round avatars, watermarks, contact sheets and batch jobs that never overwrite originals. |
| 🛡️ **`metadata-privacy`** | Remove location and personal data without turning photos sideways, then prove it is gone. |
| 🗜️ **`formats-compression`** | JPEG, PNG, WebP, AVIF and HEIC; quality, chroma for text, and getting under a size limit. |
| 🎨 **`colour-management`** | Display P3, Adobe RGB and CMYK to sRGB with real ICC profiles, in the right order. |
| 🛍️ **`product-photos`** | White backgrounds, centring and trimming, and local background removal with a commercially usable model. |

## 🗓️ What changed in 2025 and 2026

Size guides written before these changes are now wrong:

- **YouTube thumbnails** can be **50 MB** (it was 2 MB) and YouTube recommends **3840x2160**, from late 2025.
- **Shorts** got custom thumbnails (9:16) from July 2026.
- **Instagram's profile grid** crops to **3:4** since 2025 (reported by third parties; the publishing API still
  takes 1.91:1 to 4:5).
- **rembg**'s default background-removal model became `bria-rmbg`, which needs a paid licence for commercial use.
- **ImageMagick** published ten security advisories on 13 December 2026. Keep it updated before processing
  files from strangers.
- **PNG** got its 3rd edition (June 2025), which makes the `eXIf` metadata chunk official.

Every fact links to the platform's or project's own page in the skill's `reference.md`, checked 23 December
2026. Figures only third parties report are marked UNOFFICIAL.

## ⚡ Quick start

**Option A: Claude Code plugin (recommended)**

```bash
claude plugin marketplace add Viprasol-Tech/claude-image-editing-skills
claude plugin install image-studio@claude-image-editing-skills
```

Skills are then available as `/image-studio:<skill>` and load automatically
when your request matches.

Want every Viprasol plugin? Add the [Viprasol marketplace](https://github.com/Viprasol-Tech/claude-plugins) once:
`claude plugin marketplace add Viprasol-Tech/claude-plugins`, then
`claude plugin install <plugin>@viprasol`.

**Option B: the open `skills` installer** ([skills.sh](https://skills.sh), needs Node.js)

```bash
npx skills add Viprasol-Tech/claude-image-editing-skills --agent claude-code
```

Choose all skills when it asks: some of them share a script.

**Option C: installer** (copies the skills to `~/.claude/skills`, replacing
any existing skills with the same names)

```bash
git clone https://github.com/Viprasol-Tech/claude-image-editing-skills
cd claude-image-editing-skills
bash install.sh                                        # macOS / Linux
powershell -ExecutionPolicy Bypass -File install.ps1   # Windows
```

**You also need ImageMagick 7** (the `magick` command): `winget install ImageMagick.ImageMagick`,
`brew install imagemagick`, or your Linux package manager. exiftool is optional. The scripts need only
Python 3.10+ and make no network calls.

## 🎬 The whole workflow

Edit the video with [claude-video-editing-skills](https://github.com/Viprasol-Tech/claude-video-editing-skills),
clean the sound with [claude-audio-editing-skills](https://github.com/Viprasol-Tech/claude-audio-editing-skills),
make the thumbnail with this pack, then learn from the result with
[claude-youtube-analytics-skills](https://github.com/Viprasol-Tech/claude-youtube-analytics-skills).

## ❓ Questions people ask

### What size should a YouTube thumbnail be in 2026?

YouTube recommends 3840x2160 pixels (16:9), at least 640 pixels wide, as a JPG or PNG of up to 50 MB. The limit was 2 MB until late 2025, so many guides are out of date. A 1280x720 thumbnail still works. Keep text large: YouTube shows thumbnails small on phones.
[More on this](plugins/image-studio/skills/platform-exports/SKILL.md)

### How do I remove GPS location from a photo before posting it?

Bake the rotation in, then strip: `magick photo.jpg -auto-orient -strip photo-clean.jpg` writes a new file without EXIF, GPS or XMP. To remove only the location and leave the pixels untouched, use `exiftool -gps:all= -xmp:geotag= -o photo-nogps.jpg photo.jpg`. Check the result, and look at the picture itself: street signs and reflections can still show where it was taken.
[More on this](plugins/image-studio/skills/metadata-privacy/SKILL.md)

### Why does my photo turn sideways after removing EXIF data?

Phones often store portrait photos on their side with an EXIF Orientation tag that tells viewers to rotate them. Removing the metadata removes that instruction too. Run `-auto-orient` first, which rotates the pixels themselves, and then strip: `magick photo.jpg -auto-orient -strip out.jpg`.
[More on this](plugins/image-studio/skills/image-inspect/SKILL.md)

### Why do my iPhone photos look dull on my website or after editing?

Recent iPhones save photos in Display P3, a wider colour space than sRGB. Where a site or tool ignores or removes the profile, the colours are read as sRGB and look flat. Convert with a real ICC profile before stripping: `magick photo.jpg -profile sRGB.icc -strip out.jpg`. `-colorspace sRGB` alone does not do this conversion.
[More on this](plugins/image-studio/skills/colour-management/SKILL.md)

Answers come from the linked skills, checked 23 December 2026. Platforms change their limits, so confirm one before a large batch.

## 🗂️ Repository layout

```text
.claude-plugin/marketplace.json          marketplace manifest
plugins/image-studio/
  .claude-plugin/plugin.json             plugin manifest
  skills/<skill>/SKILL.md                one folder per skill
  skills/<skill>/reference.md            sources
  skills/image-inspect/scripts/img_inspect.py
  skills/platform-exports/scripts/img_platform.py
tests/validate_repo.py                   CI: manifests, frontmatter, links, scripts
tests/test_recipes.py                    CI: every ImageMagick and exiftool recipe on real files
```

## ⚠️ Limits (honest)

The scripts read file headers; they cannot see faces, text or what a crop cuts off, so look at every result.
Removing metadata does not make a photo anonymous. Platform limits change without notice. The skills edit images
you already have and do not generate new ones. Not affiliated with ImageMagick, YouTube, Meta, TikTok, X,
LinkedIn, Pinterest, Shopify or Amazon.

## 🤝 Contributing

Most useful: a file the inspector misreads (described, never a private photo) and size corrections with a link
to the platform's own page. See [CONTRIBUTING.md](CONTRIBUTING.md) and run `python tests/validate_repo.py` before
opening a PR. More free Claude Code packs from Viprasol:
[claude-youtube-analytics-skills](https://github.com/Viprasol-Tech/claude-youtube-analytics-skills) ·
[claude-video-editing-skills](https://github.com/Viprasol-Tech/claude-video-editing-skills) ·
[claude-audio-editing-skills](https://github.com/Viprasol-Tech/claude-audio-editing-skills) ·
[claude-mt5-skills](https://github.com/Viprasol-Tech/claude-mt5-skills) ·
[claude-trading-risk-skills](https://github.com/Viprasol-Tech/claude-trading-risk-skills) ·
[claude-execution-tca-skills](https://github.com/Viprasol-Tech/claude-execution-tca-skills) ·
[claude-backtesting-skills](https://github.com/Viprasol-Tech/claude-backtesting-skills) ·
[claude-prop-firm-skills](https://github.com/Viprasol-Tech/claude-prop-firm-skills) ·
[claude-trading-skills](https://github.com/Viprasol-Tech/claude-trading-skills) ·
[claude-ml-trading-skills](https://github.com/Viprasol-Tech/claude-ml-trading-skills) ·
[claude-market-data-skills](https://github.com/Viprasol-Tech/claude-market-data-skills) ·
[claude-options-trading-skills](https://github.com/Viprasol-Tech/claude-options-trading-skills) ·
[claude-ai-trading-agent-skills](https://github.com/Viprasol-Tech/claude-ai-trading-agent-skills) ·
[claude-broker-api-skills](https://github.com/Viprasol-Tech/claude-broker-api-skills) ·
[claude-crypto-bot-skills](https://github.com/Viprasol-Tech/claude-crypto-bot-skills) ·
[claude-freqtrade-skills](https://github.com/Viprasol-Tech/claude-freqtrade-skills) ·
[claude-tradingview-automation-skills](https://github.com/Viprasol-Tech/claude-tradingview-automation-skills) ·
[claude-prediction-market-skills](https://github.com/Viprasol-Tech/claude-prediction-market-skills) ·
[claude-fintech-skills](https://github.com/Viprasol-Tech/claude-fintech-skills) ·
[claude-india-stack-skills](https://github.com/Viprasol-Tech/claude-india-stack-skills) ·
[claude-voice-agent-skills](https://github.com/Viprasol-Tech/claude-voice-agent-skills) ·
[claude-telegram-bot-skills](https://github.com/Viprasol-Tech/claude-telegram-bot-skills) ·
[claude-whatsapp-business-skills](https://github.com/Viprasol-Tech/claude-whatsapp-business-skills) ·
[claude-discord-bot-skills](https://github.com/Viprasol-Tech/claude-discord-bot-skills).

## 📬 Contact — Viprasol Tech Private Limited

Need an image pipeline, a media-processing service or a creator tool built? We build them.

- 🌐 Website: [viprasol.com](https://viprasol.com)
- ✉️ Email: [support@viprasol.com](mailto:support@viprasol.com)
- 💬 Telegram: [t.me/viprasol_help](https://t.me/viprasol_help) · 📱 WhatsApp: +91 96336 52112
- 🐙 GitHub: [@Viprasol-Tech](https://github.com/Viprasol-Tech) · 💼 [LinkedIn](https://www.linkedin.com/in/viprasol/) · 𝕏 [@viprasol](https://twitter.com/viprasol)

## License

[MIT](LICENSE) © 2026 Viprasol Tech Private Limited
