---
name: convert
description: Convert an image to another file format, same size and pixels, with plain code. Use when someone wants to convert, save as or export an image to PNG, JPEG/JPG, WebP, TIFF, PDF, HEIC or AVIF, for example "turn this HEIC into a JPG", "make it a WebP" or "I need a PDF of this". Asks for a background colour when transparency would be lost.
---

# Convert

Reads and writes PNG, JPEG, WebP, TIFF, PDF (write only), HEIC and AVIF.

`PLUGIN` is the folder two levels above this file. Read `PLUGIN/references/run-steps.md` before the first run: it covers setup, the audit, the okay and the report. HEIC in or out needs `setup_check.py --install heic` (ask first). AVIF needs a current Pillow (the setup check shows "AVIF in Pillow").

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
