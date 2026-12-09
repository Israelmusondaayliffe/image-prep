#!/usr/bin/env python3
"""image-prep read-back check. Every image_prep.py command runs it on its own output;
run it by hand only for a file made another way, such as an AI redraw.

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

from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont, ImageOps, ImageStat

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


LOSSLESS = ("PNG", "TIFF")  # read back exactly, so any changed pixel fails
# Lossy formats change pixels a little. Mean change (0-255) allowed at image-prep's qualities
# (JPEG 92-95, WebP 90, AVIF 80, HEIC 85): measured on the 18 test images, the worst honest save
# was 2.5 (WebP 90, photo_coffee). Swapped colours or a wrong tone curve measured 6 or more on
# 17 of the 18. A shift of a few pixels can stay under the limit, so this catches colour and
# content mistakes, not tiny shifts; the lossless check and the 100% crop cover those.
LOSSY_LIMIT = 4
# Mean difference (0-255) between the drawn SVG and the original. Tracing smooths anti-aliased
# edges and drops specks. On the 4 flat test images it measured 0.5 to 4.8 (the crayon art is
# the 4.8); 12 leaves room for busier art while a lost shape or wrong colour fill shows clearly.
SVG_LIMIT = 12


def on_white(im):
    if im.mode in ("RGBA", "LA", "PA") or (im.mode == "P" and "transparency" in im.info):
        im = im.convert("RGBA")
        bg = Image.new("RGBA", im.size, (255, 255, 255, 255))
        return Image.alpha_composite(bg, im).convert("RGB")
    return im.convert("CMYK" if im.mode == "CMYK" else "RGB")


def pdf_page_inches(path):
    with open(path, "rb") as f:
        data = f.read()
    if not data.startswith(b"%PDF"):
        return None
    m = re.search(rb"/MediaBox\s*\[\s*([\d.]+)\s+([\d.]+)\s+([\d.]+)\s+([\d.]+)", data)
    if not m:
        return None
    x0, y0, x1, y1 = (float(v) for v in m.groups())
    return (x1 - x0) / 72, (y1 - y0) / 72


def run_check(output, original, original_sha256=None, width=None, height=None, long_side=None, dpi=None,
              mode=None, fmt=None, max_mb=None, focus=None, crop=600, reference=None):
    """Re-open the saved file and check it against the ask. `reference` is the image the
    script meant to save (in memory); when given, the saved pixels are compared with it."""
    heif()
    checks = []

    def check(name, expected, actual, ok):
        checks.append({"check": name, "expected": expected, "actual": actual, "pass": bool(ok)})

    out_abs, orig_abs = os.path.abspath(output), os.path.abspath(original)
    check("output is a new file, not the original", "different paths", out_abs, out_abs != orig_abs)
    check("output exists", True, os.path.isfile(output), os.path.isfile(output))
    if not os.path.isfile(output):
        return {"pass": False, "checks": checks}

    if original_sha256:
        with open(original, "rb") as f:
            h = hashlib.sha256(f.read()).hexdigest()
        check("original unchanged", original_sha256, h, h == original_sha256)

    orig = ImageOps.exif_transpose(Image.open(original))
    kind = output.lower().rsplit(".", 1)[-1]
    want = None
    if fmt:
        want = fmt.upper().replace("JPG", "JPEG").replace("HEIC", "HEIF").replace("TIFF", "TIF").replace("TIF", "TIFF")
    note = out = None
    if kind == "svg":
        with open(output, encoding="utf-8") as f:
            txt = f.read()
        check("SVG is well formed", "parses", "parses", txt.lstrip().startswith(("<?xml", "<svg")) and "</svg>" in txt)
        paths = txt.count("<path")
        check("SVG has traced shapes", ">0 paths", paths, paths > 0)
        if want:
            check("format", want, "SVG", want == "SVG")
        out, note = render_svg(output)
        fmt_got, dpi_got, mode_got = "SVG", None, "vector"
        if out is not None:
            o2 = on_white(orig.resize(out.size, Image.LANCZOS))
            d = ImageChops.difference(o2, on_white(out))
            md = sum(ImageStat.Stat(d).mean) / 3
            check("drawn SVG matches the original (mean difference, 0-255)", f"<= {SVG_LIMIT}", round(md, 2),
                  md <= SVG_LIMIT)
    elif kind == "pdf":
        inches = pdf_page_inches(output)
        check("PDF is readable", "page size found", inches and [round(v, 2) for v in inches], inches)
        fmt_got, dpi_got, mode_got = "PDF", None, None
        if want:
            check("format", want, "PDF", want == "PDF")
        if inches and width and height and dpi:
            exp = [round(width / dpi, 2), round(height / dpi, 2)]
            check("page size (in)", exp, [round(v, 2) for v in inches],
                  all(abs(a - b) < 0.02 for a, b in zip(exp, inches)))
        note = "PDF pixels are not read back; the page size is checked instead."
    else:
        out = Image.open(output)
        out.load()
        fmt_got = out.format
        dpi_got = out.info.get("dpi") or (out.info.get("resolution") and (out.info["resolution"],) * 2)
        mode_got = out.mode
        if want:
            check("format", want, fmt_got, fmt_got == want)
        exif = out.getexif()
        gps = bool(exif.get_ifd(0x8825)) if exif else False
        cam = bool(exif and (exif.get(0x010F) or exif.get(0x0110)))
        check("no GPS or camera data", "none", {"gps": gps, "camera": cam}, not gps and not cam)
        if fmt_got in ("PNG", "JPEG", "TIFF", "WEBP", "AVIF", "HEIF"):
            check("colour profile embedded", "yes", bool(out.info.get("icc_profile")), out.info.get("icc_profile"))
        if mode:
            check("colour mode", mode, mode_got, mode_got == mode)
        if dpi:
            got = round(float(dpi_got[0])) if dpi_got else None
            check("DPI", dpi, got, got == dpi)
        if reference is not None and reference.size == out.size:
            d = ImageChops.difference(on_white(out), on_white(reference))
            mean = round(sum(ImageStat.Stat(d).mean) / len(d.getbands()), 2)
            worst = max(hi for _, hi in d.getextrema())
            if fmt_got in LOSSLESS:
                check("saved pixels identical to what was made", "max difference 0", worst, worst == 0)
            else:
                check("saved pixels match what was made (mean difference, 0-255)", f"<= {LOSSY_LIMIT}", mean,
                      mean <= LOSSY_LIMIT)

    w, h = out.size if out is not None else (None, None)
    if w:
        if width:
            check("width (px)", width, w, w == width)
        if height:
            check("height (px)", height, h, h == height)
        if long_side:
            check("long side (px)", long_side, max(w, h), abs(max(w, h) - long_side) <= 1)
        ow, oh = orig.size
        if not width and not height:
            check("shape kept", round(ow / oh, 3), round(w / h, 3), abs((w / h) / (ow / oh) - 1) < 0.01)
    mb = round(os.path.getsize(output) / 1e6, 2)
    if max_mb:
        check("file size (MB)", f"<= {max_mb}", mb, mb <= max_mb)

    crop_path = None
    if out is not None:
        fx, fy = (float(v) for v in focus.split(",")) if focus else busiest_centre(out)
        cs = min(crop, out.size[0], out.size[1])
        cx, cy = round(fx * out.size[0]), round(fy * out.size[1])
        x0 = max(0, min(out.size[0] - cs, cx - cs // 2))
        y0 = max(0, min(out.size[1] - cs, cy - cs // 2))
        after = on_white(out).convert("RGB").crop((x0, y0, x0 + cs, y0 + cs))
        sx, sy = orig.size[0] / out.size[0], orig.size[1] / out.size[1]
        ob = (round(x0 * sx), round(y0 * sy), max(round((x0 + cs) * sx), round(x0 * sx) + 1),
              max(round((y0 + cs) * sy), round(y0 * sy) + 1))
        before = on_white(orig).convert("RGB").crop(ob).resize((cs, cs), Image.NEAREST)
        sheet = Image.new("RGB", (cs * 2 + 10, cs), (255, 255, 255))
        sheet.paste(label(before, f"BEFORE:  original pixels {ob[2]-ob[0]}x{ob[3]-ob[1]} shown at {cs}px"), (0, 0))
        sheet.paste(label(after, f"AFTER:  output at 100% ({cs}x{cs})"), (cs + 10, 0))
        folder = os.path.join(os.path.dirname(os.path.abspath(output)), "_checks")
        os.makedirs(folder, exist_ok=True)
        crop_path = os.path.join(folder, os.path.basename(output).replace(".", "_") + "_crop100.png")
        sheet.save(crop_path)

    return {"pass": all(c["pass"] for c in checks), "output": out_abs, "format": fmt_got,
            "pixels": [w, h] if w else None, "dpi": [round(float(d)) for d in dpi_got] if dpi_got else None,
            "mode": mode_got, "file_size_mb": mb, "checks": checks, "crop_100": crop_path, "note": note}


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
    r = run_check(a.output, a.original, a.original_sha256, a.expect_width, a.expect_height, a.expect_long_side,
                  a.expect_dpi, a.expect_mode, a.expect_format, a.max_mb, a.focus, a.crop)
    print(json.dumps(r, indent=2, default=str))
    return 0 if r["pass"] else 1


if __name__ == "__main__":
    sys.exit(main())
