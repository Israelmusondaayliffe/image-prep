---
name: vectorize
description: Turn flat artwork into a scalable SVG vector file by tracing it with plain code. Use when someone asks for an SVG, a vector, "vectorize" or "trace" a logo, icon, sticker design, lettering, clip art or other flat-colour artwork, or wants art that scales to any size without blur. Flat art only; photos and detailed paintings are pointed to Print-ready instead.
---

# Vectorize

Traces flat artwork (logos, icons, lettering, flat-colour illustrations) into an SVG with VTracer. Plain code, no AI. Photos and painted images trace badly, so they go to Print-ready for a large sharp raster instead.

`PLUGIN` is the folder two levels above this file. Follow `PLUGIN/references/run-steps.md` for setup, the audit, the okay, the check and the report. It is required reading before the first run. Vectorize also needs `setup_check.py --install vectorize` (ask first).

## Decide from the audit

- `looks_like: flat art`: good candidate. The script snaps the art to its own flat colours and traces clean shapes.
- `looks_like: textured flat art` (crayon, paper grain, brush texture): it traces, but the texture becomes thousands of small shapes and a large file. Offer `--colors N` (for example 2-6) to simplify to clean flat colours, and say that removes the texture.
- `looks_like: photo or painted image`: the script stops (exit 3). Tell the member why and offer Print-ready. Use `--force` only if they still want it after hearing that.
- Text in the art is traced as shapes, not editable text. Say so when the audit found text.

## Run

```
PY "PLUGIN/scripts/image_prep.py" vectorize "IMAGE"
PY "PLUGIN/scripts/image_prep.py" vectorize "IMAGE" --colors 4
```

`--speckle N` (default 4) drops specks smaller than N pixels.

Check: `PY "PLUGIN/scripts/verify.py" OUTPUT.svg --original IMAGE --original-sha256 SHA --expect-format SVG`. It draws the SVG back (with resvg-py) and compares it with the original; a mean difference above 12 fails. Show the 100% crop, and mention the path count and file size (Printify refuses SVGs over 20,000 paths, Printful and Printify cap SVG files at 20 MB).
