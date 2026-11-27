#!/usr/bin/env python3
"""PRJ-017 Paper Cut — GitHub Actions setup script (run on a ubuntu-latest runner).

Adapted verbatim from colab/colab_setup.py (which mirrors the proven Kaggle
orchestrator build_rebuild_kernels.py — same downloads, same repack, same
MPFB install, same patches, same stage order):
  0. env check (PIL/numpy; no GPU on a hosted runner — expected)
  1. download Blender 4.5.15 (official URL FIRST — runners have direct
     internet; the 403 on download.blender.org was our sandbox proxy) + unpack
  2. download MPFB2 v2.0.18 + the two CC0 asset packs (public URLs, no upload)
  3. repack MPFB2 into the installable zip (top-level mpfb/ + manifest)
  4. write patched build scripts (same 3 patches as the Kaggle builder)
  5. install MPFB2 inside Blender + load both packs
  6. paint the "HowCome" tee (PIL; font via matplotlib DejaVu, as on Kaggle v2)
  7. build_set -> build_kai -> fix_kai_left_arm (the full scene, 134 objects)
  8. CPU probe (enumerate Cycles CPU devices — the render steps use
     CYCLES_DEVICE=CPU; there is no CUDA probe on a hosted runner)
  Writes result.json + prints REBUILD_DONE verdict=REBUILD_OK.

PREREQUISITE (see github/README.md): the package files are COMMITTED to
prj017/ in the repo — github_setup.py, build_set.py, build_kai.py,
paint_kai_tee.py, fix_kai_left_arm.py, render_frames.py, skill/doc_pose.py.
The .blend is REBUILT here (no upload); MPFB2 + packs are DOWNLOADED here.
Run from the repo root:  PRJ017_WORK=$PWD/prj017 python3 prj017/github_setup.py

Differences from the Kaggle/Colab orchestrator:
  - WORK is the repo's prj017/ dir (env PRJ017_WORK overrides).
  - No smoke test here — that is the workflow's '1-frame CPU smoke test'
    step (render_frames.py frame 0 + pixel check, fail-fast).
  - No GPU anywhere: CYCLES_DEVICE=CPU for every render step.
  - Denoise is OFF in render_frames.py (Stage 7b: OIDN kills the Kaggle
    session; denoise the PNGs in post on the VM instead).
"""
import hashlib
import json
import os
import subprocess
import sys
import tarfile
import time
import urllib.request
import zipfile

WORK = os.environ.get("PRJ017_WORK", os.path.join(os.getcwd(), "prj017"))
BLEND_PATH = os.path.join(WORK, "prj017_blender_test.blend")
RUN_DIR = os.path.join(WORK, "run")          # patched scripts live here
BLENDER_URLS = [
    # Official first: GitHub runners have direct internet (the 403 was our sandbox proxy).
    "https://download.blender.org/release/Blender4.5/blender-4.5.15-linux-x64.tar.xz",
    "https://ftp.nluug.nl/pub/graphics/blender/release/Blender4.5/blender-4.5.15-linux-x64.tar.xz",
]
MPFB_URLS = [
    "https://codeload.github.com/makehumancommunity/mpfb2/zip/refs/tags/v2.0.18",
    "https://github.com/makehumancommunity/mpfb2/archive/refs/tags/v2.0.18.zip",
]
PACK_URLS = [
    ("https://files.makehumancommunity.org/asset_packs/makehuman_system_assets/makehuman_system_assets_cc0.zip",
     "https://files2.makehumancommunity.org/asset_packs/makehuman_system_assets/makehuman_system_assets_cc0.zip",
     280737770),
    ("https://files.makehumancommunity.org/functional/faceunits01.zip",
     "https://files2.makehumancommunity.org/functional/faceunits01.zip",
     257821),
]
TARBALL = os.path.join(WORK, "blender-4.5.15-linux-x64.tar.xz")
RESULT = os.path.join(WORK, "result.json")

