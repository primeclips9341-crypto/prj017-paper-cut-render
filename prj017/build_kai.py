# PRJ-017 Stage 2: replace Kai_PROXY with the real MPFB2 Kai in the stage-1 .blend.
# Keeps the set, all 13 cameras, the hook camera push-in; re-targets the hook
# animation (arm yank + wince + head tilt) onto the real rig; binds cameras
# across 0-899 (13 slices x ~69 frames) and extends the wince hold + blinks.
# Run: blender -b --factory-startup -P build_kai.py -- <blend>
import bpy, sys, os, math, addon_utils
from mathutils import Vector, Matrix

FOLDER = os.path.expanduser("~/workspace/goals/zack-d-films-study-and-new-video-rebuild/files/prj-017-paper-cut-blender")
BLEND = os.path.join(FOLDER, "prj017_blender_test.blend")
TEX = os.path.join(FOLDER, "tex", "kai_tee_diffuse.png")
SKILL = os.path.expanduser("~/workspace/custom-skills/zack-3d-short/scripts")
sys.path.insert(0, SKILL)
import doc_pose as D

X = Vector((1, 0, 0)); Y = Vector((0, 1, 0)); Z = Vector((0, 0, 1))

bpy.ops.wm.open_mainfile(filepath=BLEND)
scene = bpy.context.scene
print("OPENED", BLEND, "| objects:", len(bpy.data.objects))

# ---------------------------------------------------------------- 1. delete the proxy
kai_root = bpy.data.objects.get("Kai_proxy")
assert kai_root is not None, "Kai_proxy not found"
bpy.ops.object.select_all(action="DESELECT")
kai_root.select_set(True)
bpy.context.view_layer.objects.active = kai_root
bpy.ops.object.select_grouped(type="CHILDREN_RECURSIVE")
bpy.ops.object.delete()
bpy.data.objects.remove(kai_root, do_unlink=True)  # the empty itself survives select_grouped
print("PROXY DELETED, remaining Kai objects:", [o.name for o in bpy.data.objects if "Kai" in o.name or "HowCome" in o.name])

# ---------------------------------------------------------------- 2. build real Kai with MPFB2
addon_utils.enable("bl_ext.user_default.mpfb", default_set=True)
from bl_ext.user_default.mpfb.services.humanservice import HumanService
from bl_ext.user_default.mpfb.services.faceservice import FaceService
print("MPFB READY")

def sym(**kw):
    out = {}
    for k, v in kw.items():
        if k.endswith("_"):
            out[k[:-1] + "Left"] = v; out[k[:-1] + "Right"] = v
        else:
            out[k] = v
    return out

EXPR = {
    "neutral": sym(mouthSmile_=0.12),
    "wince": sym(eyeWide_=0.35, browInnerUp=0.9, browOuterUp_=0.6, jawOpen=0.55, mouthFunnel=0.2,
                 eyeSquint_=0.75, cheekSquint_=0.55, noseSneer_=0.35, mouthFrown_=0.5,
                 mouthStretch_=0.3, browDown_=0.5, mouthLowerDown=0.25),
    # v03: per-shot expressions. The v02 wince read as SHOCK (wide eyes, open
    # mouth, head back) — the Layer 7 flinch test needs PAIN (squint/grimace,
    # head forward). Question = puzzled brow for S3; triumph = smile for S12.
    "pain": sym(eyeSquint_=0.9, cheekSquint_=0.8, browDown_=0.8, browInnerUp=0.1,
                noseSneer_=0.5, mouthFrown_=0.85, mouthStretch_=0.5, jawOpen=0.25,
                mouthLowerDown=0.1, eyeWide_=0.05),  # v03r4: jawOpen 0.1->0.25 + mouthFrown_ 0.7->0.85 — the v03r3 pain at f45 read as mild concern (the face was small AND the grimace was too closed-mouthed); a more open grimace reads as pain at phone size
    "question": sym(browInnerUp=0.7, browOuterUp_=0.4, eyeWide_=0.3, mouthFrown_=0.2,
                    jawOpen=0.05, eyeSquint_=0.1),
    "triumph": sym(mouthSmile_=0.8, browInnerUp=0.5, eyeSquint_=0.5, cheekSquint_=0.6,
                   jawOpen=0.15, browOuterUp_=0.4, eyeWide_=0.1),
}
BOOST = 1.6

def T(n, v):
    return {"target": n, "value": v}

