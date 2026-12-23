# Contributing

Thanks for helping people publish images that look right and reveal nothing they did not mean to share.
Fixes, new skills, better recipes and corrections are all welcome.

## Ways to help

- **Fix a size or limit.** Link the platform's own help or developer page and say when you checked it.
- **Send a file the inspector misreads.** Open an issue with the format, the camera or app, and what was wrong.
  Never attach a private photo; a re-saved test image that shows the problem is enough.
- **Improve a skill.** Each skill is a folder in `plugins/image-studio/skills/`
  with a `SKILL.md` (YAML frontmatter `name` + `description`, then instructions) and a `reference.md` of sources.
- **Improve the scripts.** They must stay standard-library only, make no network calls, and keep `--self-test` passing.

## Before you open a PR

```bash
python tests/validate_repo.py
python plugins/image-studio/skills/image-inspect/scripts/img_inspect.py --self-test
python plugins/image-studio/skills/platform-exports/scripts/img_platform.py --self-test
python tests/test_recipes.py        # runs every recipe; needs magick and exiftool
```

## Ground rules

- Official sources first; mark anything else UNOFFICIAL.
- Every command writes a new file. Nothing overwrites an original.
- No features for removing watermarks or credits from other people's images.
