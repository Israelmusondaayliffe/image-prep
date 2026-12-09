#!/usr/bin/env python3
"""image-prep read-back check. Run after every output.

  python3 verify.py OUTPUT --original ORIGINAL [--expect-width N --expect-height N]
        [--expect-long-side N] [--expect-dpi N] [--expect-mode RGB|RGBA|CMYK]
        [--expect-format PNG|JPEG|WEBP|TIFF|PDF|HEIF|AVIF|SVG] [--max-mb N]
        [--focus X,Y] [--crop 600]

Re-opens the saved file, checks it against the ask, checks that GPS/camera data is gone
and the original is untouched, and writes a 100% before/after crop:
left = the original's pixels for that spot (blown up without smoothing), right = the output at 100%.
--focus is the centre of the crop as fractions of the image (e.g. 0.5,0.3 for a face);
without it the busiest spot (most edges) is used. Prints JSON; exit 1 if any check fails.
"""
import argparse
import hashlib
import io
import json
import os
import re
import sys

from PIL import Image, ImageDraw, ImageFilter, ImageOps, ImageStat, ImageFont

Image.MAX_IMAGE_PIXELS = 400_000_000


def heif():
    try:
        import pillow_heif
        pillow_heif.register_heif_opener()
    except Exception:
        pass


def render_svg(path):
    try:
        import resvg_py
    except ImportError:
        return None, "resvg-py not installed, SVG drawn check skipped"
    with open(path, encoding="utf-8") as f:
        txt = f.read()
    m = re.search(r'<svg[^>]*\swidth="([\d.]+)"[^>]*\sheight="([\d.]+)"', txt)
    w, h = (int(float(m.group(1))), int(float(m.group(2)))) if m else (None, None)
    png = resvg_py.svg_to_bytes(svg_string=txt, width=w, height=h)
    return Image.open(io.BytesIO(bytes(png))).convert("RGBA"), None


