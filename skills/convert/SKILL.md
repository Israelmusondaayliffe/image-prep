---
name: convert
description: Convert an image to another file format, same size and pixels, with plain code. Use when someone wants to convert, save as or export an image to PNG, JPEG/JPG, WebP, TIFF, PDF, HEIC or AVIF, for example "turn this HEIC into a JPG", "make it a WebP" or "I need a PDF of this". Asks for a background colour when transparency would be lost.
---

# Convert

Reads and writes PNG, JPEG, WebP, TIFF, PDF (write only), HEIC and AVIF.

`PLUGIN` is the folder two levels above this file. Read `PLUGIN/references/run-steps.md` before the first run: it covers setup, the audit, the okay and the report. HEIC in or out needs pillow-heif (`setup_check.py --install heic`, ask first). If it is missing, ask and stop. Never convert HEIC with `sips`, Preview or any other tool: they keep the photo's GPS location and camera data and skip image-prep's check. AVIF needs a current Pillow (the setup check shows "AVIF in Pillow").

**Wait for the okay.** Run the setup check and the audit, then show the audit and the plan and stop, even when the ask already gives every detail. Make no output file and install nothing until the member says okay. The ask itself is not the okay: ending your turn with the audit and the plan is the correct next step here, not an early stop. Do every step with image-prep's scripts. When a library is missing, ask to install it with `setup_check.py`. Never use other tools or your own code to get around a missing library or a limit a script sets.

If the member also wants it bigger, that is Enhance; for a print size or DPI, Print-ready; for SVG, Vectorize.

## Choices to settle in the plan

- **Transparency.** If the audit says `transparency: used` and the target is JPEG or PDF, the transparent parts must be filled. Ask for a background colour (white `#ffffff` is the usual pick) or suggest PNG, WebP, TIFF, AVIF or HEIC, which keep it.
- **Quality.** Defaults: JPEG 92, WebP 90, AVIF 80, HEIC 85. Mention them; change with `--quality`.
- **Animated files** (GIF, animated WebP): only the first frame is converted. Say so.

## Run

```
PY "PLUGIN/scripts/image_prep.py" convert "IMAGE" --to jpeg --background "#ffffff"
PY "PLUGIN/scripts/image_prep.py" convert "IMAGE" --to avif
```

`--to png|jpeg|webp|tiff|pdf|heic|avif`, `--dpi N` to write a DPI.

The check confirms PNG and TIFF hold exactly the original pixels, and lossy formats stay within a small, measured difference. Report the new file size next to the old one (`size_kb`, `original_kb`).
