---
name: enhance
description: Upscale, enlarge, sharpen or clean up an image for screens and sharing, up to 4x, with plain code. Use when someone wants an image bigger or crisper, or "HD / 2K / 4K / wallpaper size", for example a ChatGPT or Midjourney image, a photo or a screenshot, and the goal is not a print size, print DPI or a format change. Offers an AI redraw in Codex afterwards.
---

# Enhance

Plain code makes the image cleaner and crisper but cannot invent detail that was never there. Say so in the plan.

`PLUGIN` is the folder two levels above this file. Read `PLUGIN/references/run-steps.md` before the first run: it covers setup, the audit, the okay and the report.

**Wait for the okay.** Run the setup check and the audit, then show the audit and the plan and stop, even when the ask already gives every detail. Make no output file and install nothing until the member says okay. The ask itself is not the okay: ending your turn with the audit and the plan is the correct next step here, not an early stop. Do every step with image-prep's scripts. When a library is missing, ask to install it with `setup_check.py`. Never use other tools or your own code to get around a missing library or a limit a script sets.

## Choices to settle in the plan

- **Size.** Ask if the member didn't say. Offer: long side 2K (2048 px) or 4K (4096 px), a long side in pixels, or a screen size (1080p 1920x1080, 1440p 2560x1440, 4K 3840x2160; the image keeps its shape and fits inside, turned for portrait images).
- **Clean-up.** `auto` follows the audit (deblock for visible JPEG damage, denoise for noisy images). Mention it in the plan.
- **Format.** Same family as the original by default (JPEG stays JPEG at quality 95, everything else PNG).

## Run

```
PY "PLUGIN/scripts/image_prep.py" enhance "IMAGE" --long-side 4096
PY "PLUGIN/scripts/image_prep.py" enhance "IMAGE" --screen 4k
```

Options: `--clean auto|none|deblock|denoise|both`, `--kind auto|photo|flat` (flat art is not sharpened, to avoid halos), `--no-sharpen`, `--format png|jpeg|tiff|webp`, `--label NAME`.

If the size needs more than 4x the script stops (exit 3). Offer 4x, a smaller size, or Print-ready when it is for print.

## AI redraw (after the code result)

- **In Codex:** your report of the code result must end with a one-time offer of an AI redraw, with the notes in `PLUGIN/references/gpt-image-2-prompting.md` (uses Codex usage, faces and text may change, the image goes to OpenAI). Even when the member asks for the redraw themselves, give those notes and get a yes before the first image-tool call: the image leaving the computer cannot be undone. On yes, follow that file, keep both versions, show them side by side with face and text crops, and let the member pick.
- **In Claude Code:** v1 has no AI redraw. Follow the one-time Codex note in run-steps.md.