def make_kai():
    info = HumanService._create_default_human_info_dict()
    info["phenotype"].update({
        "gender": 1.0, "age": 0.5, "muscle": 0.5, "weight": 0.5, "height": 0.5,
        "proportions": 0.5,
        "race": {"caucasian": 0.85, "asian": 0.05, "african": 0.10},
    })
    info["targets"] = [T("head-oval", 0.2), T("r-eye-scale-incr", 0.25), T("l-eye-scale-incr", 0.25)]
    info["rig"] = "default"
    info["eyes"] = "high-poly/high-poly.mhclo"
    info["eyebrows"] = "eyebrow001/eyebrow001.mhclo"
    info["eyelashes"] = "eyelashes01/eyelashes01.mhclo"
    info["teeth"] = "teeth_base/teeth_base.mhclo"
    info["tongue"] = "tongue01/tongue01.mhclo"
    info["hair"] = "short01/short01.mhclo"
    info["clothes"] = ["male_casualsuit06/male_casualsuit06.mhclo", "shoes05/shoes05.mhclo"]
    info["skin_mhmat"] = "young_caucasian_male/young_caucasian_male.mhmat"
    info["skin_material_type"] = "ENHANCED_SSS"
    st = HumanService.get_default_deserialization_settings()
    st["scale"] = 0.1
    before = set(bpy.data.objects)
    body = HumanService.deserialize_from_dict(info, st)
    new = [o for o in bpy.data.objects if o not in before]
    arm = next(o for o in new if o.type == "ARMATURE")
    arm.name = "Kai_rig"; body.name = "Kai_body"
    # swap the suit diffuse for our painted teal "HowCome" tee
    img = bpy.data.images.load(TEX, check_existing=True)
    suit = "male_casualsuit06"
    for o in new:
        for sl in getattr(o, "material_slots", []):
            m = sl.material
            if m and m.node_tree and suit in (m.name.lower() + " " + " ".join(
                    n.image.filepath.lower() for n in m.node_tree.nodes
                    if n.type == "TEX_IMAGE" and n.image)):
                for n in m.node_tree.nodes:
                    if n.type == "TEX_IMAGE" and n.image and "diffuse" in n.image.filepath.lower():
                        n.image = img; print("TEX", o.name, m.name)
    for o in new:
        if o.type == "MESH" and suit in o.name.lower():
            dm = o.modifiers.new("ClothOut", "DISPLACE"); dm.strength = 0.006; dm.mid_level = 0.0
    def walk(nt):
        for n in nt.nodes:
            if n.type == "BSDF_PRINCIPLED":
                n.inputs["Roughness"].default_value = max(n.inputs["Roughness"].default_value, 0.5)
                try: n.inputs["Coat Weight"].default_value = 0.0
                except Exception: pass
            if n.type == "GROUP" and n.node_tree: walk(n.node_tree)
    for sl in body.material_slots:
        if sl.material and sl.material.node_tree: walk(sl.material.node_tree)
    # load every face unit we use so the shape keys exist, then reset
    allk = {}
    for e in EXPR.values(): allk.update({k: 0.01 for k in e})
    allk.update({"eyeBlinkLeft": 0.01, "eyeBlinkRight": 0.01})
    FaceService.set_expression(body, allk)
    print("BODY Kai", tuple(round(v, 2) for v in body.dimensions),
          len(body.data.shape_keys.key_blocks), "keys")
    return arm, body, new

ARM, BODY, NEW = make_kai()
print("NEW OBJECTS:", [o.name for o in NEW])

# hair: force dark brown (short dark-brown hair per the Kai lock)
for o in NEW:
    if o.type == "MESH" and "hair" in o.name.lower():
        for sl in o.material_slots:
            m = sl.material
            if m and m.node_tree:
                for n in m.node_tree.nodes:
                    if n.type == "BSDF_PRINCIPLED":
                        cur = tuple(n.inputs["Base Color"].default_value[:3])
                        print("HAIR MAT", m.name, "was", tuple(round(c, 2) for c in cur))
                        n.inputs["Base Color"].default_value = (0.16, 0.10, 0.06, 1.0)
                        n.inputs["Roughness"].default_value = 0.7

# ---------------------------------------------------------------- 3. seat Kai (face +Y, hips on the chair, head at proxy height)
ARM.rotation_euler = (0, 0, math.pi)   # MPFB faces -Y by default; our scene faces +Y
ARM.location = (0.15, -0.98, 0.0)
bpy.context.view_layer.update()
P = ARM.pose.bones
# relaxed hands first (never the stiff base pose)
bpy.context.view_layer.objects.active = ARM
bpy.ops.object.mode_set(mode="POSE")
D.relaxed_hands(ARM)
bpy.ops.object.mode_set(mode="OBJECT")
# sit: thighs forward, shins down, feet flat
for side in ("L", "R"):
    D.rot_world(ARM, P["upperleg01." + side], X, 90)     # thigh forward (+Y)
    D.rot_world(ARM, P["lowerleg01." + side], X, -90)    # shin down
    D.rot_world(ARM, P["foot." + side], X, 90)           # foot flat
