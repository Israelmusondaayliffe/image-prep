# image-prep

Prepare images with plain code, inside Claude Code or Codex. Tell the agent what you want ("make this 4K", "make this print-ready for an 18x24 poster", "turn this logo into an SVG", "convert this HEIC to JPG") and image-prep does it with Python and Pillow: no apps to install, no AI model downloads.

Every run goes the same way:

1. **Audit.** Code measures the image (size, DPI, colour profile, sharpness, noise, JPEG damage, transparency, location data), and the agent looks at the whole image and at zoomed sections for faces, text, fine edges and flaws.
2. **Plan.** You see a short audit and the plan, and nothing runs until you say okay.
3. **Run.** The result goes in an `image-prep/` folder next to your original, with a descriptive name (`portrait_enhanced_4k.png`). Your original is never changed.
4. **Check.** Every command reads its result back before it answers: what was asked (pixel size, and DPI and format where you set them), the colour profile, no location or camera data, your original unchanged, and the saved pixels the same as what was made (exactly, for PNG and TIFF). It also makes a 100% before/after crop for you to look at. If anything misses, the agent tells you and does not call it done.

**In Codex these steps are not always followed.** Codex's own instructions tell it to keep going until a job is finished and not to stop for routine approvals. In tests on 2026-12-09 Codex picked the right skill every time, but a request that already settled every choice ("make this 2K") ran straight after the audit, and runs that hit a limit or a missing library sometimes worked around it with its own code instead of asking (an 8x enlargement, its own SVG tracer, `sips` or FFmpeg for HEIC): 4 of 10 such runs before version 1.1.7, and 1 of 6 after it. Results made that way skip image-prep's limits and checks, and `sips` keeps a photo's location data. Claude Code followed every step in the same tests.

## The four skills

| Skill | What it does | Use it for |
|---|---|---|
| **Enhance** | Enlarges up to 4x to a long side (2K = 2048 px, 4K = 4096 px) or a screen size (1080p, 1440p, 4K), cleans JPEG blocks and noise when the audit finds them, sharpens edges. | ChatGPT or Midjourney images, photos, screenshots for screens and sharing |
| **Print-ready** | Exact print size and DPI (300 by default), asks how to fit a different shape (crop, pad, or AI extend in Codex), sRGB by default, CMYK with your printer's profile on request. Includes dated presets for Printful, Printify, Redbubble and Gelato. | Posters, canvas, t-shirts, mugs, stickers, print-on-demand shops |
| **Vectorize** | Traces flat artwork into an SVG with VTracer, then draws the SVG back and compares it with the original. | Logos, icons, lettering, flat-colour illustrations (not photos) |
| **Convert** | Changes the format only: PNG, JPEG, WebP, TIFF, PDF, HEIC, AVIF. Asks for a background colour when transparency would be lost. | Format changes |

You don't pick a skill; the agent picks it from what you ask. You can also name one: `/image-prep:enhance` in Claude Code, `$enhance` in Codex.

## What plain code can and can't do

Plain code enlarges with Lanczos resampling and sharpens edges. Results are clean and crisp, but **code can't invent detail that was never in the image**: a blurry face stays a blurry face, just bigger and cleaner. Enhance stops at 4x for that reason. Print-ready can go further for large prints, but only after it shows you a 100% crop and tells you the honest maximum print size.

## Optional AI redraw (Codex only in v1)

In Codex, you can ask for an AI redraw with GPT Image 2 (Codex's built-in image tool) after the code result, for example "also do an AI redraw". Codex seldom offers it on its own. When you ask, it gives you these notes and waits for your yes before it sends the image (2 of 2 runs in tests, version 1.1.8). The same goes for AI extend in Print-ready:

- it uses your Codex usage (image generation is not on the Free plan and uses limits faster than text),
- faces and text may change, because the model redraws the image rather than enlarging it,
- the image is sent to OpenAI.

The code version is always kept. You see both side by side, with close-up crops of faces and text, and you pick. The plugin ships its own GPT Image 2 prompting guide (`references/gpt-image-2-prompting.md`).

**In Claude Code**, v1 is code only. Reaching Codex's image tool from Claude Code is planned for a later version, once a real test proves it works.

## Install

### Claude Code

```
claude plugin marketplace add Israelmusondaayliffe/image-prep
claude plugin install image-prep@image-prep
```

Or inside Claude Code: `/plugin marketplace add Israelmusondaayliffe/image-prep`, then `/plugin install image-prep@image-prep`.

### Codex

```
codex plugin marketplace add Israelmusondaayliffe/image-prep
codex plugin add image-prep@image-prep
```

### Check it installed

`claude plugin list` or `codex plugin list` should show `image-prep@image-prep` as enabled. Start a new session in either app, then give it an image. To try a copy you downloaded, use its folder path in place of `Israelmusondaayliffe/image-prep`.

## What gets installed, and when

image-prep checks your computer first and installs only what a job needs, after you say okay:

| What | Why | Size |
|---|---|---|
| Python 3.9 or newer | Runs the scripts. Only if you have no Python at all; the agent looks for an existing one first. Your computer may ask for your own password during this install; typing it is yours to do. | Varies by system |
| [Pillow](https://pypi.org/project/pillow/) | Every skill | about 22 MB |
| [vtracer](https://pypi.org/project/vtracer/) and [resvg-py](https://pypi.org/project/resvg-py/) | Vectorize only | about 6 MB |
| [pillow-heif](https://pypi.org/project/pillow-heif/) | HEIC files only | about 26 MB |

If your Python already has these libraries, image-prep uses it and installs nothing. Otherwise the libraries go into image-prep's own private Python environment in `~/.image-prep`, shared by Claude Code and Codex, so nothing else on your computer changes. The setup result is saved, checked quickly each session, and fully rechecked when you ask ("recheck image-prep setup").

## What lands next to your image

- `image-prep/`: your results, named for what was done.
- `image-prep/_audit/` and `image-prep/_checks/`: the zoomed views from the audit and the 100% before/after crops. Safe to delete once you're happy.

## Privacy

- Results have GPS location and camera data removed; the colour profile is kept.
- Code runs on your computer. Nothing leaves it unless you say yes to an AI redraw in Codex.

## For developers

- `scripts/image_prep.py`: `audit`, `enhance`, `print`, `vectorize`, `convert`, `composite`, `compare`. Exit code 0 done and checked, 1 check failed, 2 bad input, 3 needs a choice from you.
- `scripts/verify.py`: the read-back check and 100% crop. The commands run it themselves; run it by hand for a file made another way. Its limits, and what the author's 18 test images measured against them, are written beside each number (6 of those images are in `tests/images`).
- `scripts/setup_check.py`: standard library only.
- `tests/run_checks.py` runs every skill on the test images, converts to every format, and fails if any check fails; GitHub runs it on every push. `tests/requests.json` holds the routing test set.

## Test image credits

`tests/images/photo_astronaut.png` (NASA, public domain), `photo_coffee.png` (Rachel Michetti, CC0) and `photo_cat.png` (Stefan van der Walt, CC0) come from scikit-image's sample data. `photo_coffee_small_q55.jpg` is a small, heavily compressed copy of the coffee photo. The flat art test images were made for this repo.

## License

MIT. See [LICENSE](LICENSE).
