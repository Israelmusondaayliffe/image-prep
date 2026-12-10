#!/usr/bin/env python3
"""image-prep setup check.

Finds what this computer already has, saves the result, and (only when asked)
installs the Python libraries image-prep uses into its own private folder.

  python3 setup_check.py            full check, saves the result, prints a summary
  python3 setup_check.py --quick    reuse the saved result if it still holds
  python3 setup_check.py --install core|vectorize|heic|all
                                    create image-prep's own Python environment and
                                    pip-install the named group (ask the member first)
  python3 setup_check.py --mark-codex-noticed
                                    remember that the member was told about Codex once

Standard library only, so it runs before anything is installed.
"""
import argparse
import json
import os
import platform
import shutil
import subprocess
import sys
import time

MIN_PY = (3, 9)
GROUPS = {
    # pip name -> import name. Every package here is named in the README.
    "core": {"pillow>=10.1": "PIL"},
    "vectorize": {"vtracer>=1.0": "vtracer", "resvg-py>=0.3": "resvg_py"},
    "heic": {"pillow-heif>=0.18": "pillow_heif"},
}


def data_dir():
    # Not CLAUDE_PLUGIN_DATA: image-prep has no hooks, so in a shell that variable belongs to
    # another plugin (the Codex plugin for Claude Code exports its own to every command).
    return os.path.join(os.path.expanduser("~"), ".image-prep")


def state_path():
    return os.path.join(data_dir(), "setup.json")


def venv_python():
    base = os.path.join(data_dir(), "venv")
    if os.name == "nt":
        return os.path.join(base, "Scripts", "python.exe")
    return os.path.join(base, "bin", "python")


def probe(python):
    """Ask a Python interpreter what it can import. Returns dict or None."""
    code = (
        "import json,sys\n"
        "r={'python':sys.executable,'version':'.'.join(map(str,sys.version_info[:3])),'packages':{}}\n"
        "for m in ['PIL','vtracer','resvg_py','pillow_heif']:\n"
        "    try:\n"
        "        mod=__import__(m); r['packages'][m]=getattr(mod,'__version__','yes')\n"
        "    except Exception:\n"
        "        r['packages'][m]=None\n"
        "try:\n"
        "    from PIL import features; r['avif']=bool(features.check('avif')); r['webp']=bool(features.check('webp')); r['lcms']=bool(features.check('littlecms2'))\n"
        "except Exception:\n"
        "    r['avif']=r['webp']=r['lcms']=False\n"
        "print(json.dumps(r))\n"
    )
    try:
        out = subprocess.run([python, "-c", code], capture_output=True, text=True, timeout=60)
        return json.loads(out.stdout) if out.returncode == 0 else None
    except Exception:
        return None


def codex_status():
    exe = shutil.which("codex")
    if not exe:
        return {"on_path": False, "signed_in": False}
    try:
        rc = subprocess.run([exe, "login", "status"], capture_output=True, timeout=20).returncode
    except Exception:
        rc = 1
    return {"on_path": True, "signed_in": rc == 0, "path": exe}


def full_check():
    prev = load()
    vpy = venv_python()
    chosen = None
    if os.path.exists(vpy):
        chosen = probe(vpy)
        if chosen:
            chosen["source"] = "image-prep environment"
    if not chosen or not chosen["packages"].get("PIL"):
        sysinfo = probe(sys.executable)
        if sysinfo and (not chosen or sysinfo["packages"].get("PIL")):
            sysinfo["source"] = "existing Python"
            chosen = sysinfo
    pk = chosen["packages"] if chosen else {}
    state = {
        "checked_at": time.strftime("%Y-%m-%dT%H:%M:%S"),
        "os": platform.system(),
        "this_python": sys.executable,
        "this_python_version": ".".join(map(str, sys.version_info[:3])),
        "python_ok": sys.version_info[:2] >= MIN_PY,
        "run_with": chosen["python"] if chosen else sys.executable,
        "run_with_source": chosen["source"] if chosen else "existing Python",
        "packages": pk,
        "avif": bool(chosen and chosen.get("avif")),
        "webp": bool(chosen and chosen.get("webp")),
        "lcms": bool(chosen and chosen.get("lcms")),
        "ready": {
            "enhance": bool(pk.get("PIL")),
            "print-ready": bool(pk.get("PIL")),
            "convert": bool(pk.get("PIL")),
            "vectorize": bool(pk.get("PIL") and pk.get("vtracer")),
            "heic": bool(pk.get("pillow_heif")),
            "svg_check": bool(pk.get("resvg_py")),
        },
        "codex": codex_status(),
        "codex_notice_shown": bool(prev.get("codex_notice_shown")),
    }
    save(state)
    return state


