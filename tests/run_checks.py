#!/usr/bin/env python3
"""Run every image-prep skill on test images and verify each result.

  python3 tests/run_checks.py                    the images in tests/images
  python3 tests/run_checks.py --images A.png B.jpg
                                                 your own images as well (copied, never changed)

Run it with the Python that setup_check.py reports ("Run scripts with").
Each image is copied into a scratch folder first, so nothing lands in the repo.
For every image: audit, then Enhance, Print-ready, Convert and Vectorize, each followed
by verify.py. Vectorize on a photo counts as a pass only when it refuses (exit 3).
Prints a table and exits 1 if anything failed.
"""
import argparse
import glob
import json
import os
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
PLUGIN = os.path.dirname(HERE)
PREP = os.path.join(PLUGIN, "scripts", "image_prep.py")
VERIFY = os.path.join(PLUGIN, "scripts", "verify.py")


def run(script, *args):
    p = subprocess.run([sys.executable, script, *map(str, args)], capture_output=True, text=True)
    try:
        data = json.loads(p.stdout)
    except ValueError:
        data = {"raw": (p.stdout + p.stderr)[-400:]}
    return p.returncode, data


def check(results, name, skill, cmd_args, verify_args, src, sha):
    code, out = run(PREP, *cmd_args)
    if code != 0:
        results.append((name, skill, False, out.get("message") or out.get("raw", "")[:120]))
        return None
    vcode, v = run(VERIFY, out["output"], "--original", src, "--original-sha256", sha, *verify_args)
    failed = [c["name"] for c in v.get("checks", []) if not c["pass"]]
    detail = "%s %s" % (os.path.basename(out["output"]), "x".join(map(str, v.get("pixels") or [])))
    results.append((name, skill, vcode == 0, detail if vcode == 0 else "failed: " + ", ".join(failed)))
    return out


def has_module(name):
    return subprocess.run([sys.executable, "-c", "import " + name], capture_output=True).returncode == 0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--images", nargs="*", default=[])
    ap.add_argument("--keep", action="store_true", help="keep the scratch folder and print its path")
    a = ap.parse_args()

    images = sorted(glob.glob(os.path.join(HERE, "images", "*"))) + a.images
    work = tempfile.mkdtemp(prefix="image-prep-checks-")
    heic, vec = has_module("pillow_heif"), has_module("vtracer") and has_module("resvg_py")
    results = []

    for original in images:
        name = os.path.basename(original)
        src = os.path.join(work, name)
        shutil.copy2(original, src)
        code, au = run(PREP, "audit", src)
        if code != 0:
            results.append((name, "audit", False, au.get("message", "")))
            continue
        sha, (w, h) = au["sha256"], au["pixels"]
        kind = au["looks_like"]
        alpha = au.get("transparency") == "used"
        results.append((name, "audit", True, kind))

        # Enhance: double the long side, capped at 4096.
        long_side = min(4096, 2 * max(w, h))
        check(results, name, "enhance", ["enhance", src, "--long-side", long_side],
              ["--expect-long-side", long_side], src, sha)

        # Print-ready: 8x10 in portrait (10x8 for landscape), crop to fit, highest DPI up to 300 within x4.
        win, hin = (8, 10) if h >= w else (10, 8)
        dpi = min(300, int(4 * min(w / win, h / hin)))
        check(results, name, "print-ready",
              ["print", src, "--width-in", win, "--height-in", hin, "--dpi", dpi, "--fit", "crop"],
              ["--expect-width", round(win * dpi), "--expect-height", round(hin * dpi), "--expect-dpi", dpi], src, sha)

        # Convert: JPEG (with a white background when transparent), WebP, AVIF, and HEIC when installed.
        targets = [("jpeg", "JPEG"), ("webp", "WEBP"), ("avif", "AVIF")] + ([("heic", "HEIF")] if heic else [])
        for to, fmt in targets:
            extra = ["--background", "#ffffff"] if alpha and to == "jpeg" else []
            check(results, name, "convert " + to, ["convert", src, "--to", to] + extra,
                  ["--expect-format", fmt], src, sha)

        # Vectorize: flat art traces; a photo must be refused.
        if not vec:
            results.append((name, "vectorize", False, "vtracer/resvg-py not installed"))
        elif "flat" in kind:
            check(results, name, "vectorize", ["vectorize", src], ["--expect-format", "SVG"], src, sha)
        else:
            code, out = run(PREP, "vectorize", src)
            results.append((name, "vectorize (refuses photo)", code == 3, (out.get("message") or "")[:80]))

    width = max(len(r[0]) for r in results)
    for name, skill, ok, detail in results:
        print("%-4s %-*s  %-26s %s" % ("PASS" if ok else "FAIL", width, name, skill, detail))
    failed = sum(1 for r in results if not r[2])
    print("\n%d checks, %d failed. Scratch folder: %s" % (len(results), failed, work if a.keep else "removed"))
    if not a.keep:
        shutil.rmtree(work, ignore_errors=True)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
