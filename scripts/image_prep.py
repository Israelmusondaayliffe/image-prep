#!/usr/bin/env python3
"""image-prep: plain-code image preparation.

  audit      IMAGE                         measure the image and write zoomed views for the AI to look at
  enhance    IMAGE --long-side N | --screen 1080p|1440p|4k
  print      IMAGE (--width-in/--height-in | --width-cm/--height-cm | --width-px/--height-px) [--dpi 300] [--fit crop|pad]
  vectorize  IMAGE [--colors N]
  convert    IMAGE --to png|jpeg|webp|tiff|pdf|heic|avif [--background #ffffff]
  composite  ORIGINAL AI_RESULT            put an AI-extended canvas back around the untouched original
  compare    A B [--focus x,y ...]         side-by-side 100% crops of two versions (code vs AI)

Outputs always go to an "image-prep" folder next to the original. Originals are never
changed. GPS and camera metadata are removed; the colour profile is kept.
Every command that writes an image re-opens it and checks it (verify.py) before it answers,
and writes a 100% before/after crop. Its JSON has "check": {"pass": ..., "crop_100": ...}.
Exit codes: 0 done and checked, 1 the check failed, 2 bad input,
3 the member must choose something first (message says what).
"""
import argparse
import io
import json
import os
import sys

try:
    from PIL import Image, ImageChops, ImageCms, ImageFilter, ImageOps, ImageStat
except ImportError:
    sys.exit("Pillow is not installed. Run setup_check.py (it explains how).")

from verify import run_check  # needs Pillow, so it comes after the check above

Image.MAX_IMAGE_PIXELS = 400_000_000  # big print files are legitimate here

SCREENS = {"1080p": (1920, 1080), "1440p": (2560, 1440), "4k": (3840, 2160)}
MAX_ENHANCE_FACTOR = 4.0
NEEDS_CHOICE = 3
# Codex sets CODEX_THREAD_ID in its shells; there, Enhance ends its report with this one-time offer.
REDRAW_OFFER = ("End your report by offering an AI redraw once. Before they answer, tell them it uses their Codex usage, "
                "faces and text may change, and the image is sent to OpenAI (references/gpt-image-2-prompting.md). "
                "Run it only after a yes.")


# ---------------------------------------------------------------- helpers
def fail(msg, code=2):
    print(json.dumps({"ok": False, "message": msg}))
    sys.exit(code)


def try_heif():
    try:
        import pillow_heif
        pillow_heif.register_heif_opener()
        return True
    except Exception:
        return False


def open_image(path):
    if not os.path.isfile(path):
        fail(f"File not found: {path}")
    if path.lower().endswith((".heic", ".heif")) and not try_heif():
        fail("This is a HEIC file and pillow-heif is not installed. Run: setup_check.py --install heic (ask first).")
    try_heif()
    try:
        im = Image.open(path)
        im.load()
    except Exception as e:
        fail(f"Could not open {path}: {e}")
    return im


def out_path(original, label, ext):
    here = os.path.dirname(os.path.abspath(original))
    # A file already inside an image-prep folder (an earlier result or an AI copy) stays there.
    folder = here if os.path.basename(here) == "image-prep" else os.path.join(here, "image-prep")
    os.makedirs(folder, exist_ok=True)
    stem = os.path.splitext(os.path.basename(original))[0]
    base = os.path.join(folder, f"{stem}_{label}")
    p, n = f"{base}.{ext}", 2
    while os.path.exists(p):
        p, n = f"{base}_{n}.{ext}", n + 1
    return p


SRGB = ImageCms.ImageCmsProfile(ImageCms.createProfile("sRGB"))


def srgb_bytes():
    return SRGB.tobytes()


def to_working(im):
    """Upright, 8-bit RGB/RGBA in sRGB. Returns (image, has_alpha, profile_note)."""
    im = ImageOps.exif_transpose(im) or im
    note = "none (treated as sRGB)"
    icc = im.info.get("icc_profile")
    has_alpha = im.mode in ("RGBA", "LA", "PA") or (im.mode == "P" and "transparency" in im.info)
    if im.mode in ("I;16", "I;16B", "I", "F"):
        im = im.point(lambda v: v / 256).convert("L") if im.mode != "F" else im.convert("L")
    target = "RGBA" if has_alpha else "RGB"
    if icc:
        try:
            src = ImageCms.ImageCmsProfile(io.BytesIO(icc))
            name = ImageCms.getProfileDescription(src).strip()
            note = name
            if "srgb" not in name.lower():
                base = im.convert("CMYK" if im.mode == "CMYK" else ("RGBA" if has_alpha else "RGB"))
                im = ImageCms.profileToProfile(base, src, SRGB, outputMode=target)
                note = f"{name} converted to sRGB"
        except Exception:
            note = "unreadable profile (treated as sRGB)"
    return im.convert(target), has_alpha, note