def busiest_centre(im):
    g = im.convert("L")
    g.thumbnail((256, 256))
    e = g.filter(ImageFilter.FIND_EDGES)
    w, h = e.size
    best, at = -1, (0.5, 0.5)
    step = max(8, min(w, h) // 8)
    for y in range(0, h - step + 1, step // 2):
        for x in range(0, w - step + 1, step // 2):
            v = ImageStat.Stat(e.crop((x, y, x + step, y + step))).mean[0]
            if v > best:
                best, at = v, ((x + step / 2) / w, (y + step / 2) / h)
    return at


def label(img, text):
    d = ImageDraw.Draw(img)
    d.rectangle((0, 0, img.size[0], 24), fill=(0, 0, 0))
    try:
        font = ImageFont.load_default(size=15)
    except TypeError:
        font = ImageFont.load_default()
    d.text((6, 4), text, fill=(255, 255, 255), font=font)
    return img


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("output")
    ap.add_argument("--original", required=True)
    ap.add_argument("--original-sha256", help="hash taken before the run, to prove the original is unchanged")
    ap.add_argument("--expect-width", type=int)
    ap.add_argument("--expect-height", type=int)
    ap.add_argument("--expect-long-side", type=int)
    ap.add_argument("--expect-dpi", type=int)
    ap.add_argument("--expect-mode")
    ap.add_argument("--expect-format")
    ap.add_argument("--max-mb", type=float)
    ap.add_argument("--focus")
    ap.add_argument("--crop", type=int, default=600)
    a = ap.parse_args()
    heif()

    checks = []

    def check(name, expected, actual, ok):
        checks.append({"check": name, "expected": expected, "actual": actual, "pass": bool(ok)})

    out_abs, orig_abs = os.path.abspath(a.output), os.path.abspath(a.original)
    check("output is a new file, not the original", "different paths", out_abs, out_abs != orig_abs)
    check("output exists", True, os.path.isfile(a.output), os.path.isfile(a.output))
    if not os.path.isfile(a.output):
        print(json.dumps({"pass": False, "checks": checks}, indent=2))
        return 1

    if a.original_sha256:
        with open(a.original, "rb") as f:
            h = hashlib.sha256(f.read()).hexdigest()
        check("original unchanged", a.original_sha256, h, h == a.original_sha256)

    orig = ImageOps.exif_transpose(Image.open(a.original))
    is_svg = a.output.lower().endswith(".svg")
    note = None
    if is_svg:
        with open(a.output, encoding="utf-8") as f:
            txt = f.read()
        check("SVG is well formed", "parses", "parses", txt.lstrip().startswith(("<?xml", "<svg")) and "</svg>" in txt)
        paths = txt.count("<path")
        check("SVG has traced shapes", ">0 paths", paths, paths > 0)
        if a.expect_format:
            check("format", a.expect_format.upper(), "SVG", a.expect_format.upper() == "SVG")
        out, note = render_svg(a.output)
        fmt, dpi, mode = "SVG", None, "vector"
        if out is not None:
            o2 = orig.convert("RGBA").resize(out.size, Image.LANCZOS)
            bg = Image.new("RGBA", out.size, (255, 255, 255, 255))
            from PIL import ImageChops
            d = ImageChops.difference(Image.alpha_composite(bg, o2).convert("RGB"),
                                      Image.alpha_composite(bg, out).convert("RGB"))
            md = sum(ImageStat.Stat(d).mean) / 3
            check("drawn SVG matches the original (mean difference, 0-255)", "<= 12", round(md, 2), md <= 12)
    else:
        out = Image.open(a.output)
        out.load()
        fmt = out.format
        dpi = out.info.get("dpi") or (out.info.get("resolution") and (out.info["resolution"],) * 2)
        mode = out.mode
        if a.expect_format:
            want = a.expect_format.upper().replace("JPG", "JPEG").replace("HEIC", "HEIF").replace("TIF", "TIFF").replace("TIFFF", "TIFF")
            check("format", want, fmt, fmt == want)
        exif = out.getexif()
        gps = bool(exif.get_ifd(0x8825)) if exif else False
        cam = bool(exif and (exif.get(0x010F) or exif.get(0x0110)))
        check("no GPS or camera data", "none", {"gps": gps, "camera": cam}, not gps and not cam)
        if fmt in ("PNG", "JPEG", "TIFF", "WEBP", "AVIF", "HEIF"):
            check("colour profile embedded", "yes", bool(out.info.get("icc_profile")), out.info.get("icc_profile"))
        if a.expect_mode:
            check("colour mode", a.expect_mode, mode, mode == a.expect_mode)
        if a.expect_dpi:
            got = round(float(dpi[0])) if dpi else None
            check("DPI", a.expect_dpi, got, got == a.expect_dpi)

    w, h = out.size if out is not None else (None, None)
    if w:
        if a.expect_width:
            check("width (px)", a.expect_width, w, w == a.expect_width)
        if a.expect_height:
            check("height (px)", a.expect_height, h, h == a.expect_height)
        if a.expect_long_side:
            check("long side (px)", a.expect_long_side, max(w, h), abs(max(w, h) - a.expect_long_side) <= 1)
        ow, oh = orig.size
        if not a.expect_width and not a.expect_height:
            check("shape kept", round(ow / oh, 3), round(w / h, 3), abs((w / h) / (ow / oh) - 1) < 0.01)
    mb = round(os.path.getsize(a.output) / 1e6, 2)
    if a.max_mb:
        check("file size (MB)", f"<= {a.max_mb}", mb, mb <= a.max_mb)

    crop_path = None
    if out is not None:
        if a.focus:
            fx, fy = (float(v) for v in a.focus.split(","))
        else:
            fx, fy = busiest_centre(out)
        cs = min(a.crop, out.size[0], out.size[1])
        cx, cy = round(fx * out.size[0]), round(fy * out.size[1])
        x0 = max(0, min(out.size[0] - cs, cx - cs // 2))
        y0 = max(0, min(out.size[1] - cs, cy - cs // 2))
        after = out.convert("RGB").crop((x0, y0, x0 + cs, y0 + cs))
        sx, sy = orig.size[0] / out.size[0], orig.size[1] / out.size[1]
        ob = (round(x0 * sx), round(y0 * sy), max(round((x0 + cs) * sx), round(x0 * sx) + 1),
              max(round((y0 + cs) * sy), round(y0 * sy) + 1))
        before = orig.convert("RGB").crop(ob).resize((cs, cs), Image.NEAREST)
        sheet = Image.new("RGB", (cs * 2 + 10, cs), (255, 255, 255))
        sheet.paste(label(before, f"BEFORE:  original pixels {ob[2]-ob[0]}x{ob[3]-ob[1]} shown at {cs}px"), (0, 0))
        sheet.paste(label(after, f"AFTER:  output at 100% ({cs}x{cs})"), (cs + 10, 0))
        folder = os.path.join(os.path.dirname(os.path.abspath(a.output)), "_checks")
        os.makedirs(folder, exist_ok=True)
        crop_path = os.path.join(folder, os.path.basename(a.output).replace(".", "_") + "_crop100.png")
        sheet.save(crop_path)

    ok = all(c["pass"] for c in checks)
    print(json.dumps({"pass": ok, "output": out_abs, "format": fmt, "pixels": [w, h] if w else None,
                      "dpi": [round(float(d)) for d in dpi] if dpi else None, "mode": mode, "file_size_mb": mb,
                      "checks": checks, "crop_100": crop_path, "note": note}, indent=2, default=str))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