# ---------------------------------------------------------------- patches
# Verbatim from build_rebuild_kernels.py (Kaggle builder) — the build scripts
# hardcode the VM paths; these patches point them at PRJ017_WORK instead.
def _must_replace(src, old, new, where):
    assert old in src, f"PATCH MISS in {where}: {old[:80]!r}"
    return src.replace(old, new, 1)


def patch_build_kai(src):
    src = _must_replace(src,
        'FOLDER = os.path.expanduser("~/workspace/goals/zack-d-films-study-and-new-video-rebuild/files/prj-017-paper-cut-blender")',
        'FOLDER = os.environ.get("PRJ017_WORK", os.path.expanduser("~/workspace/goals/zack-d-films-study-and-new-video-rebuild/files/prj-017-paper-cut-blender"))',
        "build_kai.py FOLDER")
    src = _must_replace(src,
        'SKILL = os.path.expanduser("~/workspace/custom-skills/zack-3d-short/scripts")',
        'SKILL = os.path.join(FOLDER, "skill")',
        "build_kai.py SKILL")
    return src


def patch_fix(src):
    src = _must_replace(src,
        'FOLDER = os.path.expanduser("~/workspace/goals/zack-d-films-study-and-new-video-rebuild/files/prj-017-paper-cut-blender")',
        'FOLDER = os.environ.get("PRJ017_WORK", os.path.expanduser("~/workspace/goals/zack-d-films-study-and-new-video-rebuild/files/prj-017-paper-cut-blender"))',
        "fix_kai_left_arm.py FOLDER")
    src = _must_replace(src,
        'SKILL = os.path.expanduser("~/workspace/custom-skills/zack-3d-short/scripts")',
        'SKILL = os.path.join(FOLDER, "skill")',
        "fix_kai_left_arm.py SKILL")
    return src


def patch_paint(src):
    src = _must_replace(src,
        'SRC = os.path.expanduser("~/.config/blender/4.5/extensions/.user/user_default/mpfb/data/clothes")',
        'SRC = os.path.join(os.environ.get("MPFB_DATA_DIR", os.path.expanduser("~/.config/blender/4.5/extensions/.user/user_default/mpfb/data")), "clothes")',
        "paint_kai_tee.py SRC")
    src = _must_replace(src,
        'OUT = os.path.expanduser("~/workspace/goals/zack-d-films-study-and-new-video-rebuild/files/prj-017-paper-cut-blender/tex")',
        'OUT = os.path.join(os.environ.get("PRJ017_WORK", os.path.expanduser("~/workspace/goals/zack-d-films-study-and-new-video-rebuild/files/prj-017-paper-cut-blender")), "tex")',
        "paint_kai_tee.py OUT")
    old_font = 'FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"'
    new_font = '''def _find_font():
    import glob as _g
    for cand in (os.environ.get("FONT_PATH", ""),
                 "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"):
        if cand and os.path.exists(cand):
            return cand
    hits = _g.glob("/usr/share/fonts/**/DejaVuSans-Bold.ttf", recursive=True)
    if hits:
        return hits[0]
    try:
        import matplotlib as _mpl
        _cand = os.path.join(os.path.dirname(_mpl.__file__), "mpl-data", "fonts", "ttf", "DejaVuSans-Bold.ttf")
        if os.path.exists(_cand):
            return _cand
    except Exception:
        pass
    hits = _g.glob("/opt/conda/**/DejaVuSans-Bold.ttf", recursive=True)
    if hits:
        return hits[0]
    bf = os.environ.get("BLENDER_BFONT", "")
    if bf and os.path.exists(bf):
        return bf
    raise SystemExit("NO FONT FOUND for the tee text")
FONT = _find_font()'''
    src = _must_replace(src, old_font, new_font, "paint_kai_tee.py FONT")
    return src