def sha256(path):
    import hashlib
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def alpha_used(im):
    if im.mode != "RGBA":
        return False
    return im.getchannel("A").getextrema()[0] < 255


def save(im, path, fmt, dpi=None, quality=92, icc=None, extra=None):
    kw = {}
    icc = icc if icc is not None else srgb_bytes()
    if fmt in ("PNG", "JPEG", "WEBP", "TIFF", "AVIF", "HEIF"):
        kw["icc_profile"] = icc
    if dpi:
        kw["dpi"] = (dpi, dpi)
    if fmt == "JPEG":
        kw.update(quality=quality, subsampling=0 if quality >= 90 else 2, optimize=True)
    elif fmt in ("WEBP", "AVIF", "HEIF"):
        kw.update(quality=quality)
    elif fmt == "PNG":
        kw.update(optimize=False, compress_level=6)
    elif fmt == "TIFF":
        kw.update(compression="tiff_lzw")
    elif fmt == "PDF":
        kw.update(resolution=float(dpi or 72))
        kw.pop("dpi", None)
    kw.update(extra or {})
    # No exif= argument: EXIF (GPS, camera, dates) is not written. Orientation was already applied.
    # Write beside the target, then rename, so a stopped run never leaves a half-written file.
    part = path + ".part"
    im.save(part, fmt, **kw)
    os.replace(part, path)
    return path


def finish(a, report, original, sha, reference=None, **expect):
    """Check the saved file, print one JSON answer, exit 1 if the check failed."""
    r = run_check(report["output"], original, sha, focus=getattr(a, "focus", None), reference=reference, **expect)
    report["ok"] = r["pass"]
    report["check"] = {k: r[k] for k in ("pass", "pixels", "dpi", "mode", "file_size_mb", "crop_100", "note")}
    report["check"]["failed"] = [c for c in r["checks"] if not c["pass"]]
    print(json.dumps(report, indent=2, default=str))
    sys.exit(0 if r["pass"] else 1)


def resize_lanczos(im, size):
    if im.mode == "RGBA":
        return im.convert("RGBa").resize(size, Image.LANCZOS).convert("RGBA")
    return im.resize(size, Image.LANCZOS)


def sharpen(im, factor, flat):
    if flat or factor <= 1.05:
        return im
    radius = round(min(1.0 + 0.45 * (factor - 1), 2.5), 2)
    percent = int(min(50 + 15 * factor, 110))
    rgb = im.convert("RGB") if im.mode == "RGBA" else im
    out = rgb.filter(ImageFilter.UnsharpMask(radius=radius, percent=percent, threshold=3))
    if im.mode == "RGBA":
        out.putalpha(im.getchannel("A"))
    return out


def gray_small(im, side=1024):
    g = im.convert("L")
    if max(g.size) > side * 2:
        g = g.copy()
        g.thumbnail((side * 2, side * 2), Image.BOX)
    return g


# ---------------------------------------------------------------- measures
# Label cut-offs, and what the 18 test images measured (12 AI images, 4 photos, 2 flat art):
# sharpness (variance of edges, image at most 2048 px): 58 to 1163; "soft" below 40 is a guess,
#   since no test image was soft. "sharp" above 250.
# noise (mean change from a 3 px median): flat art 0.02-0.05, photos and AI images 0.8-4.7;
#   "noisy" above 4 (one AI portrait at 4.7), "light grain" above 2.
# flat art: the 32 most common colours cover 85%+ of a thumbnail (flat art 0.997+), or 8 colours
#   redraw it within 4 (the AI flat graphic 3.4); photos 0.01-0.19 and 5.8 or more.
# compression: JPEG quality below 80 (estimated from its tables), or edges at the 8 px JPEG grid
#   more than 1.35x the others (clean files 0.96-1.23; the quality-55 test JPEG 1.32, caught by quality).
def measure(im, raw):
    g = gray_small(im)
    lap = g.filter(ImageFilter.Kernel((3, 3), [0, 1, 0, 1, -4, 1, 0, 1, 0], scale=1, offset=128))
    sharp = ImageStat.Stat(lap).var[0]
    med = g.filter(ImageFilter.MedianFilter(3))
    noise = ImageStat.Stat(ImageChops.difference(g, med)).mean[0]
    thumb = im.convert("RGB").resize((256, 256), Image.NEAREST)
    colours = thumb.getcolors(256 * 256)
    colours.sort(reverse=True)
    top32 = sum(c for c, _ in colours[:32]) / (256 * 256)
    small = im.convert("RGB").resize((256, 256), Image.BOX)
    q8 = small.quantize(8, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE).convert("RGB")
    q8_err = sum(ImageStat.Stat(ImageChops.difference(small, q8)).mean) / 3
    if top32 >= 0.85 or q8_err <= 4:
        kind = "flat art"
    elif top32 >= 0.6:
        kind = "textured flat art"
    else:
        kind = "photo or painted image"
    m = {
        "sharpness": round(sharp, 1),
        "sharpness_label": "soft" if sharp < 40 else ("sharp" if sharp > 250 else "normal"),
        "noise": round(noise, 2),
        "noise_label": "noisy" if noise > 4 else ("light grain" if noise > 2 else "clean"),
        "distinct_colours_in_thumbnail": len(colours),
        "top32_colour_share": round(top32, 3),
        "eight_colour_error": round(q8_err, 2),
        "looks_like": kind,
    }
    m.update(jpeg_damage(raw, g))
    return m


