# PRJ-017 Paper Cut — GitHub Actions CPU render (backup route)

Status: **PREPARED, NOT YET DISPATCHABLE** (2026-11-27).
`gh` is installed on the VM but **not logged in**, and **no repo exists yet**
for this render. What is needed to go live is at the bottom of this file.

## Why this exists

Kaggle's chunked GPU render stalled on 2026-11-27 — the last 10 render
sessions were all cancelled (preemption-like), 0/900 frames, driver stopped
(see `../BUILD_NOTES.md` Stage 7b–7e). The user's own prior system lists
GitHub Actions as the slow CPU backup. This package prepares that route with
the Stage 7b fixes already applied (denoise OFF, relaxed pixel check,
fail-fast smoke test) — and with one more bug fixed (see Stage 7f below).

## What is in this folder (commit all of it to the repo root)

```
.github/workflows/render-chunk.yml   # the workflow (dispatch per chunk)
prj017/
  github_setup.py                    # rebuilds the scene in the runner
  build_set.py  build_kai.py         # the scene build (Stage 1 + 2)
  paint_kai_tee.py                   # "HowCome" tee (DejaVu via matplotlib)
  fix_kai_left_arm.py                # left-arm fix
  render_frames.py                   # Cycles render, 32 samples, denoise OFF
  skill/doc_pose.py                  # hidden dependency of build_kai/fix_arm
```

The workflow (`render-chunk.yml`) runs, in order: system libs → setup +
rebuild (~6–10 min) → **1-frame CPU smoke test with pixel check (fail-fast
gate)** → render the dispatched chunk → upload frames + logs as artifacts.
Dispatch: Actions → the workflow → Run workflow → `chunk_start` /
`chunk_end` (default 0–29) → Run. One run per chunk; dispatch several in
parallel (free tier allows 20 concurrent jobs — but read the storage warning
below first).

## Stage 7f — frame-naming bug found + fixed (2026-11-27)

`render_frames.py` used to set `scene.render.filepath = OUTDIR/"frame_"` on
every iteration. **Blender's `bpy.ops.render.render(write_still=True)` writes
to the EXACT filepath with NO frame number appended** — verified: frames 0
and 1 both saved to the same `/tmp/gh-nametest/frame_.png`, one file left on
disk. A 30-frame chunk would have left ONE file. No multi-frame render ever
completed on Kaggle, so this was never caught (r4-b "rendered frames 0 and 1"
— both into the same file; the orchestrator's `done == 30` check would have
failed the chunk).

Fix (in `render_frames.py`, and regenerated into all 30 Kaggle chunk kernels
— old kernels backed up in `../backup_pre_7f_fix/`): per-frame path
`frame_%04d` → `frame_0000.png`, `frame_0001.png`, … Verified with a 2-frame
low-res test: two distinct files. The workflow's smoke step reads
`frame_0000.png`, which is now correct. **The Kaggle post-reset retest cron
(Sat 05:45 IST) uses the regenerated chunks — this fix is already in them.**

## Measured numbers (the honest basis for the verdict)

Local 1-frame CPU smoke test, real scene, real settings (32 samples,
1080×1920, Cycles CPU, denoise OFF), run 2026-11-27 on this VM
(1.5 shared-CPU quota, 4 visible threads, 7 GB RAM):

- **Frame 0: 300.5 s** (5.0 min). `RENDER_FRAMES_DONE DONE 1 frames in 300.6 s`.
- Pixel check: **mean 124.6, stddev 54.8, PASS** — matches the Kaggle GPU
  smoke frame (124.7 / 54.8) almost exactly. The CPU render is correct.
- Frame size: **4,283,955 bytes** (1080×1920 PNG). 900 frames ≈ **3.9 GB**.

GitHub-hosted `ubuntu-latest` runners are 2-core (conservative; some GitHub
docs list the standard Linux runner as 4 vCPU / 16 GB — if 4-core, expect
about half the time). So Actions seconds/frame ≈ **150–300 s**.

The user's prior figures ("~510 s/frame, 176 frames then 350-min timeout")
do not reconcile with each other (510 s/f → ~40 frames in 350 min;
176 frames in 350 min → ~119 s/f) and were probably measured at different
settings. **Use the measured 300.5 s/frame as the anchor.**

## Chunk plan + minutes math