# ---------------------------------------------------------------- install_mpfb.py
# Verbatim from build_rebuild_kernels.py INSTALL_MPFB_PY (it exists only as an
# embedded string there). Runs INSIDE Blender: install MPFB2 from the repacked
# zip, enable it, load both asset packs, write mpfb_paths.json.
# Usage: blender -b --factory-startup --python install_mpfb.py -- <mpfb.zip> <pack1.zip> <pack2.zip>
INSTALL_MPFB_PY = '''# Runs INSIDE Blender on Colab: install MPFB2 from the repacked zip, enable it,
# load both asset packs, write mpfb_paths.json with the data dir.
# Usage: blender -b --factory-startup --python install_mpfb.py -- <mpfb.zip> <pack1.zip> <pack2.zip>
import bpy, addon_utils, sys, os, json
argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
mpfb_zip, pack1, pack2 = argv[0], argv[1], argv[2]
work = os.environ.get("PRJ017_WORK", "/content/prj017")
print("INSTALLING MPFB2 from", mpfb_zip, flush=True)
bpy.ops.extensions.package_install_files(filepath=mpfb_zip, repo='user_default')
addon_utils.enable("bl_ext.user_default.mpfb", default_set=True)
bpy.ops.wm.save_userpref()
print("MPFB ENABLED", flush=True)
for p in (pack1, pack2):
    r = bpy.ops.mpfb.load_pack(filepath=p)
    print("LOADPACK", p, r, flush=True)
data_dir = os.path.expanduser("~/.config/blender/4.5/extensions/.user/user_default/mpfb/data")
clothes = os.path.join(data_dir, "clothes")
print("DATA DIR:", data_dir, "| clothes exists:", os.path.isdir(clothes), flush=True)
if os.path.isdir(clothes):
    print("CLOTHES:", sorted(os.listdir(clothes))[:12], flush=True)
    print("SUIT06 present:", os.path.isdir(os.path.join(clothes, "male_casualsuit06")), flush=True)
with open(os.path.join(work, "mpfb_paths.json"), "w") as fh:
    json.dump({"data_dir": data_dir, "clothes_dir": clothes}, fh, indent=2)
print("INSTALL_MPFB_DONE", flush=True)
'''


def log(msg):
    print(msg, flush=True)


def save_result(result):
    with open(RESULT, "w") as fh:
        json.dump(result, fh, indent=2)


def run(cmd, timeout=600):
    try:
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
    except FileNotFoundError:
        return 127, "", f"command not found: {cmd[0]}"
    return proc.returncode, proc.stdout, proc.stderr


def download(url, dest, min_bytes, timeout=300):
    """Download with progress logging; return (ok, seconds, error)."""
    t0 = time.time()
    req = urllib.request.Request(url, headers={"User-Agent": "colab-prj017-setup/1.0"})
    with urllib.request.urlopen(req, timeout=120) as resp, open(dest, "wb") as fh:
        total = int(resp.headers.get("Content-Length", "0") or 0)
        got = 0
        while True:
            chunk = resp.read(4 * 1024 * 1024)
            if not chunk:
                break
            fh.write(chunk)
            got += len(chunk)
            if total and got % (100 * 1024 * 1024) < 4 * 1024 * 1024:
                log(f"  {got/1048576:.0f} MB / {total/1048576:.0f} MB")
    size = os.path.getsize(dest)
    if size < min_bytes:
        raise RuntimeError(f"download too small: {size} bytes from {url}")
    return True, round(time.time() - t0, 1), ""


def download_first(urls, dest, min_bytes):
    """Try each URL in order; return (url_used, seconds) or raise."""
    errs = []
    for url in urls:
        try:
            log("downloading " + url)
            _, secs, _ = download(url, dest, min_bytes)
            log(f"downloaded {os.path.getsize(dest)} bytes in {secs}s from {url}")
            return url, secs
        except Exception as exc:  # noqa: BLE001
            log(f"download failed ({url}): {exc}")
            errs.append(f"{url}: {exc}")
    raise RuntimeError("all download URLs failed: " + " | ".join(errs))


def run_blender_script(blender_bin, script_path, args, env_extra, log_path, timeout):
    """Run `blender -b --factory-startup --python script [-- args]`; log to file.
    Returns (rc, seconds)."""
    env = dict(os.environ)
    env.update(env_extra)
    cmd = [blender_bin, "-b", "--factory-startup", "--python", script_path]
    if args:
        cmd += ["--"] + args
    t0 = time.time()
    with open(log_path, "w") as logfh:
        proc = subprocess.run(cmd, stdout=logfh, stderr=subprocess.STDOUT,
                              env=env, timeout=timeout)
    return proc.returncode, round(time.time() - t0, 1)