bpy.context.view_layer.update()
head_z = (ARM.matrix_world @ P["head"].head).z
print("HEAD Z at root 0:", round(head_z, 3))
ARM.location.z = 1.20 - head_z   # head centre target ~1.20 (proxy head was 1.22)
bpy.context.view_layer.update()
head_z = (ARM.matrix_world @ P["head"].head).z
hip_z = (ARM.matrix_world @ P["upperleg01.L"].head).z
ankle_z = (ARM.matrix_world @ P["foot.L"].head).z
print(f"SEATED head_z={head_z:.3f} hip_z={hip_z:.3f} ankle_z={ankle_z:.3f} root_z={ARM.location.z:.3f}")

# ---------------------------------------------------------------- v04: fingernail on the index fingertip (S2 polish)
# v03's fingertip read as a featureless capsule (no nail, no crease — L3 #2).
# The nail is a small flattened sphere bone-parented to finger1-3.R, sitting
# on the dorsal side of the distal fingertip. Local offset (0, 0.006, 0.007):
# 6mm along the bone from its head (mid-tip), 7mm in local +Z (just above the
# skin; the finger's radius is ~5mm). Scale (0.0055, 0.0045, 0.0012) = ~11mm
# wide, 9mm long, 2.4mm thick. If the EEVEE preview shows it on the wrong
# side of the finger, flip the Z sign (local +Z is the MPFB finger's dorsal
# side in the rest pose — verify, don't assume).
_nail_mat = bpy.data.materials.new("NailMat")
_nail_mat.use_nodes = True
_nbsdf = _nail_mat.node_tree.nodes["Principled BSDF"]
_nbsdf.inputs["Base Color"].default_value = (0.97, 0.90, 0.86, 1.0)
_nbsdf.inputs["Roughness"].default_value = 0.35
bpy.ops.mesh.primitive_uv_sphere_add(radius=1.0, segments=16, ring_count=8)
nail = bpy.context.active_object
nail.name = "Fingernail_R"
nail.data.materials.append(_nail_mat)
nail.parent = ARM
nail.parent_type = 'BONE'
nail.parent_bone = 'finger1-3.R'
nail.location = (0, 0.006, -0.007)  # v04r3: Z +0.007 -> -0.007 (FLIPPED) — the v04r2 full-res S2 showed NO nail on the fingertip (a smooth featureless capsule), even though Gate 0 A9 confirmed it exists (2/11 hand points grazed by Fingernail_R in S13). Local +Z is the finger's PALMAR side (facing down/away from the camera) in the POSED orientation, not the dorsal side as the rest-pose comment assumed. Flipping to -0.007 puts it on the DORSAL side (facing up/toward the camera). Verify on the full-res S2 re-render — if it is still invisible, the nail is buried and needs a bigger offset, not another flip.
nail.scale = (0.0065, 0.0055, 0.0015)  # v04r2: 11x9mm -> 13x11mm, thicker (2.4->3mm) — v04's nail was present (Gate 0 A9: 2/11 hand points grazed by Fingernail_R in S13, so it IS on the camera-facing side) but invisible in the 270x480 previews (11mm, pale pink on skin = ~8px, low contrast). Bigger + a touch whiter so it reads at phone size. Z stays 0.007 (sitting ON the skin — the finger's radius is ~5mm, the nail's bottom is at 5.5mm; moving it out would float it off the finger).
bpy.context.view_layer.update()
print("NAIL parented to finger1-3.R at local", tuple(round(v, 4) for v in nail.location))

# ---------------------------------------------------------------- 4. two-bone IK reach helper
def ik_reach(side, target, pole):
    """aim upperarm+forearm so the wrist lands on target (2-bone analytic IK)."""
    sh = ARM.matrix_world @ P["upperarm01." + side].head
    up_len = P["upperarm01." + side].length + P["upperarm02." + side].length
    fo_len = P["lowerarm01." + side].length + P["lowerarm02." + side].length
    T = Vector(target)
    dvec = T - sh
    d = dvec.length
    d = min(d, (up_len + fo_len) * 0.995)
    u = dvec.normalized()
    a = (up_len ** 2 - fo_len ** 2 + d ** 2) / (2 * d)
    h = math.sqrt(max(0.0, up_len ** 2 - a ** 2))
    pole_v = Vector(pole)
    p_perp = pole_v - pole_v.dot(u) * u
    p_perp.normalize()
    elbow = sh + a * u + h * p_perp
    D.aim(ARM, P["upperarm01." + side], elbow - sh)
    D.aim(ARM, P["upperarm02." + side], elbow - sh)
    D.aim(ARM, P["lowerarm01." + side], T - elbow)
    D.aim(ARM, P["lowerarm02." + side], T - elbow)
    bpy.context.view_layer.update()
    wrist = ARM.matrix_world @ P["wrist." + side].head
    print(f"IK {side}: wrist->target { (wrist - T).length:.3f} m  wrist={tuple(round(v,2) for v in wrist)}")
    return wrist

