---
name: vectorize
description: Trace flat artwork into a scalable SVG vector with plain code. Use when someone asks for an SVG or a vector, or to vectorize or trace a logo, icon, sticker design, lettering, clip art or other flat-colour art so it scales to any size without blur. Flat art only: photos and detailed paintings go to Print-ready.
---

# Vectorize

Traces with VTracer. Photos and painted images trace badly, so they go to Print-ready for a large sharp raster instead.

`PLUGIN` is the folder two levels above this file. Read `PLUGIN/references/run-steps.md` before the first run: it covers setup, the audit, the okay and the report. Vectorize also needs `setup_check.py --install vectorize` (ask first).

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

The check draws the SVG back and compares it with the original. Report the path count and file size: Printify refuses SVGs over 20,000 paths, and Printful and Printify cap SVG files at 20 MB.