def load():
    try:
        with open(state_path()) as f:
            return json.load(f)
    except Exception:
        return {}


def save(state):
    os.makedirs(data_dir(), exist_ok=True)
    with open(state_path(), "w") as f:
        json.dump(state, f, indent=2)


def install(group):
    groups = list(GROUPS) if group == "all" else ["core", group]
    # Keep every group the current Python already has, so switching to image-prep's own
    # environment never loses a skill that was working.
    have = (probe(load().get("run_with") or sys.executable) or {}).get("packages", {})
    groups += [g for g, mods in GROUPS.items() if g not in groups and all(have.get(m) for m in mods.values())]
    names = []
    for g in groups:
        names += [n for n in GROUPS[g] if n not in names]
    vpy = venv_python()
    if not os.path.exists(vpy):
        print(f"Creating image-prep's own Python environment in {os.path.dirname(os.path.dirname(vpy))}")
        r = subprocess.run([sys.executable, "-m", "venv", os.path.dirname(os.path.dirname(vpy))])
        if r.returncode != 0:
            print("Could not create the environment (python -m venv failed). On Debian/Ubuntu the "
                  "python3-venv package is needed.", file=sys.stderr)
            return 2
    cmd = [vpy, "-m", "pip", "install", "--upgrade", "--disable-pip-version-check"] + names
    print("Running:", " ".join(cmd))
    r = subprocess.run(cmd)
    return r.returncode


def summary(s):
    lines = [f"Python: {s['this_python_version']} ({'ok' if s['python_ok'] else 'too old, need 3.9+'})",
             f"Run image-prep scripts with: {s['run_with']}  [{s['run_with_source']}]"]
    pk = s["packages"]
    lines.append("Pillow: " + (str(pk.get('PIL')) if pk.get('PIL') else "missing (needed by every skill)"))
    lines.append("vtracer: " + (str(pk.get('vtracer')) if pk.get('vtracer') else "missing (needed by Vectorize only)"))
    lines.append("resvg-py: " + ("yes" if pk.get('resvg_py') else "missing (used to check SVG output)"))
    lines.append("pillow-heif: " + ("yes" if pk.get('pillow_heif') else "missing (needed for HEIC only)"))
    lines.append(f"AVIF in Pillow: {'yes' if s['avif'] else 'no'}")
    c = s["codex"]
    lines.append("Codex CLI: " + ("signed in" if c["signed_in"] else ("installed, not signed in" if c["on_path"] else "not found")))
    lines.append("Codex notice: " + ("already shown" if s.get("codex_notice_shown") else "not shown yet"))
    lines.append("Ready: " + (", ".join(k for k, v in s["ready"].items() if v) or "nothing yet"))
    return "\n".join(lines)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--quick", action="store_true")
    ap.add_argument("--install", choices=list(GROUPS) + ["all"])
    ap.add_argument("--mark-codex-noticed", action="store_true")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()

    if sys.version_info[:2] < MIN_PY:
        print(f"image-prep needs Python 3.9 or newer; this is {sys.version.split()[0]}.")
        return 2
    if a.mark_codex_noticed:
        s = load() or full_check()
        s["codex_notice_shown"] = True
        save(s)
        print("Noted: Codex notice shown.")
        return 0
    if a.install:
        rc = install(a.install)
        s = full_check()
        print(summary(s))
        return rc
    if a.quick:
        s = load()
        if s and os.path.exists(s.get("run_with", "")) and probe(s["run_with"]):
            fresh = probe(s["run_with"])
            if fresh["packages"].get("PIL"):
                s["packages"] = fresh["packages"]
                s["ready"]["vectorize"] = bool(fresh["packages"].get("vtracer"))
                s["ready"]["heic"] = bool(fresh["packages"].get("pillow_heif"))
                s["ready"]["svg_check"] = bool(fresh["packages"].get("resvg_py"))
                print(json.dumps(s, indent=2) if a.json else
                      f"image-prep ready (saved check {s['checked_at']}).\n"
                      f"Run image-prep scripts with: {s['run_with']}\n"
                      f"Codex CLI: {'signed in' if s['codex']['signed_in'] else ('installed, not signed in' if s['codex']['on_path'] else 'not found')}\n"
                      f"Codex notice: {'already shown' if s.get('codex_notice_shown') else 'not shown yet'}\n"
                      f"Ready: {', '.join(k for k, v in s['ready'].items() if v)}")
                return 0
    s = full_check()
    print(json.dumps(s, indent=2) if a.json else summary(s))
    return 0 if s["ready"]["enhance"] else 1


if __name__ == "__main__":
    sys.exit(main())