# v02 POLE_R: right-arm IK pole. v01 pole (0.4, 0, -1.0) drove the elbow DOWN
# into the torso in the yanked pose (elbow buried at (0.28, -0.877, 0.765),
# inside the tee — the "elbow gap" / detached-forearm look). This pole flares
# the elbow OUT (+x) and FORWARD (+y), outside the torso, at every R pose.
POLE_R = (1.0, 1.5, 0.0)

def key_fingers(side, frame):
    """key the index-finger chain so its aim is explicit per segment (v01 left
    the f0 aim unkeyed, so it persisted silently across cuts)."""
    D.key_bones(ARM, [f"finger1-{j}.{side}" for j in (1, 2, 3)], frame)
def key_arm_bones(side, frame):
    D.key_bones(ARM, [f"{b}.{side}" for b in
                      ("shoulder01", "upperarm01", "upperarm02", "lowerarm01", "lowerarm02", "wrist")], frame)

def aim_index_finger(target, side="R"):
    """Aim the WHOLE index-finger chain at a target point (proximal->distal).

    v03: aiming only finger1-1 leaves finger1-2/3 bent UP on the MPFB2 rest
    curl (rotation_euler (0,0,0) is the rest curl, NOT straight) — the tip
    lands 3 cm short/above the target (measured f69: tip 0.033 m from the
    CutLine, finger1-3 pointing +0.16 in z). Aiming each segment at the
    target in order, with a view-layer update between aims, puts the tip ON
    the target (knuckle->target 0.103 m vs finger length 0.105 m).
    v03r9: side parameter (default "R" — the existing R calls are unaffected;
    the S12 L hand needs its fingers aimed UP at the paper's bottom edge)."""
    for j in (1, 2, 3):
        pb = P[f"finger1-{j}.{side}"]
        head = ARM.matrix_world @ pb.head
        D.aim(ARM, pb, target - head)
        bpy.context.view_layer.update()

# right arm f0: hand at the paper (fingertip touches the sheet edge)
CUTLINE = Vector((0.21, -0.50, 0.7535))  # v04: the f0 + loop-reach aim is the
# CUTLINE (the red dash), NOT the paper centre — v03 aimed at the paper
# centre (0.16,-0.56), so at f0 the fingertip gripped the knife handle
# 10.6cm from the red dash (L7 flinch FAIL). v04: fingertip ON the CutLine.
# wrist target: 8 cm short of the CutLine along the reach direction (index finger bridges it)
sh_r = ARM.matrix_world @ P["upperarm01.R"].head
reach_dir = (CUTLINE - sh_r).normalized()
wrist_t = CUTLINE - reach_dir * 0.08
# index finger straight (pointing), other fingers stay curled
for j in (1, 2, 3):
    pb = P.get(f"finger1-{j}.R")
    if pb:
        pb.rotation_mode = "XYZ"; pb.rotation_euler = (0, 0, 0)
ik_reach("R", wrist_t, POLE_R)
# point the index finger at the CutLine: aim the WHOLE chain (v03 — aiming
# only the knuckle leaves the tip 3 cm short on the MPFB2 rest curl)
aim_index_finger(CUTLINE)
# v04 Newton step: the finger bridges the 8cm wrist gap, but the tip lands
# ~2.4cm from the CutLine on the first pass (measured 0.024m) — shift the
# wrist by the tip error and re-aim, so the fingertip lands ON the line
# (the flinch test needs the fingertip ON the red dash, not beside it).
_tip = ARM.matrix_world @ P["finger1-3.R"].tail
_err = _tip - CUTLINE
wrist_t = wrist_t - _err
ik_reach("R", wrist_t, POLE_R)
aim_index_finger(CUTLINE)
_tip2 = ARM.matrix_world @ P["finger1-3.R"].tail
print(f"FINGERTIP NEWTON: err {tuple(round(v,3) for v in _err)} -> tip->CutLine {(_tip2 - CUTLINE).length:.3f} m")
key_arm_bones("R", 0)
key_fingers("R", 0)
# left arm f0: relaxed, hand near the lap (fix_kai_left_arm.py re-keys f0
# to the DESK rest after this script runs — see that file)
ik_reach("L", (-0.02, -0.70, 0.58), (-0.4, 0.0, -1.0))
key_arm_bones("L", 0)
# fingertip measurement
tip = ARM.matrix_world @ P["finger1-3.R"].tail
print(f"FINGERTIP->CUTLINE { (tip - CUTLINE).length:.3f} m  tip={tuple(round(v,2) for v in tip)}")