def jpeg_quality(raw):
    q = getattr(raw, "quantization", None)
    if not q or 0 not in q:
        return None
    std = [16, 11, 10, 16, 24, 40, 51, 61, 12, 12, 14, 19, 26, 58, 60, 55, 14, 13, 16, 24, 40, 57, 69, 56,
           14, 17, 22, 29, 51, 87, 80, 62, 18, 22, 37, 56, 68, 109, 103, 77, 24, 35, 55, 64, 81, 104, 113, 92,
           49, 64, 78, 87, 103, 121, 120, 101, 72, 92, 95, 98, 112, 100, 103, 99]
    table = list(q[0])
    scale = sum(table) * 100.0 / sum(std)
    quality = (200 - scale) / 2 if scale <= 100 else 5000 / scale
    return max(1, min(100, round(quality)))


def jpeg_damage(raw, g):
    q = jpeg_quality(raw) if (raw.format or "").upper() == "JPEG" else None
    w, h = g.size
    box = g.crop(((w - min(w, 512)) // 2, (h - min(h, 512)) // 2, (w + min(w, 512)) // 2, (h + min(h, 512)) // 2))
    px = box.load()
    bw, bh = box.size
    edge = inner = 0.0
    ne = ni = 0
    for y in range(0, bh, 2):
        for x in range(bw - 1):
            d = abs(px[x + 1, y] - px[x, y])
            if x % 8 == 7:
                edge += d
                ne += 1
            else:
                inner += d
                ni += 1
    block = (edge / ne) / max(inner / ni, 0.5) if ne and ni else 1.0
    damaged = (q is not None and q < 80) or block > 1.35
    return {"jpeg_quality_estimate": q, "blockiness": round(block, 2),
            "compression_label": "visible compression damage" if damaged else "no visible compression damage"}


def is_flat(im):
    return measure(im, im)["looks_like"] != "photo or painted image"


# ---------------------------------------------------------------- commands
def cmd_audit(a):
    raw = open_image(a.image)
    im, has_alpha, profile = to_working(raw)
    exif = raw.getexif()
    gps = bool(exif.get_ifd(0x8825)) if exif else False
    camera = bool(exif and (exif.get(0x010F) or exif.get(0x0110)))
    w, h = im.size
    dpi = raw.info.get("dpi")
    rep = {
        "ok": True,
        "file": os.path.abspath(a.image),
        "format": raw.format,
        "file_size_mb": round(os.path.getsize(a.image) / 1e6, 2),
        "sha256": sha256(a.image),
        "pixels": [w, h],
        "megapixels": round(w * h / 1e6, 2),
        "aspect": f"{w / h:.3f} ({'portrait' if h > w else 'landscape' if w > h else 'square'})",
        "dpi": [round(float(d)) for d in dpi] if dpi else None,
        "print_size_at_300dpi_in": [round(w / 300, 2), round(h / 300, 2)],
        "colour_mode_in_file": raw.mode,
        "colour_profile": profile,
        "transparency": "used" if alpha_used(im) else ("channel present, fully opaque" if has_alpha else "none"),
        "metadata": {"gps": gps, "camera": camera, "exif": bool(exif and len(exif))},
        "animated": bool(getattr(raw, "is_animated", False)),
    }
    rep.update(measure(im, raw))
    folder = os.path.join(os.path.dirname(os.path.abspath(a.image)), "image-prep", "_audit",
                          os.path.splitext(os.path.basename(a.image))[0])
    os.makedirs(folder, exist_ok=True)
    view = im.convert("RGB")
    over = view.copy()
    over.thumbnail((1600, 1600), Image.LANCZOS)
    over_p = os.path.join(folder, "whole.jpg")
    over.save(over_p, quality=90)
    tiles = []
    # Sections show detail near 100%. An image that whole.jpg already shows at full size needs none;
    # bigger ones get enough sections per side for each to be about 1200 px, at most 4x4.
    n = a.grid or (0 if max(w, h) <= 1600 else min(4, -(-max(w, h) // 1200)))
    tw, th = (-(-w // n), -(-h // n)) if n else (0, 0)
    for r in range(n):
        for c in range(n):
            box = (c * tw, r * th, min(w, (c + 1) * tw), min(h, (r + 1) * th))
            t = view.crop(box)
            if max(t.size) > 1200:  # keep each view small enough to read, still near 100%
                t.thumbnail((1200, 1200), Image.LANCZOS)
            p = os.path.join(folder, f"section_r{r + 1}c{c + 1}.png")
            t.save(p)
            tiles.append({"file": p, "box": box, "scale": round(t.size[0] / (box[2] - box[0]), 2)})
    rep["views"] = {"whole": over_p, "whole_scale": round(over.size[0] / w, 2), "sections": tiles}
    # Said here as well as in the skills: an agent reads this at the moment it decides what to do next.
    rep["next_step"] = "Show the member this audit and your plan, then end your turn and wait for their okay before you run anything."
    print(json.dumps(rep, indent=2))


def cmd_enhance(a):
    raw = open_image(a.image)
    sha = sha256(a.image)
    im, _, profile = to_working(raw)
    w, h = im.size
    if a.screen:
        bw, bh = SCREENS[a.screen]
        if h > w:
            bw, bh = bh, bw
        scale = min(bw / w, bh / h)
    elif a.long_side:
        scale = a.long_side / max(w, h)
    else:
        fail("Give --long-side or --screen (ask the member which size).")
    if scale <= 1.0:
        fail(f"The image is already {w}x{h}; that size would not enlarge it.")
    if scale > MAX_ENHANCE_FACTOR + 1e-6:
        fail(f"That needs x{scale:.2f}; Enhance stops at x4 (max {int(w * 4)}x{int(h * 4)} here). "
             "Offer x4, a smaller size, or Print-ready if it is for print.", NEEDS_CHOICE)
    m = measure(im, raw)
    flat = m["looks_like"] != "photo or painted image" if a.kind == "auto" else a.kind == "flat"
    steps = []
    work = im
    clean = a.clean
    if clean == "auto":
        clean = "deblock" if m["compression_label"].startswith("visible") else (
            "denoise" if m["noise_label"] == "noisy" else "none")
    if clean in ("deblock", "both"):
        work = work.filter(ImageFilter.GaussianBlur(0.6))
        steps.append("softened JPEG blocks (Gaussian 0.6 px)")
    if clean in ("denoise", "both"):
        work = Image.blend(work, work.filter(ImageFilter.MedianFilter(3)), 0.5)
        steps.append("reduced noise (median 3 px at 50%)")
    size = (max(1, round(w * scale)), max(1, round(h * scale)))
    work = resize_lanczos(work, size)
    steps.append(f"enlarged x{scale:.2f} with Lanczos to {size[0]}x{size[1]}")
    sharpened = sharpen(work, scale, flat or a.no_sharpen)
    if sharpened is not work:
        steps.append("sharpened edges (unsharp mask scaled to the enlargement)")
    work = sharpened
    label = a.label or (a.screen or (f"{a.long_side // 1024}k" if a.long_side % 1024 == 0 else f"{a.long_side}px"))
    fmt = (a.format or ("JPEG" if (raw.format or "") == "JPEG" else "PNG")).upper()
    if fmt == "JPEG" and work.mode == "RGBA":
        fail("This image has transparency and JPEG cannot keep it. Ask for PNG, or a background colour.", NEEDS_CHOICE)
    path = save(work, out_path(a.image, f"enhanced_{label}", "jpg" if fmt == "JPEG" else fmt.lower()), fmt,
                dpi=a.dpi, quality=95)
    exp = {"long_side": a.long_side} if a.long_side else {"width": size[0], "height": size[1]}
    finish(a, {"output": path, "size": list(size), "factor": round(scale, 3), "steps": steps,
               "colour_profile_in": profile, "kind": "flat art" if flat else "photo/painted",
               "note": "Code makes edges cleaner and crisper; it cannot invent detail that was never there.",
               **({"next_step": REDRAW_OFFER} if os.environ.get("CODEX_THREAD_ID") else {})},
           a.image, sha, work, fmt=fmt, dpi=a.dpi, **exp)


def point(s):
    """argparse type for x,y fractions such as 0.5,0.3."""
    try:
        x, y = (float(v) for v in s.split(","))
    except ValueError:
        raise argparse.ArgumentTypeError("use x,y fractions such as 0.5,0.3")
    if not (0 <= x <= 1 and 0 <= y <= 1):
        raise argparse.ArgumentTypeError("x and y must be between 0 and 1")
    return s


def parse_colour(s):
    from PIL import ImageColor
    try:
        return ImageColor.getrgb(s)
    except Exception:
        fail(f"Not a colour: {s}")


def anchor_box(w, h, tw, th, anchor):
    ax, ay = {"center": (0.5, 0.5), "top": (0.5, 0), "bottom": (0.5, 1), "left": (0, 0.5),
              "right": (1, 0.5)}.get(anchor, (None, None))
    if ax is None:
        try:
            ax, ay = (float(v) for v in anchor.split(","))
        except Exception:
            fail("--anchor must be center, top, bottom, left, right or x,y fractions like 0.5,0.3")
    x = round((w - tw) * ax)
    y = round((h - th) * ay)
    return (x, y, x + tw, y + th)


def target_pixels(a):
    if a.width_px and a.height_px:
        return a.width_px, a.height_px
    if a.width_in and a.height_in:
        return round(a.width_in * a.dpi), round(a.height_in * a.dpi)
    if a.width_cm and a.height_cm:
        return round(a.width_cm / 2.54 * a.dpi), round(a.height_cm / 2.54 * a.dpi)
    fail("Give the print size: --width-in/--height-in, --width-cm/--height-cm or --width-px/--height-px.")


def cmd_print(a):
    raw = open_image(a.image)
    sha = sha256(a.image)
    im, _, profile = to_working(raw)
    w, h = im.size
    tw, th = target_pixels(a)
    src_ratio, dst_ratio = w / h, tw / th
    if abs(src_ratio / dst_ratio - 1) > 0.01 and a.fit is None:
        fail(f"The image is {w}x{h} (ratio {src_ratio:.3f}) and the print is {tw}x{th} (ratio {dst_ratio:.3f}). "
             "Ask the member how to fit it: crop, pad, or AI extend.", NEEDS_CHOICE)
    if a.fit == "extend":
        fail("AI extend is not plain code. In Codex use the built-in image tool, then run "
             "'composite'. In Claude Code offer crop or pad instead.", NEEDS_CHOICE)
    steps = []
    work = im
    if a.fit == "crop" and abs(src_ratio / dst_ratio - 1) > 0.001:
        if src_ratio > dst_ratio:
            cw, ch = round(h * dst_ratio), h
        else:
            cw, ch = w, round(w / dst_ratio)
        box = anchor_box(w, h, cw, ch, a.anchor)
        work = work.crop(box)
        steps.append(f"cropped to {cw}x{ch} at {a.anchor} to match the print shape")
    if a.fit == "pad" and abs(src_ratio / dst_ratio - 1) > 0.001:
        scale = min(tw / w, th / h)
    else:
        scale = tw / work.size[0]
    if scale > MAX_ENHANCE_FACTOR + 1e-6 and not a.allow_over_4x:
        fail(f"This print needs x{scale:.2f} enlargement, beyond x4. It will look soft up close. "
             f"At 300 DPI the honest max is {w * 4 / 300:.1f}x{h * 4 / 300:.1f} in. Ask the member: "
             "smaller print, lower DPI for a large print (Printful/Printify accept 120-150 for large items), "
             "AI redraw first, or go ahead anyway (--allow-over-4x).", NEEDS_CHOICE)
    if a.fit == "pad" and abs(src_ratio / dst_ratio - 1) > 0.001:
        inner = (round(w * scale), round(h * scale))
        body = resize_lanczos(work, inner)
        body = sharpen(body, scale, is_flat(im))
        bg = parse_colour(a.pad_color) if a.pad_color != "transparent" else (0, 0, 0, 0)
        mode = "RGBA" if a.pad_color == "transparent" or body.mode == "RGBA" else "RGB"
        canvas = Image.new(mode, (tw, th), bg if mode == "RGB" else (bg + (255,) if len(bg) == 3 else bg))
        box = anchor_box(tw, th, inner[0], inner[1], a.anchor)
        canvas.paste(body, box[:2], body if body.mode == "RGBA" else None)
        work = canvas
        steps.append(f"enlarged x{scale:.2f} to {inner[0]}x{inner[1]} and padded with {a.pad_color} to {tw}x{th}")
    else:
        work = resize_lanczos(work, (tw, th)) if work.size != (tw, th) else work
        work = sharpen(work, scale, is_flat(im))
        steps.append(f"resized x{scale:.2f} with Lanczos to {tw}x{th}" + (", sharpened" if scale > 1.05 else ""))
    fmt = a.format.upper()
    icc = None
    if a.cmyk_profile:
        if fmt == "PNG":
            fail("PNG cannot hold CMYK. Use --format tiff, jpeg or pdf for CMYK.")
        prof = ImageCms.ImageCmsProfile(a.cmyk_profile)
        work = ImageCms.profileToProfile(work.convert("RGB"), SRGB, prof, outputMode="CMYK",
                                         renderingIntent=ImageCms.Intent.RELATIVE_COLORIMETRIC)
        icc = prof.tobytes()
        steps.append(f"converted to CMYK with {os.path.basename(a.cmyk_profile)}")
    if fmt in ("JPEG", "PDF") and work.mode == "RGBA":
        if alpha_used(work):
            fail("Transparency would be lost in JPEG/PDF. Ask for PNG or TIFF, or a background colour.", NEEDS_CHOICE)
        work = work.convert("RGB")
    ext = {"JPEG": "jpg", "TIFF": "tif"}.get(fmt, fmt.lower())
    label = a.label or f"print_{tw}x{th}_{a.dpi}dpi"
    path = save(work, out_path(a.image, label, ext), fmt, dpi=a.dpi, quality=95, icc=icc)
    warn = []
    if scale > MAX_ENHANCE_FACTOR:
        warn.append(f"Enlarged x{scale:.2f}, past x4: expect softness up close. Show the 100% crop before calling it done.")
    finish(a, {"output": path, "pixels": [tw, th], "dpi": a.dpi,
               "inches": [round(tw / a.dpi, 2), round(th / a.dpi, 2)], "factor": round(scale, 3),
               "steps": steps, "warnings": warn, "colour_profile_in": profile,
               "colour_out": "CMYK" if a.cmyk_profile else "sRGB"},
           a.image, sha, work, width=tw, height=th, dpi=a.dpi, fmt=fmt,
           mode="CMYK" if a.cmyk_profile else None, max_mb=a.max_mb)


def cmd_vectorize(a):
    try:
        import vtracer
    except ImportError:
        fail("vtracer is not installed. Run: setup_check.py --install vectorize (ask first).")
    raw = open_image(a.image)
    sha = sha256(a.image)
    im, _, _ = to_working(raw)
    m = measure(im, raw)
    if m["looks_like"] == "photo or painted image" and not a.force:
        fail("This looks like a photo or painted image, not flat art. Tracing it gives a blotchy SVG. "
             "Suggest Print-ready for a sharp, large raster instead.", NEEDS_CHOICE)
    steps = []
    if m["looks_like"] == "textured flat art":
        steps.append("note: textured art, so texture is traced as many small shapes")
    thumb = im.convert("RGB").resize((256, 256), Image.NEAREST)
    counts = sorted(thumb.getcolors(65536), reverse=True)
    dominant = [c for n, c in counts if n >= 256 * 256 * 0.002][:24]
    coverage = sum(n for n, c in counts if c in dominant) / (256 * 256)
    rgb = im.convert("RGB")
    if a.colors:
        rgb = rgb.quantize(a.colors, method=Image.Quantize.MEDIANCUT, kmeans=4, dither=Image.Dither.NONE).convert("RGB")
        steps.append(f"simplified to {a.colors} colours (member's choice)")
        mode = "colours"
    elif coverage >= 0.9 and len(dominant) >= 2:
        pal = Image.new("P", (1, 1))
        flat = [v for c in dominant for v in c]
        pal.putpalette(flat + flat[:3] * (256 - len(dominant)))
        mode = "palette"
    else:
        mode = "native"
        steps.append("traced at full detail (no clear flat palette)")
    if mode != "native" and max(rgb.size) < 1200:
        f = 2 if max(rgb.size) >= 600 else 3
        rgb = rgb.resize((rgb.size[0] * f, rgb.size[1] * f), Image.LANCZOS if mode == "palette" else Image.NEAREST)
        steps.append(f"enlarged x{f} first so curves trace smoothly")
    if mode == "palette":
        rgb = rgb.quantize(palette=pal, dither=Image.Dither.NONE).convert("RGB")
        steps.append(f"snapped to its {len(dominant)} flat colours")
    if im.mode == "RGBA":
        alpha = im.getchannel("A").resize(rgb.size, Image.LANCZOS).point(lambda v: 255 if v >= 128 else 0)
        rgb = rgb.convert("RGBA")
        rgb.putalpha(alpha)
    colours = a.colors or (len(dominant) if mode == "palette" else None)
    cfg = vtracer.Config(hierarchical="stacked", mode="spline", filter_speckle=a.speckle)
    buf = io.BytesIO()
    rgb.save(buf, "PNG")
    svg = cfg.convert_bytes(buf.getvalue(), "png")
    # Make the SVG open at the original image's size while keeping every traced detail.
    w0, h0 = im.size
    ww, hh = rgb.size
    import re
    svg = re.sub(r'<svg([^>]*?)width="[^"]*" height="[^"]*"',
                 lambda mo: f'<svg{mo.group(1)}width="{w0}" height="{h0}" viewBox="0 0 {ww} {hh}"', svg, count=1)
    path = out_path(a.image, "vector", "svg")
    with open(path + ".part", "w", encoding="utf-8") as f:
        f.write(svg)
    os.replace(path + ".part", path)
    steps.append("traced shapes with VTracer (spline mode)")
    finish(a, {"output": path, "paths": svg.count("<path"), "colours": colours,
               "size_kb": round(os.path.getsize(path) / 1024, 1), "steps": steps}, a.image, sha, fmt="SVG")


FORMATS = {"png": ("PNG", "png", True), "jpeg": ("JPEG", "jpg", False), "jpg": ("JPEG", "jpg", False),
           "webp": ("WEBP", "webp", True), "tiff": ("TIFF", "tif", True), "tif": ("TIFF", "tif", True),
           "pdf": ("PDF", "pdf", False), "heic": ("HEIF", "heic", True), "avif": ("AVIF", "avif", True)}


def cmd_convert(a):
    fmt, ext, keeps_alpha = FORMATS[a.to]
    if fmt == "HEIF" and not try_heif():
        fail("HEIC needs pillow-heif. Run: setup_check.py --install heic (ask first).")
    if fmt == "AVIF":
        from PIL import features
        if not features.check("avif"):
            fail("This Pillow has no AVIF support. Run: setup_check.py --install core to get a current Pillow.")
    raw = open_image(a.image)
    sha = sha256(a.image)
    notes = []
    if getattr(raw, "is_animated", False):
        notes.append("Animated file: only the first frame was converted.")
    im, _, profile = to_working(raw)
    if im.mode == "RGBA" and not keeps_alpha:
        if alpha_used(im):
            if not a.background:
                fail(f"This image has transparency and {fmt} cannot keep it. Ask the member for a background "
                     "colour (for example white #ffffff), or a format that keeps transparency (PNG, WebP, TIFF, AVIF).",
                     NEEDS_CHOICE)
            bg = Image.new("RGB", im.size, parse_colour(a.background))
            bg.paste(im, mask=im.getchannel("A"))
            im = bg
            notes.append(f"Transparent areas filled with {a.background}.")
        else:
            im = im.convert("RGB")
    dpi = a.dpi or (round(float(raw.info["dpi"][0])) if raw.info.get("dpi") else None)
    if not dpi and fmt in ("TIFF", "PDF"):
        dpi = 72  # these formats always store a resolution; 72 is the neutral screen value
    q = a.quality or {"JPEG": 92, "WEBP": 90, "AVIF": 80, "HEIF": 85}.get(fmt, 92)
    path = save(im, out_path(a.image, f"converted", ext), fmt, dpi=dpi, quality=q)
    finish(a, {"output": path, "format": fmt, "pixels": list(im.size), "quality": q,
               "colour_profile_in": profile, "notes": notes, "size_kb": round(os.path.getsize(path) / 1024, 1),
               "original_kb": round(os.path.getsize(a.image) / 1024, 1)},
           a.image, sha, im, width=im.size[0], height=im.size[1], fmt=fmt,
           dpi=a.dpi if fmt in ("PNG", "JPEG", "TIFF") else None)


def cmd_composite(a):
    """Lay the untouched original back over an AI-extended canvas so the original area stays pixel-identical."""
    orig, _, _ = to_working(open_image(a.original))
    sha = sha256(a.original)
    ai, _, _ = to_working(open_image(a.ai_result))
    tw, th = ai.size
    scale = min(tw / orig.size[0], th / orig.size[1])
    if a.scale:
        scale = a.scale
    inner = (round(orig.size[0] * scale), round(orig.size[1] * scale))
    body = resize_lanczos(orig, inner)
    box = anchor_box(tw, th, inner[0], inner[1], a.anchor)
    mask = Image.new("L", inner, 255)
    feather = max(2, round(min(inner) * 0.01))
    mask = ImageOps.expand(Image.new("L", (inner[0] - 2 * feather, inner[1] - 2 * feather), 255), feather, 0)
    mask = mask.filter(ImageFilter.GaussianBlur(feather / 2))
    out = ai.convert("RGB")
    out.paste(body.convert("RGB"), box[:2], mask)
    path = save(out, out_path(a.original, "extended", "png"), "PNG")
    finish(a, {"output": path, "pixels": [tw, th], "original_area": box,
               "note": "Original pixels kept inside the original area; only the new edges come from AI."},
           a.original, sha, out, width=tw, height=th, fmt="PNG")


def cmd_compare(a):
    """Side-by-side 100% crops of two versions (code vs AI) at the same spot, for the member to pick."""
    ims = [to_working(open_image(p))[0].convert("RGB") for p in a.images]
    w, h = ims[0].size
    ims = [im if im.size == (w, h) else resize_lanczos(im, (w, h)) for im in ims]
    cs = min(a.crop, w, h)
    sheets = []
    for i, spot in enumerate(a.focus or ["0.5,0.5"]):
        fx, fy = (float(v) for v in spot.split(","))
        x0 = max(0, min(w - cs, round(fx * w) - cs // 2))
        y0 = max(0, min(h - cs, round(fy * h) - cs // 2))
        sheet = Image.new("RGB", (cs * len(ims) + 10 * (len(ims) - 1), cs), (255, 255, 255))
        from PIL import ImageDraw, ImageFont
        for j, im in enumerate(ims):
            tile = im.crop((x0, y0, x0 + cs, y0 + cs))
            d = ImageDraw.Draw(tile)
            d.rectangle((0, 0, cs, 24), fill=(0, 0, 0))
            try:
                font = ImageFont.load_default(size=15)
            except TypeError:
                font = ImageFont.load_default()
            d.text((6, 4), (a.labels[j] if a.labels and j < len(a.labels) else os.path.basename(a.images[j]))[:60],
                   fill=(255, 255, 255), font=font)
            sheet.paste(tile, (j * (cs + 10), 0))
        p = out_path(a.images[0], f"compare_{i + 1}", "png")
        sheet.save(p)
        sheets.append(p)
    print(json.dumps({"ok": True, "sheets": sheets, "note": "Crops are at 100% of the first image's size."}))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)

    p = sub.add_parser("audit")
    p.add_argument("image")
    p.add_argument("--grid", type=int, help="sections per side for zoomed views (default: sized to the image)")

    p = sub.add_parser("enhance")
    p.add_argument("image")
    p.add_argument("--long-side", type=int)
    p.add_argument("--screen", choices=list(SCREENS))
    p.add_argument("--clean", choices=["auto", "none", "deblock", "denoise", "both"], default="auto")
    p.add_argument("--kind", choices=["auto", "photo", "flat"], default="auto")
    p.add_argument("--no-sharpen", action="store_true")
    p.add_argument("--format", choices=["png", "jpeg", "tiff", "webp"])
    p.add_argument("--dpi", type=int)
    p.add_argument("--label")
    p.add_argument("--focus", type=point, help="x,y fractions: centre of the 100%% check crop (a face or text from the audit)")

    p = sub.add_parser("print")
    p.add_argument("image")
    for k in ("width_in", "height_in", "width_cm", "height_cm"):
        p.add_argument("--" + k.replace("_", "-"), type=float)
    p.add_argument("--width-px", type=int)
    p.add_argument("--height-px", type=int)
    p.add_argument("--dpi", type=int, default=300)
    p.add_argument("--fit", choices=["crop", "pad", "extend"])
    p.add_argument("--anchor", default="center")
    p.add_argument("--pad-color", default="#ffffff")
    p.add_argument("--allow-over-4x", action="store_true")
    p.add_argument("--format", choices=["png", "jpeg", "tiff", "pdf"], default="png")
    p.add_argument("--max-mb", type=float, help="the shop's file size limit")
    p.add_argument("--cmyk-profile", help="path to a CMYK .icc/.icm file (only when the member asks for CMYK)")
    p.add_argument("--label")
    p.add_argument("--focus", type=point, help="x,y fractions: centre of the 100%% check crop (a face or text from the audit)")

    p = sub.add_parser("vectorize")
    p.add_argument("image")
    p.add_argument("--colors", type=int)
    p.add_argument("--speckle", type=int, default=4)
    p.add_argument("--force", action="store_true")
    p.add_argument("--focus", type=point, help="x,y fractions: centre of the 100%% check crop (a face or text from the audit)")

    p = sub.add_parser("convert")
    p.add_argument("image")
    p.add_argument("--to", required=True, choices=list(FORMATS))
    p.add_argument("--background")
    p.add_argument("--quality", type=int)
    p.add_argument("--dpi", type=int)
    p.add_argument("--focus", type=point, help="x,y fractions: centre of the 100%% check crop (a face or text from the audit)")

    p = sub.add_parser("composite")
    p.add_argument("original")
    p.add_argument("ai_result")
    p.add_argument("--anchor", default="center")
    p.add_argument("--scale", type=float)
    p.add_argument("--focus", type=point, help="x,y fractions: centre of the 100%% check crop (a face or text from the audit)")

    p = sub.add_parser("compare")
    p.add_argument("images", nargs="+")
    p.add_argument("--focus", type=point, action="append", help="x,y fractions; repeat for face and text spots")
    p.add_argument("--labels", nargs="+")
    p.add_argument("--crop", type=int, default=600)

    a = ap.parse_args()
    {"compare": cmd_compare, "audit": cmd_audit, "enhance": cmd_enhance, "print": cmd_print, "vectorize": cmd_vectorize,
     "convert": cmd_convert, "composite": cmd_composite}[a.cmd](a)


if __name__ == "__main__":
    main()
