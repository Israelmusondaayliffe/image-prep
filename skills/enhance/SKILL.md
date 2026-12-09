---
name: enhance
description: Make an image bigger and cleaner for screens and sharing, using plain code. Use when someone wants to upscale, enlarge, sharpen, clean up or "make HD / 2K / 4K / wallpaper size" an image, for example a ChatGPT or Midjourney image, a photo or a screenshot, and print size, print DPI or a file format change is not the goal. Audits the image in detail first, shows a plan, keeps the original, stops at 4x, and can offer an AI redraw in Codex afterwards.
---

# Enhance

Enlarges an image up to 4x (to a long side such as 2K or 4K, or to fit a screen size), cleans JPEG blocks or noise when the audit finds them, and sharpens edges. Plain code: it makes the image cleaner and crisper but cannot invent detail that was never there. Say so in the plan.

`PLUGIN` is the folder two levels above this file. Follow `PLUGIN/references/run-steps.md` for setup, the audit, the okay, the check and the report. It is required reading before the first run.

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

Check: `PY "PLUGIN/scripts/verify.py" OUTPUT --original IMAGE --original-sha256 SHA --expect-long-side N` (or `--expect-width/--expect-height` for a screen size). `SHA` is the audit's `sha256`. Aim `--focus` at the face or text from the audit, or the finest edge when there is neither.

## AI redraw (after the code result)

- **In Codex:** after showing the code result, offer an AI redraw once, with the notes in `PLUGIN/references/gpt-image-2-prompting.md` (uses Codex usage, faces and text may change, the image goes to OpenAI). On yes, follow that file, keep both versions, show them side by side with face and text crops, and let the member pick.
- **In Claude Code:** v1 has no AI redraw. Follow the one-time Codex note in run-steps.md.
