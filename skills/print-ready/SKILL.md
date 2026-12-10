---
name: print-ready
description: Print file at an exact physical size and DPI, for a poster, canvas, t-shirt, mug, sticker or a print-on-demand shop such as Printful, Printify, Redbubble or Gelato. Use when someone mentions printing, inches or centimetres, DPI, a print shop's file rules, or a product to print on. Asks how to fit a different shape (crop, pad or AI extend) and warns when the print will look soft.
---

# Print-ready

Print-ready may enlarge past 4x, but only after the member sees the softness warning and the 100% crop.

`PLUGIN` is the folder two levels above this file. Read `PLUGIN/references/run-steps.md` before the first run: it covers setup, the audit, the okay and the report.

**Wait for the okay.** Run the setup check and the audit, then show the audit and the plan and stop, even when the ask already gives every detail. Make no output file and install nothing until the member says okay. The ask itself is not the okay: ending your turn with the audit and the plan is the correct next step here, not an early stop. Do every step with image-prep's scripts. When a library is missing, ask to install it with `setup_check.py`. Never use other tools or your own code to get around a missing library or a limit a script sets.

## Choices to settle in the plan

- **Size and DPI.** Ask for the print size (inches, cm, or the shop's pixel size) and use 300 DPI unless they say otherwise. If they name a shop or product, read `references/pod-presets.md` (next to this file), give the figure with its check date, and suggest confirming it on the shop's product page.
- **Shape.** If the image's shape differs from the print's, always ask how to fit it, even if one option looks obvious:
  - **crop**: cut to the print's shape; say where (`--anchor center|top|bottom|left|right|x,y`), and check the audit notes so no face or text is cut.
  - **pad**: fit the whole image and fill the rest with a colour (`--pad-color #ffffff` or `transparent`).
  - **AI extend** (Codex only): the AI paints new edges; see below.
- **Past 4x.** If the script stops because the print needs more than 4x, give its numbers: the honest maximum at 300 DPI, the option of 120-150 DPI that Printful and Printify accept for large items, a smaller print, or going ahead (`--allow-over-4x`) with softness. Show the 100% crop before calling it done.
- **Format.** PNG by default; JPEG, TIFF or PDF on request or when the shop needs it. PNG keeps transparency; JPEG and PDF don't.
- **CMYK.** Only when the member asks. It needs the printer's CMYK profile file (.icc or .icm); ask them for it (`--cmyk-profile PATH`, output TIFF, JPEG or PDF). TIFF and JPEG carry the profile inside the file; PDF holds the converted CMYK values without it, so choose TIFF or JPEG when the shop wants the profile embedded. Most print-on-demand shops want sRGB, so mention that.

## Run

```
PY "PLUGIN/scripts/image_prep.py" print "IMAGE" --width-in 18 --height-in 24 --dpi 300 --fit crop --anchor center
PY "PLUGIN/scripts/image_prep.py" print "IMAGE" --width-px 4500 --height-px 5400 --dpi 300 --fit pad --pad-color transparent
```

Also `--width-cm/--height-cm`, `--format png|jpeg|tiff|pdf`, `--label NAME`, and `--max-mb N` with the shop's file size limit so the check holds the file to it.

## AI extend (Codex only)

When the member picks AI extend in Codex: tell them the AI redraw notes in `PLUGIN/references/gpt-image-2-prompting.md` and get a yes before the first image-tool call (the image leaving the computer cannot be undone), then follow its "Extend to a new shape" prompt. Afterwards run `image_prep.py composite ORIGINAL AI_RESULT` so the original pixels stay untouched in the middle, then run `print` on the composite with the print size. In Claude Code, AI extend isn't available in v1: offer crop or pad.