# v04 S1: HOLD the extended macro pose f0->f49, then a HARD CUT (snap) at
# f50 to the yanked chest pose, held f50->f68. The v03 yank at f20 whipped
# the arm (and the camera dollied macro->face over f0->f30), so the opening
# moved at 0.3s (x14.4 peak — broke sync L2/L4) and the fingertip left the
# frame before 1.5s (flinch FAIL). v04: NO motion before the f50 cut — the
# fingertip stays ON the CutLine, held >=1.0s (f0->f49 = 1.63s), and the
# body part is still in frame at 1.5s (f45). The f49->f50 arm snap AND the
# camera jump are both masked by the edit's f50 cut (seg 1 ends f49, seg 2
# starts f50). The finger keeps aiming at the CutLine in both poses (from
# the chest it points back at the paper it just left — natural).
ik_reach("R", wrist_t, POLE_R)
aim_index_finger(CUTLINE)
key_arm_bones("R", 49)
key_fingers("R", 49)
# right arm f50: yanked back to the chest (snap hidden by the f50 cut)
ik_reach("R", (0.10, -0.82, 0.95), POLE_R)
aim_index_finger(CUTLINE)
key_arm_bones("R", 50)
key_fingers("R", 50)
# HOLD the yanked arm + fingers through f68 (the end of S1). Without this,
# the arm interpolates f50 -> f69 (the S2 hover pose) DURING S1, so the hand
# drifts from the chest back down to the paper across f50-68 and exits the
# bottom of the reaction frame by f68. The snap to the hover then lands on
# the f68->f69 cut (hidden), where it belongs.
key_arm_bones("R", 68)
key_fingers("R", 68)
# (v04: the old f149 yanked HOLD is DELETED — in v03 the R arm stayed yanked
# through S3, so f149 held it; in v04 S3's R arm rests on the desk (keyed
# f138/f206), and the f149 yanked hold sat INSIDE S3, dragging the arm back
# to the chest mid-shot — the wrist measured yanked (0.095,-0.762,0.914) at
# f172 instead of the desk rest. The yanked pose is only needed f50-f68.)
# hold the yanked pose until the loop reach starts (f828)
key_arm_bones("R", 828)
ik_reach("R", wrist_t, POLE_R)   # loop seam: reaching for the paper again
# re-aim the index finger at the CutLine for the loop reach (whole chain, v04)
aim_index_finger(CUTLINE)
key_arm_bones("R", 860)
key_fingers("R", 860)

