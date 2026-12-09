# How every image-prep run goes

Every skill follows these steps. `PLUGIN` means the image-prep plugin folder: the folder two levels above the skill's `SKILL.md`, which holds `scripts/` and `references/`. Quote paths that contain spaces.

## 1. Setup check (first run of a session)

Run `python3 "PLUGIN/scripts/setup_check.py" --quick`. On Windows try `py -3`, then `python`.

- **Python is not found at all.** Look for every name first (`python3`, `python`, `py -3`) so you never install a second copy. If none exists, tell the member image-prep needs Python 3.9 or newer, and ask once whether you may install it:
  - macOS: `brew install python` if Homebrew is present, otherwise the installer from python.org.
  - Windows: `winget install Python.Python.3.12`.
  - Linux: the system package manager (for example `sudo apt install python3 python3-venv`).
  Say that their computer may ask for their own password during the install, and that typing it is theirs to do.
- **Pillow is missing.** Ask once: "image-prep needs the Pillow image library (about 22 MB). I'll install it in image-prep's own private folder, so nothing else on your computer changes. Okay?" On yes run `setup_check.py --install core`.
- **Vectorize** also needs `--install vectorize` (vtracer and resvg-py, about 6 MB). **HEIC** needs `--install heic` (pillow-heif, about 26 MB). Ask before each, only when the job needs it.
- From then on run every script with the Python the check prints after "Run image-prep scripts with". Call it `PY` below.
- A full recheck happens when the member asks (`setup_check.py` with no flag) or when `--quick` says the saved result no longer holds.

**AI redraw availability.** In Codex, the built-in image tool is there. In Claude Code, image-prep v1 is code only. If the check shows `Codex notice: not shown yet` and an AI redraw would help this image (it is soft or low on detail, has a damaged face or text, or the enlargement is more than x2), say once: "Plain code handles this fully here. If you want an AI redraw as well, open the same image with image-prep in Codex." Then run `setup_check.py --mark-codex-noticed` and do not raise it again.

## 2. Audit the image, every time

1. `PY "PLUGIN/scripts/image_prep.py" audit "IMAGE"` gives the measurements (size, DPI, colour mode and profile, sharpness, noise, compression damage, transparency, GPS/camera data, flat art or photo) and a `sha256` of the original. Keep that `sha256`: it is the `SHA` in the check step.
2. Look at the image yourself: open `whole.jpg`, then every `section_*.png` it lists. These are close to 100% views. Note, with the section they're in:
   - faces (eyes, skin, teeth), hands
   - text, logos, numbers: copy the exact words
   - fine edges: hair, fur, thin lines, lettering
   - flaws: noise, JPEG blocks, banding, halos, smears, AI artifacts (extra fingers, melted text)
3. Show the member a short audit and the plan, then wait for their okay. Keep it to about eight lines:

   ```
   Audit: 1024x1536 PNG, sRGB, no transparency, clean, slightly soft. Face in the centre, text "OPEN DAILY" top left.
   Plan: Enhance to 4K long side (2731x4096, x2.67), light sharpening, no clean-up needed.
   Output: image-prep/portrait_enhanced_4k.png next to the original. The original is not touched.
   Note: code makes edges crisper; it can't add detail that isn't there.
   Okay to go?
   ```

   If the member's ask is missing a choice the skill needs (size, DPI, how to fit a new shape, background colour), ask it in the same message.

## 3. Run

Run the skill's command with the agreed settings. Exit code 3 means the script needs the member to choose something: pass its message on in plain words and wait. Exit code 2 means bad input: fix the command or tell the member.

## 4. Check, every time

```
PY "PLUGIN/scripts/verify.py" "OUTPUT" --original "IMAGE" --original-sha256 SHA [the --expect-* flags for what was asked]
```

Use `--focus x,y` (fractions of the width and height) to aim the 100% crop at the face or text you noted in the audit, or at the finest edge when there is neither; without it the busiest spot is used. Show the member the `crop_100` image (before on the left, after on the right).

If any check fails, say which and do not call the job done.

## 5. Report

Lead with the result: file name and where it is, pixels and format (and DPI for print files), and what was done in one line. Then the 100% crop. Then anything the member should know (softness past x4, transparency filled, colours that will shift in CMYK).

## Batches

One image at a time by default. If the member asks for a batch: run one sample through all the steps, get their okay on it, then apply the same settings to the rest, checking each. Report a short table (file, result, pass/fail) and list any that failed.

## Never

- Never write over or move the original. Outputs go in `image-prep/` next to it.
- Never keep GPS or camera data in outputs. The scripts drop it and keep the colour profile.
- Never call a result done when the check failed or was skipped.
