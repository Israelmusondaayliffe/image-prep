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

1. `PY "PLUGIN/scripts/image_prep.py" audit "IMAGE"` gives the measurements: size, DPI, colour mode and profile, sharpness, noise, compression damage, transparency, GPS and camera data, and flat art or photo.
2. Look at the image yourself: open `whole.jpg`, then every `section_*.png` it lists. Sections are close to 100% views; an image small enough for `whole.jpg` to show at full size has none. Note, with where they are:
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

## 3. Run and check

Run the skill's command with the agreed settings. Add `--focus x,y` (fractions of the width and height) to aim the 100% check crop at the face or text you noted, or at the finest edge when there is neither.

The command re-opens what it saved and checks it before it answers: size, DPI, format, colour profile, no GPS or camera data, the original unchanged, and the saved pixels the same as what was made. The exit code says what happened:

- **0**: done and checked. Show the member `check.crop_100` (before on the left, after on the right).
- **1**: the check failed. `check.failed` lists what. Tell the member, and leave the job open.
- **2**: bad input. Fix the command or tell the member.
- **3**: the member must choose something. Pass the message on in plain words and wait.

For a file made another way, such as an AI redraw, check it by hand: `PY "PLUGIN/scripts/verify.py" "OUTPUT" --original "IMAGE"` with the `--expect-*` flags for what was asked.

## 4. Report

Lead with the result: file name and where it is, pixels and format (and DPI for print files), and what was done in one line. Then the 100% crop. Then anything the member should know (softness past x4, transparency filled, colours that will shift in CMYK).

## Batches

One image at a time by default. If the member asks for a batch: run one sample through all the steps, get their okay on it, then apply the same settings to the rest. Report a short table (file, result, pass/fail) and list any that failed.

## Always

- The original stays where it is, as it is. Outputs go in `image-prep/` next to it.
- Outputs carry the colour profile and no GPS or camera data. The scripts do this.
- A result is done only when its check passed.