# ---------------------------------------------------------------- v03: S2 fingertip-ON-the-line pose + S12 grip pose
# S2 (f69-137): the right hand returns to the paper, fingertip TOUCHING the
# CutLine — the "fingertip macro" S2 promises (v02: fingertip hovered 1 cm
# above the paper and 2.1 cm right / 2.3 cm forward of the line — the "9%
# from the red line" fail, and the depth gap is what broke the focus).
# Wrist moved so the fingertip lands ON (0.21, -0.50, 0.754): v03r1 measured
# the fingertip at (0.217, -0.482, 0.781) with the wrist at (0.189, -0.543,
# 0.841) — offset (+0.028, +0.061, -0.060) — so one Newton step puts the wrist
# at (0.182, -0.561, 0.814). Re-verified by diag_v03.py on the rebuilt .blend.
# The f68->f69 and f137->f138 snaps are hidden by the S1->S2 and S2->S3 cuts.
HOVER_WRIST = Vector((0.182, -0.561, 0.814))
# CUTLINE is defined above (v04: the f0 + loop aim) — same vector, do not redefine.
ik_reach("R", HOVER_WRIST, (1.0, 0.5, 0.0))
aim_index_finger(CUTLINE)
key_arm_bones("R", 69)
key_fingers("R", 69)
key_arm_bones("R", 137)
key_fingers("R", 137)
# v04r2: S3 the RIGHT arm rests ON THE LAP (wrist (0.30,-0.70,0.50)) — the
# v04 desk rest (0.20,-0.60,0.785) put the hand ON the LooseSheet, and Gate 0
# r1 FAILED S3 A1 (LooseSheet 3/5 occluded by Kai_body, occluder 0.678m vs
# subject 0.682m — the hand is 4mm in front of the paper along the camera
# ray). The v04 comment claimed the hand was "out of the S3 frame (right of
# the meter)" — WRONG; the S3 preview shows it gripping the paper's edge.
# The lap rest is below the desk (z 0.50 < desk top 0.75), so it is out of
# the S3 frame entirely and the paper is unoccluded. The S3 shot is a
# desk-level paper/knife/meter split — it needs NO hand in it. The
# f137->f138 and f206->f207 snaps are hidden by the S2->S3 and S3->S4 cuts
# (same as the desk rest was). The lap rest is the same pose f276/f413 use,
# so the arm simply HOLDS it from f138 through f413.
ik_reach("R", (0.30, -0.70, 0.50), POLE_R)
key_arm_bones("R", 138)
key_fingers("R", 138)
key_arm_bones("R", 206)
key_fingers("R", 206)
# v03r7b: REVERT — the L arm stays on the DESK (the lap move broke Gate 0
# A1: the L sleeve, swinging down to the lap, occluded the S5 microscope
# 5/5 and the S6 paper 3/5 — Kai_body at 0.653m/0.869m. The L arm's desk
# pose (wrist (-0.32,-0.58,0.76)) keeps the sleeve clear of the S5/S6
# rays. The R arm STAYS on the lap (it does not block the S5/S6 subjects,
# which are on the left — its forearm is a framing element at the top,
# not an occluder). The L arm's f276/f413 lap keys are REMOVED; the f758
# re-key returns to the desk pose.
ik_reach("R", (0.30, -0.70, 0.50), POLE_R)
key_arm_bones("R", 276)
key_fingers("R", 276)
key_arm_bones("R", 413)
key_fingers("R", 413)

