# PRJ-017 Stage 2 — Blender-side render script (runs INSIDE Blender on Kaggle).
# Opens nothing itself: launch as `blender -b prj017_blender_test.blend --python render_frames.py`.
# Config via environment: FRAME_START, FRAME_END, OUTDIR, CYCLES_DEVICE (GPU|CPU).
# Sets Cycles, 32 samples, NO denoise, 1080x1920, 30 fps; renders PNG frames
# frame_####.png; writes progress.json (updated per frame) and result.json at the end.
# Stage 7: OIDN denoise is OFF — every OIDN-on smoke render died on Kaggle
# (8/8 chunk attempts + v2/v3, session cancelled during the OIDN smoke test),
# while no-denoise renders complete (r3-b: frame 0 in 6.7 s). Denoise the PNGs
# in post on the VM instead.
# The .blend needs NO MPFB addon at render time (character is baked mesh + rig + keys).
import bpy, os, sys, json, time

FRAME_START = int(os.environ.get("FRAME_START", "0"))
FRAME_END = int(os.environ.get("FRAME_END", "899"))
OUTDIR = os.environ.get("OUTDIR", "/kaggle/working/frames")
DEVICE = os.environ.get("CYCLES_DEVICE", "GPU")
os.makedirs(OUTDIR, exist_ok=True)

scene = bpy.context.scene
scene.render.engine = "CYCLES"
scene.cycles.samples = 32
scene.cycles.use_denoising = False  # Stage 7: OIDN kills the Kaggle session; denoise in post
scene.cycles.denoiser = "OPENIMAGEDENOISE"  # inert while use_denoising is False
scene.cycles.max_bounces = 6
scene.render.resolution_x = 1080
scene.render.resolution_y = 1920
scene.render.resolution_percentage = 100
scene.render.fps = 30
scene.frame_start = FRAME_START
scene.frame_end = FRAME_END
scene.render.filepath = os.path.join(OUTDIR, "frame_")
scene.render.image_settings.file_format = "PNG"
scene.view_settings.view_transform = "AgX"
scene.view_settings.look = "AgX - Medium High Contrast"

# device selection (GPU = CUDA on the Kaggle T4; CPU = fallback for timing only)
gpu_found = []
if DEVICE.upper() == "GPU":
    try:
        prefs = bpy.context.preferences.addons["cycles"].preferences
        prefs.compute_device_type = "CUDA"
        prefs.get_devices()
        gpu_found = [d for d in prefs.devices if d.type == "CUDA"]
        for d in prefs.devices:
            d.use = (d.type == "CUDA")
        print("CUDA DEVICES:", [(d.name, d.type) for d in prefs.devices])
    except Exception as e:
        print("GPU SETUP FAILED:", e)
    scene.cycles.device = "GPU" if gpu_found else "CPU"
else:
    scene.cycles.device = "CPU"
print("RENDER DEVICE:", scene.cycles.device, "| frames:", FRAME_START, "-", FRAME_END)

result = {
    "device_requested": DEVICE,
    "device_used": scene.cycles.device,
    "gpu_devices": [d.name for d in gpu_found],
    "frame_start": FRAME_START,
    "frame_end": FRAME_END,
    "outdir": OUTDIR,
    "frames_done": 0,
    "seconds_per_frame": [],
    "verdict": "NOT_RUN",
}

def write_progress():
    with open(os.path.join(OUTDIR, "progress.json"), "w") as fh:
        json.dump(result, fh, indent=2)

# render frame by frame so a crash still leaves completed frames + progress
# NOTE (2026-11-27, Stage 7f): the filepath MUST carry the frame number.
# bpy.ops.render.render(write_still=True) writes to the EXACT filepath with
# NO frame number appended — the old code set filepath to OUTDIR/"frame_"
# every iteration, so every frame overwrote the same frame_.png and a
# 30-frame chunk left ONE file on disk. Verified: frames 0+1 both saved to
# /tmp/gh-nametest/frame_.png. Set a per-frame path here instead.
t_all = time.time()
for f in range(FRAME_START, FRAME_END + 1):
    t0 = time.time()
    scene.frame_set(f)
    scene.render.filepath = os.path.join(OUTDIR, "frame_%04d" % f)
    bpy.ops.render.render(write_still=True)
    dt = time.time() - t0
    result["frames_done"] += 1
    result["seconds_per_frame"].append(round(dt, 1))
    avg = sum(result["seconds_per_frame"]) / len(result["seconds_per_frame"])
    print(f"FRAME {f} done in {dt:.1f}s (avg {avg:.1f}s) [{result['frames_done']}/{FRAME_END - FRAME_START + 1}]", flush=True)
    write_progress()

total = time.time() - t_all
result["total_seconds"] = round(total, 1)
result["avg_seconds_per_frame"] = round(total / max(1, result["frames_done"]), 1)
result["verdict"] = "DONE" if result["frames_done"] == (FRAME_END - FRAME_START + 1) else "PARTIAL"
with open(os.path.join(OUTDIR, "result.json"), "w") as fh:
    json.dump(result, fh, indent=2)
print("RENDER_FRAMES_DONE", result["verdict"], result["frames_done"], "frames in", round(total, 1), "s")
