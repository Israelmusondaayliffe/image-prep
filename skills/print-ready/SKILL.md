---
name: print-ready
description: Prepare an image as a print file at an exact physical size and DPI, for a poster, canvas, t-shirt, mug, sticker or a print-on-demand shop such as Printful, Printify, Redbubble or Gelato. Use when someone mentions printing, inches or centimetres, DPI, a print shop's file requirements, or a product to print on. Audits the image first, asks how to fit a different shape (crop, pad or AI extend), sets the DPI, and warns when the print will look soft.
---

# Print-ready

Turns an image into a print file: exact pixels for the print size and DPI, the right shape, sRGB colour (CMYK only on request), DPI written into the file. Plain code. It may enlarge past 4x for print, but only after the member sees the softness warning and the 100% crop.

`PLUGIN` is the folder two levels above this file. Follow `PLUGIN/references/run-steps.md` for setup, the audit, the okay, the check and the report. It is required reading before the first run.

## Choices to settle in the plan

- **Size and DPI.** Ask for the print size (inches, cm, or the shop's pixel size) and use 300 DPI unless they say otherwise. If they name a shop or product, read `references/pod-presets.md` (next to this file), give the figure with its check date, and suggest confirming it on the shop's product page.
- **Shape.** If the image's shape differs from the print's, always ask how to fit it, even if one option looks obvious:
  - **crop**: cut to the print's shape; say where (`--anchor center|top|bottom|left|right|x,y`), and check the audit notes so no face or text is cut.
  - **pad**: fit the whole image and fill the rest with a colour (`--pad-color #ffffff` or `transparent`).
  - **AI extend** (Codex only): the AI paints new edges; see below.
- **Past 4x.** If the script stops because the print needs more than 4x, give its numbers: the honest maximum at 300 DPI, the option of 120-150 DPI that Printful and Printify accept for large items, a smaller print, or going ahead (`--allow-over-4x`) with softness. Show the 100% crop before calling it done.
- **Format.** PNG by default; JPEG, TIFF or PDF on request or when the shop needs it. PNG keeps transparency; JPEG and PDF don't.
- **CMYK.** Only when the member asks. It needs the printer's CMYK profile file (.icc or .icm); ask them for it (`--cmyk-profile PATH`, output TIFF, JPEG or PDF). Most print-on-demand shops want sRGB, so mention that.

## Run

```
PY "PLUGIN/scripts/image_prep.py" print "IMAGE" --width-in 18 --height-in 24 --dpi 300 --fit crop --anchor center
PY "PLUGIN/scripts/image_prep.py" print "IMAGE" --width-px 4500 --height-px 5400 --dpi 300 --fit pad --pad-color transparent
```

Also `--width-cm/--height-cm`, `--format png|jpeg|tiff|pdf`, `--label NAME`.

Check: `PY "PLUGIN/scripts/verify.py" OUTPUT --original IMAGE --original-sha256 SHA --expect-width W --expect-height H --expect-dpi D --expect-format F`, plus `--max-mb` with the shop's limit and `--expect-mode CMYK` for CMYK.

## AI extend (Codex only)

When the member picks AI extend in Codex: tell them the AI redraw notes in `PLUGIN/references/gpt-image-2-prompting.md` first, then follow its "Extend to a new shape" prompt. Afterwards run `image_prep.py composite ORIGINAL AI_RESULT` so the original pixels stay untouched in the middle, then run `print` on the composite with the print size. In Claude Code, AI extend isn't available in v1: offer crop or pad.