# S12 payoff (f759-827): the LEFT hand raises to hold the PayoffPaper sheet
# up at chest height. v03r6: the wrist goes 0.10m IN FRONT of the paper
# (y -0.60 vs paper -0.70) and AT its bottom edge (z 0.95 vs edge 0.946),
# AND 0.10m RIGHT of the paper's centre (x 0.15 vs paper 0.05) — the RIGHT
# shift compensates for PERSPECTIVE: the S12 camera (0.30,0.95,1.25) is
# close (1.68m) and to the right, so a hand 0.10m in front of the paper
# (y -0.60 vs -0.70) projects ~25% LEFT of the paper in the image (the
# v03r5 S12 had the L hand at x 45% while the paper sat at x 85%, even
# though both were at world x 0.05 — the depth gap shifts the nearer hand
# left). At x 0.15 the hand projects ONTO the paper (x ~85%), with the
# fingers wrapping UP IN FRONT of the sheet. (v03r5 had the wrist at
# (0.05,-0.60,0.95) — in front and at the edge, but at the paper's x, so
# perspective pushed it left of the sheet.) The desk-rest pose is re-keyed
# at f758 so the arm HOLDS still through S3/S11 — it has no other keys
# after f0 and would otherwise drift across the f0->f759 span. Snaps at
# f758->f759 and f827->f828 are hidden by the S11->S12 and S12->S13 cuts.
# (v04: the f758 re-key is the DESK pose at (-0.32,-0.58,0.76) — UNCHANGED
# from v03. The v04 attempt to move the wrist further left (-0.55,-0.55)
# FAILED: the arm's max reach is only 0.519m (upper 0.254 + fore 0.264)
# and the shoulder sits at (-0.038,-0.959,0.999), so (-0.55,-0.55,0.76) is
# 0.697m away — OUT OF REACH; the IK clamped it and the wrist floated at
# (-0.417,-0.660,0.812), 0.181m from the target and 6cm above the desk.
# Even v03's (-0.32,-0.58,0.76) is 0.529m (13mm past max reach) — the wrist
# lands ~13mm short, effectively on the desk. The L-arm diagonal band in
# S5/S6 is NOT fixable by moving the wrist (the shoulder sits almost
# directly above the SawPaper, so the elbow is always near the paper);
# the fix is a CAMERA re-board (see diag_cand.py) or moving the paper to
# the desk's front edge (deferred — a bigger re-board). fix_kai_left_arm.py
# sets the same pose at f0.)
ik_reach("L", (-0.32, -0.58, 0.76), (-0.4, 0.0, -1.0))
key_arm_bones("L", 758)
ik_reach("L", (0.05, -0.60, 0.93), (-0.4, 0.4, 0.2))  # v04r2: wrist 0.88 -> 0.93 — v04's wrist sat 6.6cm BELOW the PayoffPaper's bottom edge (0.946), so the fingers barely reached it and the S12 preview showed the paper FLOATING above the hand (the grip did not read). At 0.93 the wrist is 1.6cm below the edge, so the fingers (aimed up) sit clearly ON the paper's face and the grip reads. The wrist is still BELOW the edge (0.93 < 0.946), so the forearm stays below the paper and cannot occlude it (the v03r8 failure was a wrist AT 0.95, above the edge, putting the forearm in front of the paper — Gate 0 A1 5/5). Gate 0 r2 re-checks A1 on the PayoffPaper; if it fails, drop the wrist back to 0.88.
# v04r3: pole (-0.8,0.4,0.2) -> (-0.4,0.4,0.2) — the v04r2 full-res S12 showed the L elbow jutting to the frame's right edge (83% of the frame width), the forearm a long diagonal crossing the chest — a sprawled, contorted arm. The -0.8 pole flares the elbow too far left (world -X = image right in S12). Halving the x-flare brings the elbow in toward the torso for a more natural hold. The wrist (the IK target) does not move, so A9/A1 are unaffected — verify on the full-res S12 re-render.
aim_index_finger(Vector((0.05, -0.60, 1.08)), "L")
key_arm_bones("L", 759)
key_fingers("L", 759)
key_arm_bones("L", 827)
key_fingers("L", 827)
key_arm_bones("L", 759)
key_arm_bones("L", 827)
ik_reach("L", (-0.32, -0.58, 0.76), (-0.4, 0.0, -1.0))
key_arm_bones("L", 828)
# v04: the RIGHT hand rests ON THE DESK during S12 (wrist (0.20,-0.60,0.785),
# fingers aimed forward onto the desk at (0.20,-0.44,0.76)) — v03's lap rest
# (0.30,-0.70,0.50) put the wrist 0.208m BELOW the desk top and 0.384m
# behind the DeskFront panel, so the forearm ended in a smooth rounded
# stump at the desk (ANATOMY FAIL, never-waivable; Gate 0 had no hand
# check). The desk rest is 0.035m ABOVE the desk surface (z 0.785 vs 0.75)
# and 0.15m RIGHT of the paper (x 0.20 vs 0.05) — in the S12 frame's right
# portion, clear of the knife (0.09,-0.61) and the eraser (0.30,-0.48).
# The lap rest is HELD at f758 (explicit key) so the arm does not drift
# across S7-S11; the f758->f759 snap to the desk is hidden by the S11->S12
# cut. The snap back to the yank at f828 is hidden by the S12->S13 cut.
ik_reach("R", (0.30, -0.70, 0.50), POLE_R)
key_arm_bones("R", 758)
ik_reach("R", (0.20, -0.60, 0.785), POLE_R)
aim_index_finger(Vector((0.20, -0.44, 0.76)), "R")
key_arm_bones("R", 759)
key_fingers("R", 759)
key_arm_bones("R", 827)
key_fingers("R", 827)
# PayoffPaper visible ONLY during S12 (f759-827); hidden on every other frame
# so it never floats in mid-air in S1/S3/S13.
_sheet = bpy.data.objects.get("PayoffPaper")
if _sheet is not None:
    # Key BOTH hide_render and hide_viewport: Gate 0's raycast uses the
    # view-layer depsgraph, which still contains a hide_render-only object,
    # so the sheet (standing at (0.05,-0.70,1.02)) occluded the S5 SawPaper
    # in the raycast even though it never renders outside S12.
    for _f, _h in ((0, True), (758, True), (759, False), (827, False), (828, True)):
        _sheet.hide_render = _h
        _sheet.hide_viewport = _h
        _sheet.keyframe_insert(data_path="hide_render", frame=_f)
        _sheet.keyframe_insert(data_path="hide_viewport", frame=_f)
    print("PAYOFFPAPER visibility keyed f759-827")
else:
    print("WARNING: PayoffPaper object not found — S12 staging incomplete")

# ---------------------------------------------------------------- 5. expressions + head tilt + blinks (v03: per-shot)
def set_expr_keys(frame, strength, recipe="wince"):
    kb = BODY.data.shape_keys.key_blocks
    want = EXPR[recipe]
    for k in kb:
        if not k.name.startswith("!ex-"):
            continue
        k.value = min(1.0, want.get(k.name[4:], 0.0) * BOOST * strength)
        k.keyframe_insert("value", frame=frame)

