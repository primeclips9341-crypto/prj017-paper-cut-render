# Fix: rest Kai's left hand on the desk (was peeking between the thighs).
# Run: blender -b --factory-startup -P fix_kai_left_arm.py -- <blend>
import bpy, sys, os, math, addon_utils
from mathutils import Vector

FOLDER = os.path.expanduser("~/workspace/goals/zack-d-films-study-and-new-video-rebuild/files/prj-017-paper-cut-blender")
BLEND = os.path.join(FOLDER, "prj017_blender_test.blend")
SKILL = os.path.expanduser("~/workspace/custom-skills/zack-3d-short/scripts")
sys.path.insert(0, SKILL)
import doc_pose as D

bpy.ops.wm.open_mainfile(filepath=BLEND)
ARM = bpy.data.objects["Kai_rig"]
P = ARM.pose.bones
bpy.context.view_layer.update()

def ik_reach(side, target, pole):
    sh = ARM.matrix_world @ P["upperarm01." + side].head
    up_len = P["upperarm01." + side].length + P["upperarm02." + side].length
    fo_len = P["lowerarm01." + side].length + P["lowerarm02." + side].length
    T = Vector(target)
    dvec = T - sh
    d = min(dvec.length, (up_len + fo_len) * 0.995)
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
    print(f"IK {side}: wrist->target {(wrist - T).length:.3f} m")

# v04: UNCHANGED from v03 (-0.32,-0.58,0.76). The attempt to move the wrist
# further left (-0.55,-0.55) FAILED — the arm's max reach is 0.519m and
# that target is 0.697m from the shoulder (OUT OF REACH; the wrist floated
# 0.181m short, 6cm above the desk). See build_kai.py for the full note.
ik_reach("L", (-0.32, -0.58, 0.76), (-0.4, 0.0, -1.0))
D.key_bones(ARM, [f"{b}.L" for b in
                  ("shoulder01", "upperarm01", "upperarm02", "lowerarm01", "lowerarm02", "wrist")], 0)
bpy.ops.wm.save_as_mainfile(filepath=BLEND)
print("LEFT ARM FIXED + SAVED")