| | Conservative (300 s/f) | Optimistic (150 s/f, 4-core runner) |
|---|---|---|
| Setup + smoke per job | ~15 min | ~15 min |
| Frames per 350-min job | ~67 | ~134 |
| Workflow default chunk | 30 frames (~160 min/job) | 30 frames (~85 min/job) |
| Max safe chunk in 350 min | ~60 frames | ~120 frames |
| **Total for 900 frames** | **~4,500 min** | **~2,250 min** |
| Wall time, 30 chunks, 20-way parallel | ~6 h (if storage allowed it) | ~3 h |

**The binding constraint is NOT minutes — it is artifact storage.**
GitHub Free gives **500 MB** of artifact storage. One chunk is
30 × ~4.3 MB ≈ **129 MB**, so only ~3–4 chunks can sit stored at once.
Every chunk's artifact **must be downloaded and deleted promptly** after its
run, or later uploads will fail. Practical concurrency is therefore ~3–4
chunks per wave, not 20 — realistic wall time is **~21–27 h** if waves run
back-to-back (faster if artifacts are pulled + deleted as they land).

Minutes budget (verified against GitHub's billing docs, Nov 2026):

- **PUBLIC repo: standard runners are FREE and UNLIMITED.** 4,500 min = $0.
- **PRIVATE repo: $12/month = 2,000 Linux minutes.** 4,500 min needs
  2.25 months of budget → **not viable in one month as a private repo**
  (would take ~3 monthly cycles, or the repo must go public).

## Verdict: PARTIAL — viable with conditions, last resort only

- **Technically viable:** the workflow is ready, the scene renders correctly
  on CPU (300.5 s/frame measured, pixel-check PASS, matches the GPU frame).
- **Viable IF:** the repo is **public** (free unlimited minutes) AND
  artifacts are downloaded + deleted promptly (500 MB cap).
- **Not viable as a private repo in one month** (2,000 min budget vs
  ~4,500 min needed).
- **Slow:** ~100× slower per frame than Kaggle GPU (2–3 s vs ~300 s).
  The Kaggle post-reset retest (Sat 2026-11-28 05:45 IST, cron
  `prj017-kaggle-post-reset-retest`) is still the primary route; this is
  the backup the diagnosis skill describes — "GitHub Actions only as a
  slow CPU backup, because both are slower than the Kaggle chunked route".

## What is needed to go live (exact next step)

1. **A GitHub account + a repo** (public, for free unlimited minutes —
   e.g. `kartikwork8092/prj017-paper-cut-render`). No repo exists yet.
2. **Auth on this VM:** `gh auth login` (the github.com login is saved in
   the Secure Vault — the parent arranges it via browser/Secure Vault; do
   NOT paste any password/token in chat). Verify with `gh auth status`
   and `gh api user`.
3. **Commit this folder to the repo root** (so `.github/workflows/` and
   `prj017/` land as shown above) and push.
4. **Dispatch chunk 01** (frames 0–29) from Actions → Run workflow, watch
   the smoke step pass, then dispatch the rest in waves of ~3–4,
   downloading + deleting each artifact as it lands.
5. Frames arrive as `prj017-chunk-<start>-<end>` artifacts (30 PNGs each).
   Denoise + assemble on the VM afterwards (denoise is OFF in the render).

## GitHub Codespaces as an alternative (one-paragraph evaluation)

Codespaces is the interactive alternative to Actions for the same job: a free
personal account gets **120 core-hours/month + 15 GB storage** — 60 wall-clock
hours on a 2-core machine or 30 hours on a 4-core machine (no GPU available,
12-hour max session, 30-minute idle timeout). At the measured rate, the whole
900-frame video needs ~75 hours on 2 cores or ~37.5 hours on 4 cores, so the
free allowance covers **~80% of the video (about 720 of 900 frames on a
4-core machine)** — close but not the whole video in one month, and the
12-hour session cap means the render must be chunked and resumed by hand.
The same rebuild chain (`github_setup.py` + the 7 package files) runs
unchanged in a codespace terminal, frames are written straight to the
codespace disk (15 GB storage fits the ~3.9 GB of frames — no 500 MB
artifact cap), and you download them directly, so Codespaces avoids the
Actions storage bottleneck and lets you watch the render live; its costs are
hands-on babysitting, the monthly core-hour ceiling, and the grey zone of
running a long batch render in an interactive dev environment rather than a
CI job. Verdict: **better than Actions for a hands-on fallback** (no storage
cap, live monitoring, ~80% of the video free), but still a backup — Kaggle
GPU at 2–3 s/frame remains the route to beat, and Codespaces cannot finish
all 900 frames inside one free month.