def log_tail(path, chars=3000):
    try:
        with open(path, errors="ignore") as fh:
            data = fh.read()
        return data[-chars:]
    except Exception as exc:  # noqa: BLE001
        return f"<unreadable log {path}: {exc}>"


def fail(result, verdict, **extra):
    result["verdict"] = verdict
    result.update(extra)
    save_result(result)
    log(f"REBUILD_DONE verdict={verdict}")
    if extra.get("log_tail"):
        log("---- FAILING STEP LOG TAIL ----")
        for ln in str(extra["log_tail"]).splitlines()[-40:]:
            log("  | " + ln)
        log("---- END LOG TAIL ----")
    return 1


def main():
    result = {"test": "prj017-github-setup", "mode": "setup", "verdict": "NOT_RUN",
              "stages": {}, "github_actions": True, "work": WORK}
    os.makedirs(WORK, exist_ok=True)
    os.makedirs(RUN_DIR, exist_ok=True)
    os.makedirs(os.path.join(WORK, "skill"), exist_ok=True)
    os.makedirs(os.path.join(WORK, "tex"), exist_ok=True)
    t_start = time.time()

    def stage(name):
        result["stages"][name] = {"started_at_s": round(time.time() - t_start, 1)}
        log(f"== STAGE {name} ==")

    def stage_done(name, **info):
        result["stages"][name].update(info)
        result["stages"][name]["seconds"] = round(
            time.time() - t_start - result["stages"][name]["started_at_s"], 1)
        save_result(result)

    # 0. environment — GPU present? PIL/numpy present?
    stage("env")
    rc, out, err = run(["nvidia-smi", "--query-gpu=name,memory.total",
                        "--format=csv,noheader"], timeout=60)
    result["nvidia_smi"] = (out + err).strip()[:500]
    result["python"] = sys.version.split()[0]
    log("GPU: " + (result["nvidia_smi"] or "<none — CPU-only runtime!>") +
        " | python " + result["python"])
    if not result["nvidia_smi"]:
        log("No GPU visible — expected on a GitHub-hosted runner. Rebuild "
            "runs on CPU and the render steps use CYCLES_DEVICE=CPU.")
    try:
        import PIL, numpy  # noqa: F401
        result["pil_numpy"] = "ok"
    except ImportError as exc:
        log(f"PIL/numpy missing ({exc}) — pip installing pillow+numpy")
        rc2, o2, e2 = run([sys.executable, "-m", "pip", "install", "-q", "pillow", "numpy"],
                          timeout=600)
        result["pip_install_rc"] = rc2
        try:
            import PIL, numpy  # noqa: F401
            result["pil_numpy"] = "ok-after-pip"
        except ImportError as exc2:
            return fail(result, "FAIL_PIL", pil_error=str(exc2))
    stage_done("env")

    # 0b. uploaded files present?
    stage("check_uploads")
    needed = ["build_set.py", "build_kai.py", "paint_kai_tee.py",
              "fix_kai_left_arm.py", "render_frames.py",
              os.path.join("skill", "doc_pose.py")]
    missing = [n for n in needed if not os.path.exists(os.path.join(WORK, n))]
    if missing:
        return fail(result, "FAIL_UPLOADS_MISSING", missing=missing,
                    hint="The package files must be committed to prj017/ in "
                         "the repo (see github/README.md).")
    log("all uploaded files present")
    stage_done("check_uploads")

    # 1. download + unpack Blender
    stage("blender")
    try:
        url, secs = download_first(BLENDER_URLS, TARBALL, 300_000_000)
        result["blender_url"] = url
    except Exception as exc:  # noqa: BLE001
        return fail(result, "FAIL_DOWNLOAD_BLENDER", error=str(exc))
    log("unpacking tarball")
    with tarfile.open(TARBALL, "r:xz") as tf:
        tf.extractall(WORK)
    blender_bin = None
    for root, _dirs, files in os.walk(WORK):
        if "blender" in files and root.endswith("blender-4.5.15-linux-x64"):
            blender_bin = os.path.join(root, "blender")
            break
    if not blender_bin or not os.path.exists(blender_bin):
        return fail(result, "FAIL_UNPACK")
    os.chmod(blender_bin, 0o755)
    rc, out, _err = run([blender_bin, "--version"], timeout=120)
    result["blender_version"] = out.strip().splitlines()[0] if out else ""
    result["blender_bin"] = blender_bin
    log("blender: " + result["blender_version"])
    if not result["blender_version"]:
        return fail(result, "FAIL_BLENDER_VERSION",
                    hint="blender --version printed nothing — likely a missing "
                         "system lib. Run cell A (apt install libgl1 etc.) "
                         "and check `ldd <blender_bin>` for 'not found' lines.")
    stage_done("blender")

    # 2. download MPFB2 + asset packs
    stage("downloads")
    mpfb_src = os.path.join(WORK, "mpfb2-v2.0.18.zip")
    try:
        url, secs = download_first(MPFB_URLS, mpfb_src, 40_000_000)
        result["mpfb_url"] = url
    except Exception as exc:  # noqa: BLE001
        return fail(result, "FAIL_DOWNLOAD_MPFB", error=str(exc))
    pack_paths = []
    for i, (primary, mirror, min_bytes) in enumerate(PACK_URLS):
        dest = os.path.join(WORK, f"pack{i}.zip")
        try:
            url, secs = download_first([primary, mirror], dest, min_bytes)
            pack_paths.append(dest)
            result[f"pack{i}_url"] = url
            result[f"pack{i}_bytes"] = os.path.getsize(dest)
        except Exception as exc:  # noqa: BLE001
            return fail(result, "FAIL_DOWNLOAD_PACK", pack_index=i, error=str(exc))
    stage_done("downloads")

    # 3. repack MPFB2 (source zip -> installable zip with top-level mpfb/)
    stage("repack_mpfb")
    mpfb_install = os.path.join(WORK, "mpfb-install.zip")
    try:
        with zipfile.ZipFile(mpfb_src) as zin:
            names = zin.namelist()
            manifest = [n for n in names if n.endswith("src/mpfb/blender_manifest.toml")]
            assert manifest, "blender_manifest.toml not found under src/mpfb/"
            prefix = manifest[0].split("src/mpfb/")[0] + "src/"
            with zipfile.ZipFile(mpfb_install, "w", zipfile.ZIP_DEFLATED) as zout:
                for n in names:
                    if n.startswith(prefix + "mpfb/") and not n.endswith("/"):
                        zout.writestr("mpfb/" + n[len(prefix) + 5:], zin.read(n))
        with zipfile.ZipFile(mpfb_install) as z:
            assert "mpfb/blender_manifest.toml" in z.namelist(), "repacked zip lacks manifest"
            result["mpfb_install_entries"] = len(z.namelist())
        log(f"repacked MPFB2: {result['mpfb_install_entries']} entries")
    except Exception as exc:  # noqa: BLE001
        return fail(result, "FAIL_REPACK_MPFB", error=str(exc))
    stage_done("repack_mpfb")

    # 4. write patched scripts into WORK/run/ (originals stay untouched)
    stage("write_scripts")
    try:
        def _read(name):
            with open(os.path.join(WORK, name)) as fh:
                return fh.read()

        def _write(name, src):
            path = os.path.join(RUN_DIR, name)
            os.makedirs(os.path.dirname(path), exist_ok=True)
            with open(path, "w") as fh:
                fh.write(src)
            log(f"wrote {path} ({len(src)} bytes)")

        _write("install_mpfb.py", INSTALL_MPFB_PY)
        _write("build_set.py", _read("build_set.py"))        # argv-based, no patch
        _write("build_kai.py", patch_build_kai(_read("build_kai.py")))
        _write("paint_kai_tee.py", patch_paint(_read("paint_kai_tee.py")))
        _write("fix_kai_left_arm.py", patch_fix(_read("fix_kai_left_arm.py")))
    except AssertionError as exc:
        return fail(result, "FAIL_PATCH", error=str(exc),
                    hint="A patch did not match — the uploaded script differs "
                         "from the version the patches were written for. "
                         "Re-upload the current scripts from the prj-017 folder.")
    stage_done("write_scripts")

    env_base = dict(os.environ)
    env_base["PRJ017_WORK"] = WORK
    # Font for the tee text: Blender 4.5.15 ships NO .ttf (only .woff2, which
    # PIL cannot use). The paint script finds DejaVuSans-Bold via matplotlib's
    # bundled fonts (PROVED working on Kaggle v2) or system DejaVu — no
    # download needed. (A Google Fonts download was tried on Kaggle and 404s:
    # DejaVu Sans went variable-font there. Do not re-add it.)

    # 5. install MPFB2 + load packs
    stage("install_mpfb")
    install_log = os.path.join(WORK, "install_mpfb.log")
    try:
        rc, secs = run_blender_script(
            blender_bin, os.path.join(RUN_DIR, "install_mpfb.py"),
            [mpfb_install] + pack_paths, env_base, install_log, timeout=1500)
    except subprocess.TimeoutExpired:
        return fail(result, "FAIL_INSTALL_MPFB_TIMEOUT",
                    log_tail=log_tail(install_log))
    result["install_mpfb_rc"] = rc
    result["install_mpfb_seconds"] = secs
    log(f"install_mpfb rc={rc} in {secs}s")
    tail = log_tail(install_log)
    if rc != 0 or "INSTALL_MPFB_DONE" not in tail:
        return fail(result, "FAIL_INSTALL_MPFB", rc=rc, log_tail=tail)
    try:
        with open(os.path.join(WORK, "mpfb_paths.json")) as fh:
            paths = json.load(fh)
        result["mpfb_data_dir"] = paths["data_dir"]
        env_base["MPFB_DATA_DIR"] = paths["data_dir"]
        suit = os.path.join(paths["data_dir"], "clothes", "male_casualsuit06")
        result["suit06_present"] = os.path.isdir(suit)
        if not os.path.isdir(suit):
            return fail(result, "FAIL_PACK_CONTENT", log_tail=tail)
    except Exception as exc:  # noqa: BLE001
        return fail(result, "FAIL_MPFB_PATHS", error=str(exc), log_tail=tail)
    stage_done("install_mpfb")

    # 6. paint the tee (runner python, PIL)
    stage("paint_tee")
    paint_log = os.path.join(WORK, "paint_tee.log")
    try:
        with open(paint_log, "w") as logfh:
            proc = subprocess.run(
                [sys.executable, os.path.join(RUN_DIR, "paint_kai_tee.py")],
                stdout=logfh, stderr=subprocess.STDOUT, env=env_base, timeout=600)
        rc, secs = proc.returncode, None
    except subprocess.TimeoutExpired:
        return fail(result, "FAIL_PAINT_TIMEOUT", log_tail=log_tail(paint_log))
    tee_path = os.path.join(WORK, "tex", "kai_tee_diffuse.png")
    result["paint_rc"] = rc
    result["tee_exists"] = os.path.exists(tee_path)
    result["tee_bytes"] = os.path.getsize(tee_path) if os.path.exists(tee_path) else 0
    log(f"paint rc={rc} tee_bytes={result['tee_bytes']}")
    if rc != 0 or not os.path.exists(tee_path) or result["tee_bytes"] < 100_000:
        return fail(result, "FAIL_PAINT", rc=rc, log_tail=log_tail(paint_log))
    stage_done("paint_tee")

    # 7. build the set (stage 1)
    stage("build_set")
    set_log = os.path.join(WORK, "build_set.log")
    try:
        rc, secs = run_blender_script(
            blender_bin, os.path.join(RUN_DIR, "build_set.py"),
            [BLEND_PATH], env_base, set_log, timeout=1500)
    except subprocess.TimeoutExpired:
        return fail(result, "FAIL_BUILD_SET_TIMEOUT", log_tail=log_tail(set_log))
    result["build_set_rc"] = rc
    result["build_set_seconds"] = secs
    log(f"build_set rc={rc} in {secs}s")
    if rc != 0 or not os.path.exists(BLEND_PATH):
        return fail(result, "FAIL_BUILD_SET", rc=rc, log_tail=log_tail(set_log))
    result["stage1_blend_bytes"] = os.path.getsize(BLEND_PATH)
    stage_done("build_set")

    # 8. build real Kai (stage 2)
    stage("build_kai")
    kai_log = os.path.join(WORK, "build_kai.log")
    try:
        rc, secs = run_blender_script(
            blender_bin, os.path.join(RUN_DIR, "build_kai.py"),
            [], env_base, kai_log, timeout=2400)
    except subprocess.TimeoutExpired:
        return fail(result, "FAIL_BUILD_KAI_TIMEOUT", log_tail=log_tail(kai_log))
    result["build_kai_rc"] = rc
    result["build_kai_seconds"] = secs
    log(f"build_kai rc={rc} in {secs}s")
    tail = log_tail(kai_log)
    if rc != 0 or "SAVED" not in tail:
        return fail(result, "FAIL_BUILD_KAI", rc=rc, log_tail=tail)
    with open(BLEND_PATH, "rb") as fh:
        result["blend_md5"] = hashlib.md5(fh.read()).hexdigest()
    result["blend_bytes"] = os.path.getsize(BLEND_PATH)
    log(f"rebuilt .blend: {result['blend_bytes']} bytes md5={result['blend_md5']}")
    stage_done("build_kai")

    # 9. left-arm fix
    stage("fix_arm")
    fix_log = os.path.join(WORK, "fix_arm.log")
    try:
        rc, secs = run_blender_script(
            blender_bin, os.path.join(RUN_DIR, "fix_kai_left_arm.py"),
            [], env_base, fix_log, timeout=900)
    except subprocess.TimeoutExpired:
        return fail(result, "FAIL_FIX_ARM_TIMEOUT", log_tail=log_tail(fix_log))
    result["fix_arm_rc"] = rc
    log(f"fix_arm rc={rc} in {secs}s")
    if rc != 0 or "LEFT ARM FIXED" not in log_tail(fix_log):
        return fail(result, "FAIL_FIX_ARM", rc=rc, log_tail=log_tail(fix_log))
    stage_done("fix_arm")

    # 9b. CPU PROBE: enumerate Cycles CPU devices (short timeout, fail-fast).
    # GitHub-hosted runners have no GPU; the render steps use CYCLES_DEVICE=CPU.
    stage("cpu_probe")
    probe_log = os.path.join(WORK, "cpu_probe.log")
    probe_expr = ("import bpy; prefs=bpy.context.preferences.addons['cycles'].preferences; "
                  "prefs.compute_device_type='NONE'; prefs.get_devices(); "
                  "print('CPU_DEVICES:', [(d.name, d.type) for d in prefs.devices])")
    try:
        with open(probe_log, "w") as _lf:
            _proc = subprocess.run(
                [blender_bin, "-b", "--factory-startup", "--python-expr", probe_expr],
                stdout=_lf, stderr=subprocess.STDOUT, env=env_base, timeout=180)
        result["cpu_probe_rc"] = _proc.returncode
        log(f"cpu probe rc={_proc.returncode}")
        log("cpu probe tail: " + log_tail(probe_log, 800).replace("\n", " | "))
    except subprocess.TimeoutExpired:
        result["cpu_probe_rc"] = "TIMEOUT"
        log("cpu probe TIMEOUT after 180s")
        return fail(result, "FAIL_CPU_PROBE_TIMEOUT", log_tail=log_tail(probe_log))
    stage_done("cpu_probe")

    result["verdict"] = "REBUILD_OK"
    save_result(result)
    log("REBUILD_DONE verdict=REBUILD_OK")
    log(f".blend: {BLEND_PATH} ({result['blend_bytes']} bytes, "
        f"md5 {result['blend_md5']})")
    log("NEXT: workflow step '1-frame CPU smoke test' (frame 0, pixel check), "
        "then step 'Render chunk' (FRAME_START..FRAME_END, CYCLES_DEVICE=CPU).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