# v03: PAIN grimace at frame 1 (event already happening — the flinch test),
# question at S3, triumph at S12, pain again at the loop. Transitions are
# hidden by cuts (Kai is off-screen in S2 and S4-S11), so the morphs never show.
set_expr_keys(0, 1.0, "pain")
set_expr_keys(25, 1.0, "pain")
set_expr_keys(68, 1.0, "pain")      # hold through S1
set_expr_keys(138, 0.7, "question") # S3: puzzled "why does it hurt most?"
set_expr_keys(206, 0.7, "question")
set_expr_keys(759, 1.0, "triumph")  # S12 payoff: triumph, paper beats knife
set_expr_keys(827, 1.0, "triumph")
set_expr_keys(828, 1.0, "pain")     # loop seam: back to pain (matches f0)
set_expr_keys(860, 1.0, "pain")
set_expr_keys(899, 1.0, "pain")

def key_head_tilt(frame, delta_deg=None):
    """Rotate the head by delta_deg (RELATIVE, world X) and key it.
    delta None = key the current orientation (hold)."""
    if delta_deg is not None:
        D.rot_world(ARM, P["head"], X, delta_deg)
    P["head"].keyframe_insert("rotation_quaternion" if P["head"].rotation_mode == "QUATERNION" else "rotation_euler", frame=frame)

# v03 head tilt (absolute: pain +5/+6 forward-down toward the cut, question
# -3, triumph -5 chin-up, loop back to +5). rot_world is RELATIVE — deltas
# accumulate: 0 -> +5 -> +6 -> -3 -> -5 -> +5.
key_head_tilt(0, +5)    # pain: head forward/down toward the cut
key_head_tilt(25, +1)   # deepen to +6
key_head_tilt(68)       # hold +6 through S1
key_head_tilt(138, -9)  # question: -3 (head back, quizzical)
key_head_tilt(206)      # hold -3 through S3
key_head_tilt(759, -2)  # triumph: -5 (chin up)
key_head_tilt(827)      # hold -5 through S12
key_head_tilt(828, +10) # loop: snap back to +5 (hidden by the cut)
key_head_tilt(860)      # hold +5
key_head_tilt(899)      # hold +5 to the end
# blinks: f45 (hook preview) + every ~150 frames after
blink_keys = [k for k in BODY.data.shape_keys.key_blocks if "eyeBlink" in k.name]
for f0 in (45, 200, 350, 500, 650, 800):
    for k in blink_keys:
        for df, v in ((0, 0.0), (3, 1.0), (4, 1.0), (8, 0.0)):
            k.value = v; k.keyframe_insert("value", frame=f0 + df)
print("WINCE + BLINKS keyed")

# ---------------------------------------------------------------- 6. camera bindings 0-899 (13 slices x 69 frames) + push-ins
SLICES = [0, 69, 138, 207, 276, 345, 414, 483, 552, 621, 690, 759, 828]
SHOT_NAMES = ["Shot01_hook", "Shot02_fingertip", "Shot03_split", "Shot04_edge", "Shot05_saw",
              "Shot06_tear", "Shot07_nerves", "Shot08_density", "Shot09_depth", "Shot10_firing",
              "Shot11_noscab", "Shot12_payoff", "Shot13_loop"]
for i, (f0, nm) in enumerate(zip(SLICES, SHOT_NAMES)):
    cam = bpy.data.objects[nm]
    mk = scene.timeline_markers.new(nm, frame=f0)   # marker camera binding = the shot switch
    mk.camera = cam
    if i == 12:
        # v02: NO push-in on Shot13 — it must sit EXACTLY at Shot01's f0
        # position so the loop seam matches (v01 pushed 10% and f923 came out
        # tighter than f0: non-waivable loop-seam FAIL).
        continue
    if i > 0:  # 10% push-in over the slice (shot 1 has its own f0->f30 dolly-out + rack focus, set in build_set.py — v03r3)
        tgt = next(c for c in cam.constraints if c.type == "TRACK_TO").target
        p0 = Vector(cam.location)
        p1 = p0 + (Vector(tgt.location) - p0) * 0.10
        f1 = min(f0 + 68, 899)
        cam.location = p0; cam.keyframe_insert(data_path="location", frame=f0)
        cam.location = p1; cam.keyframe_insert(data_path="location", frame=f1)
scene.frame_start = 0
scene.frame_end = 899
scene.camera = bpy.data.objects["Shot01_hook"]
bpy.ops.wm.save_as_mainfile(filepath=BLEND)
print("SAVED", BLEND, "| objects:", len(bpy.data.objects), "| frame_end:", scene.frame_end)
