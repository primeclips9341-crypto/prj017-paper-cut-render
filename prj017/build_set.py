# PRJ-017 Paper Cut — Blender test, STAGE 1: desk set + proxy Kai + shot blocking
# Built procedurally with Blender primitives ONLY (no MPFB2, no downloads — see BUILD_NOTES.md).
# Run: blender -b --factory-startup -P build_set.py -- <out.blend>
# Kai here is a BLOCKING PROXY (labelled Kai_proxy), NOT the MPFB2 character.
import bpy, sys, os, math
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
OUT = os.path.abspath(argv[0] if argv else "prj017_blender_test.blend")

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.render.engine = 'BLENDER_EEVEE_NEXT'
scene.render.resolution_x = 540
scene.render.resolution_y = 960
scene.render.resolution_percentage = 100
scene.render.fps = 30
scene.frame_start = 0
scene.frame_end = 149
scene.eevee.taa_render_samples = 16
# NOTE (Blender 4.5): in-render bloom/soft-shadow toggles are gone; bloom is a compositor Glare node now.
scene.view_settings.view_transform = 'AgX'
scene.view_settings.look = 'AgX - Medium High Contrast'

# ---------------------------------------------------------------- helpers
def mat(name, color, rough=0.7, metallic=0.0, emission=None, estr=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True
    bs = m.node_tree.nodes['Principled BSDF']
    bs.inputs['Base Color'].default_value = (*color, 1)
    bs.inputs['Roughness'].default_value = rough
    bs.inputs['Metallic'].default_value = metallic
    if emission is not None:
        bs.inputs['Emission Color'].default_value = (*emission, 1)
        bs.inputs['Emission Strength'].default_value = estr
    return m

def mat_wood(name, base=(0.45, 0.28, 0.15)):
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; bs = nt.nodes['Principled BSDF']
    tex = nt.nodes.new('ShaderNodeTexNoise')
    tex.inputs['Scale'].default_value = 3.0
    tex.inputs['Detail'].default_value = 3.0
    ramp = nt.nodes.new('ShaderNodeValToRGB')
    ramp.color_ramp.elements[0].color = (base[0]*0.65, base[1]*0.65, base[2]*0.65, 1)
    ramp.color_ramp.elements[1].color = (min(1, base[0]*1.2), min(1, base[1]*1.2), min(1, base[2]*1.2), 1)
    nt.links.new(tex.outputs['Fac'], ramp.inputs['Fac'])
    nt.links.new(ramp.outputs['Color'], bs.inputs['Base Color'])
    bs.inputs['Roughness'].default_value = 0.6
    return m

def box(name, loc, scale, material=None, rot=(0, 0, 0), parent=None):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc, rotation=rot)
    o = bpy.context.active_object; o.name = name; o.scale = scale
    if material: o.data.materials.append(material)
    if parent: o.parent = parent
    return o

def cyl(name, loc, radius, depth, material=None, rot=(0, 0, 0), parent=None):
    bpy.ops.mesh.primitive_cylinder_add(radius=radius, depth=depth, location=loc, rotation=rot)
    o = bpy.context.active_object; o.name = name
    if material: o.data.materials.append(material)
    if parent: o.parent = parent
    return o

def sph(name, loc, radius, material=None, scale=(1, 1, 1), parent=None):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=radius, location=loc, segments=24, ring_count=16)
    o = bpy.context.active_object; o.name = name; o.scale = scale
    if material: o.data.materials.append(material)
    if parent: o.parent = parent
    return o

def cone(name, loc, r1, depth, material=None, rot=(0, 0, 0), parent=None):
    bpy.ops.mesh.primitive_cone_add(radius1=r1, radius2=0.0, depth=depth, location=loc, rotation=rot)
    o = bpy.context.active_object; o.name = name
    if material: o.data.materials.append(material)
    if parent: o.parent = parent
    return o

def torus(name, loc, major, minor, material=None, rot=(0, 0, 0), parent=None):
    bpy.ops.mesh.primitive_torus_add(major_radius=major, minor_radius=minor, location=loc, rotation=rot)
    o = bpy.context.active_object; o.name = name
    if material: o.data.materials.append(material)
    if parent: o.parent = parent
    return o

def empty(name, loc, parent=None, size=0.05):
    e = bpy.data.objects.new(name, None)
    scene.collection.objects.link(e)
    e.empty_display_size = size; e.location = loc
    if parent: e.parent = parent
    return e

def key(obj, frame, path='location'):
    obj.keyframe_insert(data_path=path, frame=frame)

# ---------------------------------------------------------------- materials
M_WALL   = mat('Wall', (0.82, 0.78, 0.70), 0.95)
M_FLOOR  = mat_wood('Floor', (0.38, 0.24, 0.13))
M_DESK   = mat_wood('Desk', (0.48, 0.30, 0.16))
M_PAPER  = mat('Paper', (0.96, 0.96, 0.93), 0.9)
M_STEEL  = mat('Steel', (0.75, 0.77, 0.80), 0.25, 0.9)
M_DARK   = mat('Dark', (0.12, 0.12, 0.14), 0.5)
M_TEAL   = mat('TeeTeal', (0.05, 0.55, 0.55), 0.85)
M_SKIN   = mat('Skin', (0.85, 0.62, 0.47), 0.55)
M_HAIR   = mat('HairDarkBrown', (0.16, 0.10, 0.06), 0.7)
M_WHITE  = mat('White', (0.95, 0.95, 0.95), 0.6)
M_RED    = mat('Red', (0.75, 0.12, 0.10), 0.6)
M_BLUE   = mat('Blue', (0.10, 0.25, 0.55), 0.6)
M_GREEN  = mat('Green', (0.15, 0.45, 0.20), 0.7)
M_YELLOW = mat('Yellow', (0.85, 0.65, 0.15), 0.7)
M_TERRAC = mat('Terracotta', (0.65, 0.30, 0.18), 0.8)
M_COFFEE = mat('Coffee', (0.15, 0.08, 0.04), 0.4)
M_SCREEN = mat('Screen', (0.15, 0.30, 0.45), 0.3, emission=(0.35, 0.65, 0.95), estr=1.2)
M_BULB   = mat('Bulb', (1, 0.9, 0.7), 0.3, emission=(1.0, 0.85, 0.55), estr=3.0)
M_SKY    = mat('Sky', (0.75, 0.85, 1.0), 0.9, emission=(0.75, 0.85, 1.0), estr=1.5)
M_NERVE  = mat('Nerve', (1.0, 0.08, 0.05), 0.3, emission=(1.0, 0.12, 0.05), estr=6.0)
M_DERMIS = mat('Dermis', (0.85, 0.45, 0.40), 0.6)
M_FAT    = mat('Fat', (0.85, 0.60, 0.22), 0.7)
M_RUG    = mat('Rug', (0.45, 0.15, 0.15), 0.95)
M_CORK   = mat('Cork', (0.70, 0.55, 0.35), 0.9)
M_MUSTARD= mat('Mustard', (0.80, 0.62, 0.20), 0.8)

# ---------------------------------------------------------------- room
box('Floor', (0, 0, -0.01), (4.0, 4.0, 0.01), M_FLOOR)
box('BackWall', (0, -1.42, 1.5), (3.0, 0.02, 1.5), M_WALL)
box('LeftWall', (-2.2, 0, 1.5), (0.02, 3.0, 1.5), M_WALL)
box('Rug', (0, -0.35, 0.003), (0.75, 0.55, 0.003), M_RUG)
# window on left wall: frame + bright sky + a house + tree outside for depth
box('WinFrame', (-2.19, 0.0, 1.5), (0.03, 0.65, 0.75), M_DARK)
box('WinSky', (-2.21, 0.0, 1.5), (0.01, 0.58, 0.68), M_SKY)
box('WinHouse', (-2.45, -0.5, 1.25), (0.15, 0.35, 0.3), M_BLUE)
cone('WinTree', (-2.45, 0.55, 1.35), 0.18, 0.5, M_GREEN)
# wall clock + poster (props 15, 16)
cyl('WallClock', (0.95, -1.40, 1.75), 0.12, 0.02, M_WHITE, rot=(math.pi/2, 0, 0))
box('ClockHand1', (0.95, -1.385, 1.77), (0.008, 0.005, 0.07), M_DARK)
box('ClockHand2', (0.95, -1.385, 1.77), (0.05, 0.005, 0.008), M_DARK)
box('PosterFrame', (-0.95, -1.40, 1.75), (0.17, 0.015, 0.22), M_DARK)
box('PosterArt', (-0.95, -1.385, 1.75), (0.15, 0.005, 0.20), M_TEAL)

# ---------------------------------------------------------------- desk + chair
box('DeskTop', (0, -0.75, 0.74), (0.85, 0.425, 0.02), M_DESK)
for lx, ly in ((-0.78, -0.40), (0.78, -0.40), (-0.78, -1.10), (0.78, -1.10)):
    box('DeskLeg', (lx, ly, 0.36), (0.025, 0.025, 0.36), M_DARK)
# v03: desk FRONT panel (modesty panel) — blocks the sightline to Kai's legs
# from the S1/S2/S3 cameras (v02: legs dominated the lower third of S3).
# Top at z 0.72 (just below the desk top 0.72-0.76) so it never blocks a desk shot.
box('DeskFront', (0, -0.335, 0.55), (0.85, 0.015, 0.42), M_DESK)  # v03r3: 0.42 m tall (was 0.21) — box() scale IS the full size (cube size=1), so the old panel only spanned z 0.425..0.635 and the knees showed OVER it in S1/S3 (sightline z 0.737-0.749). Now spans z 0.34..0.76, top flush with the desk top (0.75), blocks the knees from S1/S3
box('ChairSeat', (0.15, -1.12, 0.46), (0.22, 0.20, 0.03), M_DARK)
box('ChairBack', (0.15, -1.30, 0.75), (0.22, 0.03, 0.30), M_DARK)
for lx, ly in ((-0.03, -1.27), (0.33, -1.27), (-0.03, -0.97), (0.33, -0.97)):
    box('ChairLeg', (lx, ly, 0.22), (0.02, 0.02, 0.22), M_DARK)

# ---------------------------------------------------------------- desk props (18 readable story props)
# 1 paper stack
box('PaperStack', (-0.45, -0.72, 0.758), (0.11, 0.15, 0.008), M_PAPER, rot=(0, 0, 0.15))
# 2 loose sheet — THE cut paper (placed within the right arm's reach)
box('LooseSheet', (0.16, -0.56, 0.7515), (0.105, 0.148, 0.0008), M_PAPER, rot=(0, 0, -0.2))
# red cut line on the sheet edge (the paper cut, macro-readable)
box('CutLine', (0.21, -0.50, 0.7535), (0.025, 0.002, 0.0008), M_RED, rot=(0, 0, -0.2))
# 3 knife — v02 round 2: the knife lies ACROSS the LooseSheet (steel on white
# = high contrast). v02r1 had it flat on the tan desk, where it read as a thin
# grey line and was invisible in S1/S3/S12. Blade diagonal, handle clear of
# the CutLine (0.21, -0.50) and of the S2 fingertip.
box('KnifeBlade', (0.09, -0.61, 0.754), (0.09, 0.016, 0.0018), M_STEEL, rot=(0, 0, 0.5))  # v03: moved LEFT (0.13->0.09) — the blade lay under Kai's hand in the S1 macro (Gate 0 A1, 3/5 occluded by Kai_body); now beside the paper, clear of the hand, still in the macro frame
box('KnifeHandle', (0.16, -0.57, 0.757), (0.045, 0.016, 0.010), M_DARK, rot=(0, 0, 0.5))  # v03: moved with the blade (0.20->0.16)
# v03: PAIN METER (S3 split composition — paper left, knife right, meter between
# them: the question "why does the smallest cut hurt the most?" made visible).
# Vertical gauge, white face, red zone at the top, needle pointing UP into it.
# v03r2: moved to world x=0.0 (was 0.38) — image right = world -X, so the
# meter at x=0.38 fell OFF the left edge of S3 (x -4..0.8%); at x=0.0 it
# lands on the frame's right side (x~73%), between the knife and the edge.
box('PainMeter', (0.0, -0.62, 0.815), (0.026, 0.016, 0.13), M_WHITE)  # v03r4: 2x BIGGER (was 0.013x0.008x0.065) — at 1x it was ~5% wide in the S3 frame, unreadably small as a "pain meter". 2x = ~10% wide, 28% tall in S3 (S3B: 5.1% wide, 14.1% high at 1x — the 2x meter reads as a gauge, not a speck)
box('PainMeterRed', (0.0, -0.62, 0.88), (0.028, 0.018, 0.036), M_RED)
box('PainMeterNeedle', (0.0, -0.615, 0.845), (0.004, 0.004, 0.09), M_DARK, rot=(0.5, 0, 0))
sph('PainMeterDot', (0.0, -0.62, 0.79), 0.012, M_RED)
# 4 mug + coaster
cyl('Coaster', (-0.70, -0.95, 0.7515), 0.05, 0.003, M_CORK)
cyl('Mug', (-0.70, -0.95, 0.795), 0.04, 0.09, M_TERRAC)
torus('MugHandle', (-0.655, -0.95, 0.795), 0.022, 0.006, M_TERRAC, rot=(0, math.pi/2, 0))
cyl('Coffee', (-0.70, -0.95, 0.838), 0.036, 0.002, M_COFFEE)
# 5 laptop (open, glowing screen)
box('LaptopBase', (0.55, -1.02, 0.754), (0.17, 0.115, 0.005), M_DARK)
box('LaptopScreen', (0.55, -1.075, 0.815), (0.17, 0.005, 0.115), M_DARK, rot=(math.radians(-105), 0, 0))
box('LaptopGlow', (0.55, -1.062, 0.815), (0.15, 0.003, 0.10), M_SCREEN, rot=(math.radians(-105), 0, 0))
# 6 book stack (3)
box('Book1', (0.75, -0.58, 0.762), (0.09, 0.065, 0.012), M_RED, rot=(0, 0, 0.1))
box('Book2', (0.75, -0.58, 0.775), (0.085, 0.06, 0.011), M_BLUE, rot=(0, 0, -0.08))
box('Book3', (0.75, -0.58, 0.787), (0.08, 0.055, 0.010), M_GREEN, rot=(0, 0, 0.2))
# 7 desk lamp
cyl('LampBase', (-0.78, -0.55, 0.758), 0.05, 0.012, M_DARK)
cyl('LampArm', (-0.76, -0.57, 0.86), 0.008, 0.22, M_DARK, rot=(math.radians(25), 0, math.radians(-15)))
cone('LampHead', (-0.70, -0.60, 0.96), 0.045, 0.09, M_GREEN, rot=(math.radians(140), 0, 0))
sph('LampBulb', (-0.70, -0.60, 0.93), 0.018, M_BULB)
# 8 pen cup + pens
cyl('PenCup', (0.72, -1.0, 0.795), 0.035, 0.09, M_BLUE)
for i, (px, py, pc) in enumerate(((0.71, -0.99, M_RED), (0.73, -1.01, M_YELLOW), (0.72, -0.98, M_GREEN))):
    cyl(f'Pen{i}', (px, py, 0.86), 0.004, 0.12, pc, rot=(math.radians(12 + i*4), math.radians(-8 + i*6), 0))
# 9 phone
box('Phone', (-0.18, -0.48, 0.752), (0.036, 0.072, 0.003), M_DARK, rot=(0, 0, 0.4))
box('PhoneScreen', (-0.18, -0.48, 0.754), (0.032, 0.068, 0.001), M_SCREEN, rot=(0, 0, 0.4))
# 10 reading glasses
torus('GlassL', (0.28, -0.85, 0.754), 0.02, 0.0022, M_DARK, rot=(math.pi/2, 0, 0))
torus('GlassR', (0.335, -0.85, 0.754), 0.02, 0.0022, M_DARK, rot=(math.pi/2, 0, 0))
box('GlassBridge', (0.307, -0.85, 0.754), (0.016, 0.003, 0.003), M_DARK)
# 11 plant
cyl('PlantPot', (0.80, -1.05, 0.79), 0.045, 0.08, M_TERRAC)
sph('Leaf1', (0.80, -1.05, 0.88), 0.05, M_GREEN, scale=(0.7, 0.7, 1.4))
sph('Leaf2', (0.77, -1.03, 0.86), 0.04, M_GREEN, scale=(0.7, 0.7, 1.3))
sph('Leaf3', (0.83, -1.07, 0.86), 0.04, M_GREEN, scale=(0.7, 0.7, 1.3))
# 12 notebook
box('Notebook', (-0.55, -0.88, 0.755), (0.09, 0.12, 0.006), M_MUSTARD, rot=(0, 0, 0.1))
# 13 tape dispenser — v02: moved clear of the relocated knife (was (0.45, -0.55))
box('TapeBase', (0.58, -0.50, 0.761), (0.03, 0.018, 0.012), M_BLUE)
cyl('TapeRoll', (0.58, -0.50, 0.772), 0.014, 0.012, M_WHITE, rot=(math.pi/2, 0, 0))
# 14 scissors
# v03: scissors moved OFF the SawPaper to the desk's back-right (0.08,-0.92)
# — they were lying ON SawPaperR (-0.10,-0.95) and Gate 0 A1 showed them
# occluding 3/5 of the paper's sample points, and scissors on the paper imply
# "slicing", which cl.6 ("It tears, it doesn't slice") contradicts.
box('ScissorA', (0.08, -0.92, 0.753), (0.05, 0.008, 0.0015), M_STEEL, rot=(0, 0, 0.5))
box('ScissorB', (0.08, -0.92, 0.754), (0.05, 0.008, 0.0015), M_STEEL, rot=(0, 0, -0.5))
torus('ScissorH1', (0.05, -0.94, 0.754), 0.008, 0.002, M_RED, rot=(math.pi/2, 0, 0))
torus('ScissorH2', (0.11, -0.90, 0.754), 0.008, 0.002, M_RED, rot=(math.pi/2, 0, 0))
# 17 pencil
cyl('Pencil', (-0.35, -0.60, 0.752), 0.0035, 0.09, M_YELLOW, rot=(math.pi/2, 0, 1.2))
# 19 sticky-note pad + 20 eraser (v02: foreground props for the wide shots — world density)
box('StickyNotes', (-0.05, -0.45, 0.754), (0.038, 0.038, 0.004), M_YELLOW, rot=(0, 0, 0.2))
box('Eraser', (0.30, -0.48, 0.754), (0.02, 0.01, 0.006), M_WHITE, rot=(0, 0, -0.3))
# v03: paperclip — S2's A3 prop count was 2 < 3 (only CutLine + Eraser visible;
# the LooseSheet is under the hand and the knife sits half behind it). A small
# clip on the desk beside the paper gives S2 its third visible prop group.
torus('PaperClip', (0.25, -0.55, 0.753), 0.012, 0.0025, M_STEEL, rot=(math.pi/2, 0, 0.4))  # v03: moved (0.32,-0.62)->(0.28,-0.60)->(0.25,-0.55) — the S2 frame's left edge at that depth is ~world x 0.305; at (0.28,-0.60) it still sat at x -10.7..2.1% (mostly off-frame). (0.25,-0.55) puts it near the Eraser (0.30,-0.48, x 4.7-16.2%) but 0.086m away (a separate A3 group, >0.05m) and clear of the hand (the centre-ray passes 0.06m right of the fingers, unlike the KnifeBlade whose centre is occluded by the hand)
# 21 payoff paper (v02): A4 sheet held up by Kai's LEFT hand in S12 only —
# hidden on all other frames via hide_render keys in build_kai.py.
box('PayoffPaper', (0.05, -0.70, 1.02), (0.105, 0.0005, 0.1485), M_PAPER, rot=(0.08, 0, 0.06))
# 18 saw-edge paper (macro subject for shots 5-6): jagged fibre edge
# v03: SPLIT into two halves for the S6 tear animation (v02: one static paper,
# S6 was a near-duplicate of S5 — the tear was never animated). Halves keyed
# closed f345 -> separated ~4 cm along the paper's long axis by f413; 5 fibre
# strands stretch across the gap. Teeth 0-3 move with the left half, 4-6 with
# the right. In S5 (f276-344) the halves sit closed = one paper (hairline seam).
box('SawPaperL', (-0.2016, -0.9989, 0.752), (0.055, 0.06, 0.0008), M_PAPER, rot=(0, 0, 0.35))
box('SawPaperR', (-0.0984, -0.9611, 0.752), (0.055, 0.06, 0.0008), M_PAPER, rot=(0, 0, 0.35))
for i in range(7):
    cone(f'SawTooth{i}', (-0.19 + i*0.013, -0.945, 0.753), 0.004, 0.012, M_PAPER, rot=(math.pi/2, 0, 0.35))
# tear fibres: thin strands along the split line (paper long axis, 0.35 rad);
# cylinder axis -> (0.939, 0.343, 0) needs rot (90deg X, 0, 0.35+90deg).
for i in range(5):
    cyl(f'TearFibre{i}', (-0.15 + (i - 2) * 0.00343, -0.98 - (i - 2) * 0.00939, 0.753),
        0.0012, 0.02, M_PAPER, rot=(math.pi/2, 0, 0.35 + math.pi/2))
# v03: MICROSCOPE (S5 — "Under a microscope, it's a saw" must SHOW one).
# Base + pillar + angled tube + eyepiece + objective, standing beside the
# SawPaper at (-0.26, -1.00), tube reaching over the paper.
# v03r2: shrunk ~30% and lowered (was 0.16 m tall, 52% of the S5 frame and
# clipped at the top/right). Pillar 0.15->0.09, tube 0.10->0.07, tube steeper
# (0.6->0.9 rad from vertical) so the eyepiece sits lower.
# v03: microscope REVERTED to the far-left position (base (-0.28,-1.02)).
# The right-side move (0.02,-0.95) put it in Kai's RIGHT arm's line of sight
# (Gate 0 A1, 5/5 occluded by the suit) AND off the left edge of the S5
# frame (image right = world -X, so a larger world x falls further left).
# The far-left spot is correct for framing (Microscope 66-96% on the frame's
# right); the occlusion is fixed by the S5 camera going STEEP TOP-DOWN
# (below), whose ray drops straight onto the desk and misses both arms.
box('MicroscopeBase', (-0.25, -0.98, 0.756), (0.014, 0.012, 0.003), M_DARK)  # v03r5: MOVED to the paper's LEFT (-0.25,-0.98) at the paper's DEPTH + shrunk to 0.5x. The v03r4 foreground microscope (base (-0.05,-0.75), 0.55m from the S5 camera vs the paper at 0.85m) was a big BLURRED blob dominating the frame (f/8 DOF +-0.08m cannot cover a 0.30m depth gap). At the paper's depth the microscope is IN FOCUS (same DOF as the paper) and small (0.5x) so it reads as a supporting prop, not the hero. The ray from the S5 camera (0.30,-0.30,1.00) to (-0.25,-0.98,0.80) clears the L elbow by 0.058m (computed) — Gate 0 A1 verifies. (The front-strip position was the only one that satisfied occlusion+framing, but it put the prop in the foreground where no f-stop keeps it sharp — a geometry lesson: a prop must sit at the hero's depth to be sharp.)
cyl('MicroscopePillar', (-0.26, -0.985, 0.772), 0.003, 0.045, M_DARK)
cyl('MicroscopeTube', (-0.22, -0.965, 0.795), 0.0045, 0.035, M_STEEL, rot=(0.9, 0.2, 0))
cyl('MicroscopeEyepiece', (-0.235, -0.97, 0.81), 0.0025, 0.009, M_SCREEN, rot=(0.9, 0.2, 0))
cyl('MicroscopeObjective', (-0.205, -0.96, 0.785), 0.0025, 0.008, M_DARK, rot=(0.9, 0.2, 0))
# v03: S6 TEAR keyframes — halves + teeth closed f345, separated f413
# (separation 0.04 m along the paper long axis (0.939, 0.343)); fibres stretch
# 3x and thin to half. S5 (f276-344) shows the closed paper.
def _tear_key(name, frame, loc=None, scale=None):
    o = bpy.data.objects[name]
    if loc is not None:
        o.location = loc
    if scale is not None:
        o.scale = scale
    if loc is not None:
        o.keyframe_insert(data_path='location', frame=frame)
    if scale is not None:
        o.keyframe_insert(data_path='scale', frame=frame)
_tear_key('SawPaperL', 345, loc=(-0.2016, -0.9989, 0.752))
_tear_key('SawPaperL', 413, loc=(-0.2204, -1.0058, 0.752))
_tear_key('SawPaperR', 345, loc=(-0.0984, -0.9611, 0.752))
_tear_key('SawPaperR', 413, loc=(-0.0796, -0.9542, 0.752))
for i in range(7):
    _sx = -0.0188 if i < 4 else 0.0188
    _sy = -0.0069 if i < 4 else 0.0069
    _tear_key(f'SawTooth{i}', 345, loc=(-0.19 + i * 0.013, -0.945, 0.753))
    _tear_key(f'SawTooth{i}', 413, loc=(-0.19 + i * 0.013 + _sx, -0.945 + _sy, 0.753))
for i in range(5):
    _tear_key(f'TearFibre{i}', 345, scale=(1, 1, 1))
    _tear_key(f'TearFibre{i}', 413, scale=(0.5, 0.5, 3.0))

# ---------------------------------------------------------------- side stool + fingertip cross-section (shots 7-11 subjects)
# v02: stool ENLARGED (0.34 x 0.26) so the XS disc + palm comparison disc + gauge
# + magnifier all sit ON it (v01: palm slab floated 0.20 m behind the stool, gauge floated).
box('StoolTop', (1.28, -0.86, 0.74), (0.34, 0.26, 0.02), M_DESK)
for lx, ly in ((1.13, -0.75), (1.43, -0.75), (1.13, -0.97), (1.43, -0.97)):
    box('StoolLeg', (lx, ly, 0.36), (0.02, 0.02, 0.36), M_DARK)
# cross-section: skin / dermis / fat layers + glowing nerve dots + a cut slot
# v02: disc moved to (1.22, -0.86) to make room for the palm disc beside it.
cyl('XS_Skin', (1.22, -0.86, 0.755), 0.09, 0.012, M_SKIN)
cyl('XS_Dermis', (1.22, -0.86, 0.767), 0.09, 0.012, M_DERMIS)
cyl('XS_Fat', (1.22, -0.86, 0.779), 0.09, 0.012, M_FAT)
box('XS_Cut', (1.22, -0.86, 0.783), (0.03, 0.004, 0.008), M_RED)
# v02: nerve dots RAISED to z=0.792 (v01: z=0.775, buried inside the fat layer
# 0.773-0.785, invisible) + BIGGER (r=0.009) so they read at phone size.
# v03: BIGGER again (r=0.012) + brighter (M_NERVE estr 6.0) — S10 legibility.
for i, (nx, ny) in enumerate(((-0.04, -0.03), (0.0, -0.04), (0.04, -0.02), (-0.02, 0.02), (0.03, 0.03), (0.0, 0.0), (-0.05, 0.01), (0.05, -0.05))):
    sph(f'Nerve{i}', (1.22 + nx, -0.86 + ny, 0.792), 0.012, M_NERVE)
# v02: glowing nerve FIBRES across the disc top (S7/S10 "nerves" legibility)
for i, ang in enumerate((0.3, 1.2, 2.1)):
    cyl(f'NerveFibre{i}', (1.22, -0.86, 0.79), 0.002, 0.11, M_NERVE, rot=(math.pi/2, 0, ang))
# depth gauge beside it: ruler + green "perfect depth" marker
# v02: WIDER (0.015) + taller (0.12) + tick marks + mark moved to the dermis
# level (z=0.767, was 0.815) + repositioned ON the stool at (1.44, -0.78).
# v03: BIGGER again (0.04 wide x 0.30 tall, 6 ticks) — S9 legibility; the mark
# stays at the dermis level (z=0.767) because it marks the cut depth.
box('Gauge', (1.44, -0.78, 0.85), (0.02, 0.025, 0.15), M_WHITE)
for i, gz in enumerate((0.76, 0.79, 0.82, 0.85, 0.88, 0.91)):
    box(f'GaugeTick{i}', (1.44, -0.78, gz), (0.024, 0.004, 0.002), M_DARK)
box('GaugeMark', (1.44, -0.78, 0.767), (0.026, 0.03, 0.01), M_GREEN)
# palm comparison disc (v02): SMALL disc beside the XS disc — 2 DIM dots vs the
# fingertip disc's 8 BRIGHT dots = the density comparison S8 promises.
# (v01 PalmSlab floated off the stool at (1.25, -1.15); replaced by this disc.)
cyl('PalmDisc', (1.39, -0.86, 0.755), 0.055, 0.012, M_SKIN)
for i, (nx, ny) in enumerate(((-0.02, 0.0), (0.02, 0.0))):
    sph(f'PalmNerve{i}', (1.39 + nx, -0.86 + ny, 0.763), 0.005, mat('PalmNerveMat', (0.5, 0.1, 0.08), 0.4, emission=(0.4, 0.08, 0.05), estr=0.4))
# v02: magnifier lying flat on the stool (inspection prop — world density)
torus('Magnifier', (1.38, -0.75, 0.755), 0.035, 0.004, M_DARK, rot=(0, 0, 0))
cyl('MagnifierGlass', (1.38, -0.75, 0.756), 0.032, 0.002, M_SCREEN)
cyl('MagnifierHandle', (1.33, -0.72, 0.755), 0.005, 0.08, M_DARK, rot=(math.pi/2, 0, 0.6))
# v03: stool props — mechanism shots need >=3 prop groups each (v02: 1 prop).
# Ruler + pencil + vial sit ON the stool near the XS disc, inside the S7/S10/S11 framings.
# v03r2: moved to the stool's RIGHT side (world x 1.35-1.42, was 1.05-1.40
# left/back) — image right = world -X, so left-side props fall off the
# RIGHT edge of the S8/S9 wide shots; right-side props land on the image
# LEFT (x~10-30%), filling the empty half. All clear of the disc (x<=1.31).
box('StoolRuler', (1.28, -0.75, 0.752), (0.075, 0.012, 0.0015), M_YELLOW, rot=(0, 0, 0))  # v03: moved to the stool's FRONT strip (1.28,-0.75) — the back strip (1.28,-0.97) sat BEHIND the XS disc, and the front-above S8 camera's ray to it crossed the disc's top (Gate 0 A1, 5/5 by XS_Fat). The front strip (y -0.73..-0.77) is IN FRONT of the disc (which ends at y -0.77), so the ray reaches it without crossing the disc; clear of the Magnifier (1.38,-0.75) by 0.10m and the PalmDisc (1.39,-0.86) by 0.11m in y
cyl('StoolPencil', (1.36, -0.70, 0.752), 0.0035, 0.12, M_TERRAC, rot=(math.pi/2, 0, 1.0))
cyl('StoolVial', (1.40, -0.95, 0.775), 0.014, 0.05, M_SCREEN)
cyl('StoolVialCap', (1.40, -0.95, 0.803), 0.015, 0.008, M_DARK)

# ---------------------------------------------------------------- lighting
w = bpy.data.worlds.new('World'); scene.world = w; w.use_nodes = True
# v03: world background = the permitted BLUE void (0.32,0.64,0.87), not black.
# Gate 0 A4 failed on the old near-black (0.05,0.045,0.04, lum 0.046) — any
# uncovered frame area read as black void. The blue backdrops are geometry;
# the world itself must also be blue so the void is blue everywhere.
w.node_tree.nodes['Background'].inputs[0].default_value = (0.32, 0.64, 0.87, 1)
w.node_tree.nodes['Background'].inputs[1].default_value = 0.35
sun = bpy.data.lights.new('Sun', 'SUN'); sun.energy = 3.0; sun.angle = 5.0
sun.color = (1.0, 0.85, 0.65)
so = bpy.data.objects.new('Sun', sun); scene.collection.objects.link(so)
so.rotation_euler = (math.radians(55), 0, math.radians(-115))
key_l = bpy.data.lights.new('Key', 'AREA'); key_l.shape = 'DISK'; key_l.size = 1.2; key_l.energy = 350
key_l.color = (1.0, 0.95, 0.85)
ko = bpy.data.objects.new('Key', key_l); scene.collection.objects.link(ko)
ko.location = (1.4, 1.6, 2.2); ko.rotation_euler = (math.radians(50), 0, math.radians(35))
fill_l = bpy.data.lights.new('Fill', 'AREA'); fill_l.shape = 'DISK'; fill_l.size = 1.5; fill_l.energy = 120
fill_l.color = (0.75, 0.85, 1.0)
fo = bpy.data.objects.new('Fill', fill_l); scene.collection.objects.link(fo)
fo.location = (-1.2, 1.8, 1.2); fo.rotation_euler = (math.radians(60), 0, math.radians(-30))
lamp_l = bpy.data.lights.new('LampLight', 'POINT'); lamp_l.energy = 12; lamp_l.color = (1.0, 0.8, 0.5)
lamp_l.shadow_soft_size = 0.05
lo = bpy.data.objects.new('LampLight', lamp_l); scene.collection.objects.link(lo)
lo.location = (-0.70, -0.60, 0.90)
# v02: blue backdrop behind the stool — mechanism shots read as the PERMITTED
# blue void (RGB 82,164,222), not black. Narrow so it stays out of the desk wides.
# v02 round 2: widened 0.20 -> 0.50 so it fills the S7-S11 backgrounds (r1 read
# as a narrow blue column with black void either side).
M_BACKDROP = mat('BackdropBlue', (0.32, 0.64, 0.87), 0.9)
# v03: widened 0.50 -> 0.80 (scale) + taller, to close the black void at S8-left
# and S9-top-right (v02: 0.50-wide backdrop left black gaps either side).
box('BackdropBlue', (1.25, -1.38, 0.90), (0.80, 0.01, 0.90), M_BACKDROP)
# v02 round 2: blue backdrop behind the DESK — covers the shadowed floor gap
# between the desk's far edge (y=-1.0) and the back wall (y=-1.42), which
# rendered as a black band across S1/S3/S5/S6. Low (z 0.4-1.3) so it reads as
# a backsplash, not a panel; the wall clock/poster above z 1.3 stay visible.
# v03: widened 1.4 -> 1.8 (scale) so the desk backsplash covers the full width
# behind the desk in the S1/S3 wides (v02: black bands at the frame edges).
box('BackdropDesk', (0.0, -1.35, 0.85), (1.8, 0.01, 0.9), M_BACKDROP)
# v02: stool fill (lifts the mechanism area) + desk front fill (lifts the black
# band behind the desk in the wide shots). Modest energies — look stays v01.
stool_fill = bpy.data.lights.new('StoolFill', 'AREA'); stool_fill.shape = 'DISK'
stool_fill.size = 1.0; stool_fill.energy = 100; stool_fill.color = (1.0, 0.95, 0.85)
sfo = bpy.data.objects.new('StoolFill', stool_fill); scene.collection.objects.link(sfo)
sfo.location = (1.25, -0.1, 1.7); sfo.rotation_euler = (math.radians(-40), 0, 0)
front_fill = bpy.data.lights.new('FrontFill', 'AREA'); front_fill.shape = 'DISK'
front_fill.size = 1.5; front_fill.energy = 120; front_fill.color = (0.9, 0.95, 1.0)
ffo = bpy.data.objects.new('FrontFill', front_fill); scene.collection.objects.link(ffo)
ffo.location = (0.3, 1.2, 2.2); ffo.rotation_euler = (math.radians(-54), 0, 0)
print("SET BUILT")

# ---------------------------------------------------------------- PROXY KAI (blocking mannequin — NOT the MPFB2 character)
# Root at (0.15, -1.02, 0); faces +Y (toward camera). Seated behind the desk.
kai = empty('Kai_proxy', (0.15, -0.98, 0), size=0.12)
# torso (tee): capsule-ish — cylinder + end spheres, scaled wider than deep
cyl('KaiTorso', (0, 0, 0.85), 0.16, 0.42, M_TEAL, parent=kai).scale = (1.15, 0.75, 1)
sph('KaiTorsoTop', (0, 0, 1.06), 0.16, M_TEAL, scale=(1.15, 0.75, 0.6), parent=kai)
sph('KaiHips', (0, 0, 0.62), 0.15, M_TEAL, scale=(1.15, 0.8, 0.7), parent=kai)
# "HowCome" on the teal tee — white 3D text on the chest, facing +Y.
# (created at world coords, then parented: location must be re-set as LOCAL coords)
bpy.ops.object.text_add(location=(0.15, -1.02 + 0.128, 0.92))
txt = bpy.context.active_object; txt.name = 'HowComeText'
txt.data.body = 'HowCome'; txt.data.size = 0.075; txt.data.extrude = 0.004
txt.data.align_x = 'CENTER'; txt.data.align_y = 'CENTER'
txt.rotation_euler = (-math.pi/2, 0, math.pi)   # faces +Y, reads left-to-right from the camera (verified: plain -90deg X mirrors it)
txt.data.materials.append(mat('TextWhite', (0.98, 0.98, 0.98), 0.5))
txt.parent = kai
txt.location = (0, 0.128, 0.92)
# head pivot (for the wince tilt)
head_p = empty('KaiHeadPivot', (0, 0, 1.13), parent=kai, size=0.08)
sph('KaiHead', (0, 0, 0.09), 0.11, M_SKIN, parent=head_p)
sph('KaiHair', (0, -0.015, 0.13), 0.112, M_HAIR, scale=(1.0, 1.0, 0.75), parent=head_p)
# face: eyes + pupils + brows + mouth (front = +Y)
eye_l = sph('KaiEyeL', (-0.038, 0.098, 0.115), 0.016, M_WHITE, parent=head_p)
eye_r = sph('KaiEyeR', (0.038, 0.098, 0.115), 0.016, M_WHITE, parent=head_p)
sph('KaiPupilL', (-0.038, 0.110, 0.115), 0.008, M_DARK, parent=head_p)
sph('KaiPupilR', (0.038, 0.110, 0.115), 0.008, M_DARK, parent=head_p)
brow_l = box('KaiBrowL', (-0.038, 0.10, 0.148), (0.022, 0.004, 0.006), M_HAIR, rot=(0, 0, 0.12), parent=head_p)
brow_r = box('KaiBrowR', (0.038, 0.10, 0.148), (0.022, 0.004, 0.006), M_HAIR, rot=(0, 0, -0.12), parent=head_p)
mouth = box('KaiMouth', (0, 0.102, 0.045), (0.026, 0.003, 0.007), mat('MouthDark', (0.25, 0.05, 0.05), 0.6), parent=head_p)
# arms: shoulder pivots -> upper arm -> elbow pivot -> forearm -> hand
def arm(side, sx):
    sh = empty(f'KaiShoulder{side}', (sx*0.19, 0, 1.0), parent=kai, size=0.06)
    cyl(f'KaiUpperArm{side}', (0, 0, -0.13), 0.045, 0.26, M_TEAL, parent=sh)
    sph(f'KaiShoulderBall{side}', (0, 0, 0), 0.05, M_TEAL, parent=sh)
    el = empty(f'KaiElbow{side}', (0, 0, -0.26), parent=sh, size=0.05)
    cyl(f'KaiForearm{side}', (0, 0, -0.12), 0.038, 0.24, M_SKIN, parent=el)
    sph(f'KaiHand{side}', (0, 0, -0.26), 0.045, M_SKIN, scale=(0.9, 1.1, 0.8), parent=el)
    return sh, el
sh_r, el_r = arm('R', 1)
sh_l, el_l = arm('L', -1)
# right index finger (points at the paper at frame 0)
cyl('KaiFingerR', (0, 0.01, -0.30), 0.011, 0.07, M_SKIN, rot=(math.pi/2, 0, 0), parent=el_r)
# legs: seated — thighs forward, shins down, shoes
for side, sx in (('R', 1), ('L', -1)):
    cyl(f'KaiThigh{side}', (sx*0.09, 0.19, 0.52), 0.07, 0.38, M_DARK, rot=(math.pi/2, 0, 0), parent=kai)
    cyl(f'KaiShin{side}', (sx*0.09, 0.38, 0.27), 0.055, 0.5, M_DARK, parent=kai)
    box(f'KaiShoe{side}', (sx*0.09, 0.40, 0.03), (0.05, 0.11, 0.03), M_DARK, parent=kai)

# --- hook animation (frames 0-149): finger on paper -> YANK back + wince ---
# right arm: f0 extended to the paper; f20 yanked back to the chest; hold
# NOTE: shoulder euler order is XYZ (R = Rx*Ry*Rz), so a Z rotation does NOT yaw
# the arm — yaw comes from the Y component. Verified by measuring KaiHandR.
sh_r.rotation_euler = (math.radians(74), math.radians(45), 0)
el_r.rotation_euler = (math.radians(-20), 0, 0)
key(sh_r, 0, 'rotation_euler'); key(el_r, 0, 'rotation_euler')
sh_r.rotation_euler = (math.radians(85), math.radians(30), 0)
el_r.rotation_euler = (math.radians(-140), 0, 0)
key(sh_r, 20, 'rotation_euler'); key(el_r, 20, 'rotation_euler')
# left arm: stays bent, hand near lap
sh_l.rotation_euler = (math.radians(28), 0, math.radians(10))
el_l.rotation_euler = (math.radians(-55), 0, 0)
key(sh_l, 0, 'rotation_euler'); key(el_l, 0, 'rotation_euler')
# wince: frame 1 = event ALREADY happening, so the wince is ON at f0 and deepens to f25
for f, bang, sq in ((0, 0.40, 0.65), (25, 0.5, 0.55)):
    brow_l.rotation_euler = (0, 0, bang); brow_r.rotation_euler = (0, 0, -bang)
    key(brow_l, f, 'rotation_euler'); key(brow_r, f, 'rotation_euler')
    eye_l.scale = (1, 1, sq); eye_r.scale = (1, 1, sq)
    key(eye_l, f, 'scale'); key(eye_r, f, 'scale')
head_p.rotation_euler = (math.radians(-6), 0, 0); key(head_p, 0, 'rotation_euler')
head_p.rotation_euler = (math.radians(-9), 0, 0); key(head_p, 25, 'rotation_euler')
# mouth opens into a wince (taller + wider) — keyframes store ABSOLUTE scale,
# so they must include the base scale (0.026, 0.003, 0.007), not (1,1,1)
mouth.scale = (0.026*1.15, 0.003, 0.007*1.4); key(mouth, 0, 'scale')
mouth.scale = (0.026*1.3, 0.003, 0.007*1.8); key(mouth, 25, 'scale')

# ---------------------------------------------------------------- 13 shot cameras (one per script clause)
def shot_cam(name, lens, pos, target_loc, fstop=None, focus_loc=None):
    tgt = empty(name + '_Target', target_loc, size=0.04)
    cam_data = bpy.data.cameras.new(name)
    cam_data.lens = lens
    if fstop:
        cam_data.dof.use_dof = True
        # v03: focus_loc overrides the framing target — the focus plane must sit
        # ON the subject (S2: fingertip, not the paper plane; v02 focused the
        # paper and the hand 5-8 cm nearer went soft).
        if focus_loc is not None:
            foc = empty(name + '_Focus', focus_loc, size=0.03)
            cam_data.dof.focus_object = foc
        else:
            cam_data.dof.focus_object = tgt
        cam_data.dof.aperture_fstop = fstop
    cam = bpy.data.objects.new(name, cam_data)
    scene.collection.objects.link(cam)
    cam.location = pos
    c = cam.constraints.new('TRACK_TO'); c.target = tgt
    c.track_axis = 'TRACK_NEGATIVE_Z'; c.up_axis = 'UP_Y'
    return cam, tgt

SHOTS = [
    # (name, lens, pos, target, fstop, focus_loc) — clause order from the
    # PRJ-017 draft script. focus_loc (v03) overrides the framing target for
    # the DOF focus plane: the focus must sit ON the subject, not the paper.
    # v03r3 (diag_v03.py rounds 6-9 + EEVEE f0): S1 re-boarded AGAIN to a 50mm
    # MACRO + DOLLY-OUT. The 28mm two-shot was still a MEDIUM TABLEAU (EEVEE
    # f0: hand 7% wide, legs fill the bottom quarter, face reads neutral not
    # pain) — it is NOT a fingertip macro and fails the A8 hook bar + the
    # flinch test. A 50mm close-up cannot hold the face too (hand/face are
    # 42 deg apart; a 50mm sees 27 deg), so S1 is a MOVE: f0 macro on the
    # fingertip, dolly-out + tilt-up + rack focus to the medium reaction
    # framing by f30 (face + yanked hand). S13 = S1's f0 macro exactly (loop).
    ('Shot01_hook',       50, (0.37, -0.22, 1.13), (0.15, -0.56, 0.78), 16.0, (0.15, -0.59, 0.76)),   # cl.1 yelp — fingertip MACRO + dolly-out to the reaction (v03r4: 3/4 TOP-DOWN macro — the v03r3 macro (0.20,-0.10,1.00) was DOMINATED by the tee (the torso sits directly behind the hand on that sightline and fills the top 60% of the frame). The top-down (camera front-right, looking down-left at 45deg) puts the DESK behind the hand, not the torso. Hand 24.9% wide, CutLine IN, KnifeBlade IN, LooseSheet 68% IN (S1M3 diagnostic). f/16: the CutLine sits 7 cm in front of the fingertip)
    ('Shot02_fingertip',  85, (0.50, 0.05, 1.30), (0.19, -0.53, 0.78), 8.0, (0.21, -0.50, 0.754)), # cl.2 barely visible cut (v03: focus ON fingertip)
    ('Shot03_split',      35, (0.15, -0.02, 1.05), (0.15, -0.76, 0.97), 5.6, None), # cl.3 paper vs knife + pain meter (v03 re-board; v03r4 35mm TIGHT (was 28mm) — the 28mm let the legs dominate the lower third and the PainMeter was unreadably small. 35mm + target (0.15,-0.76,0.97): face 39.3% wide IN, LooseSheet 41% IN, KnifeBlade IN, PainMeter IN, knees OUT (below the frame) (S3B diagnostic))
    ('Shot04_edge',       85, (-0.10, -0.05, 1.00), (0.16, -0.56, 0.752), 2.8, None),# cl.4 paper looks smooth (kept from v01)
    ('Shot05_saw',        85, (0.30, -0.30, 1.00), (-0.15, -0.95, 0.73), 8.0, None), # cl.5 microscope: a saw (v03r6: target z 0.70->0.73 — the v03r5 tilt-down overshot: the paper sat at y 58-72% (above centre) and the bottom 60% of the frame was empty desk. At z 0.73 the paper sits at y ~50-65% (more centred) and the dead desk drops to ~35% of the frame, while the FOV top (z ~0.90) still sits below the L arm's top (0.96). The microscope is at the paper's depth (0.5x, left of the paper) so it stays in focus; the R arm is on the LAP now (out of the frame)
    ('Shot06_tear',       55, (0.0, -0.35, 1.00), (-0.15, -0.95, 0.753), 8.0, None), # cl.6 tears, doesn't slice (v03r11: 55mm CLOSE macro at (0.0,-0.35,1.00), 0.65m from the paper — the v03r10 70mm macro (0.0,-0.20,1.00) STILL showed a huge diagonal arm: it is the L SHOULDER/UPPER ARM (not the R arm — the R shoulder is 39deg off-axis, OUT; the L shoulder sits almost directly ABOVE the paper (only 0.07m right, 0.04m forward, 0.21m above it), so from any camera looking down at the paper it sits 11-13deg off-axis, just inside a 70mm FOV (14.4deg vert). Pulling the camera BACK reduces the off-axis angle (worse); the fix is to move it CLOSER (0.65m) so the L shoulder is 20.9deg off-axis — outside a 55mm FOV (18.1deg vert) — while the 55mm frame (0.284m wide) still fits the 0.23m torn span at 81%. The paper height (~15% of frame) clears the A2 8% bar; the DOF at 55mm f/8 (0.53-0.77m) covers the paper (0.65m) + the microscope (0.70m). No Kai in the shot — the tear IS the shot
    ('Shot07_nerves',     85, (1.25, -0.20, 1.05), (1.22, -0.86, 0.78), 2.8, None),  # cl.7 packed with sensors
    ('Shot08_density',    50, (1.31, 0.05, 1.20), (1.31, -0.86, 0.77), None, None),  # cl.8 fingertip bright, palm dim
    ('Shot09_depth',      70, (1.75, -0.05, 1.12), (1.33, -0.82, 0.79), 5.6, None),  # cl.9 perfect depth (v03: 70mm, bigger gauge)
    ('Shot10_firing',     85, (1.05, -0.30, 1.05), (1.22, -0.86, 0.792), 8.0, None),# cl.10 nerves firing, intact (v03: focus ON dots + f/8)
    ('Shot11_noscab',     85, (1.22, -0.86, 1.45), (1.22, -0.86, 0.78), 2.8, None), # cl.11 no blood, no scab (top-down)
    ('Shot12_payoff',     50, (0.0, 0.95, 1.25), (0.05, -0.70, 1.02), 5.6, None),  # cl.12 paper beats knife (v03r11: camera (0.30,0.95,1.25)->(0.0,0.95,1.25) FRONT-ON + target (0.25,-0.70,1.02)->(0.05,-0.70,1.02) (aim AT the paper). The v03r6-r9 S12 camera sat to the RIGHT (x 0.30), so the paper (x 0.05) projected to the frame's RIGHT edge (x 85%) while the L hand — which approaches from the left and sits 0.10m in front of the paper — projected ~25% LEFT of it by perspective, no matter how far right the wrist moved (x 0.25 still landed at image x 60%). From FRONT-ON the perspective shift vanishes (the hand and the paper share a sightline): the paper sits at frame centre (x ~50%), the hand directly below it gripping its bottom edge, the face above. The L wrist returns to x 0.05 (directly below the paper's centre). The R arm stays on the lap (out of frame); the soles stay out of frame)
    ('Shot13_loop',       50, (0.37, -0.22, 1.13), (0.15, -0.56, 0.78), 16.0, (0.15, -0.59, 0.76)),  # cl.13 loop seam = S1's f0 macro framing exactly (v03r4 top-down macro; f/16 to match S1)
]
CAMS = {}
for nm, lens, pos, tgt, fs, fl in SHOTS:
    CAMS[nm], _ = shot_cam(nm, lens, pos, tgt, fs, focus_loc=fl)

# hook camera DOLLY-OUT + RACK FOCUS (v03r3): frame 1 is a fingertip MACRO
# (50mm, close on the hand/paper — the 28mm two-shot was a medium tableau,
# hand 7% wide, and failed the flinch test + the A8 hook bar). The camera
# dollies back/up over f0->f30 to the medium reaction framing (face + yanked
# hand), while the target tilts up from the hand to the face and the focus
# racks from the fingertip to the face. Eased (Bezier default). The old S1
# 15% push-in is GONE — a dolly-IN on a macro start would drive the camera
# into the desk. S13 sits at S1's f0 macro (no move) so the loop seam matches.
cam1 = CAMS['Shot01_hook']
tgt1 = bpy.data.objects['Shot01_hook_Target']
foc1 = bpy.data.objects['Shot01_hook_Focus']
# f0 — macro on the fingertip (matches the SHOTS-list start position; v03r4
# top-down: (0.37,-0.22,1.13) tgt (0.15,-0.56,0.78) foc fingertip (0.15,-0.59,0.76))
cam1.location = Vector((0.37, -0.22, 1.13)); key(cam1, 0)
tgt1.location = Vector((0.15, -0.56, 0.78)); key(tgt1, 0)
foc1.location = Vector((0.15, -0.59, 0.76)); key(foc1, 0)
# f30 — medium reaction framing (face + yanked hand), focus on the face.
# v03r4 CLOSER: cam (0.18,0.10,1.20) tgt (0.14,-0.90,1.15) — the v03r3
# reaction (0.18,0.20,1.25) left the face ~44% wide and the pain read as mild
# concern (too small to read at phone size). Closer = face ~48% wide (S1R2).
# The target is the face+HAND midpoint (0.14,-0.90,1.15), NOT the face
# alone — targeting the face put the hand below the frame at f45/f68 (the
# hand drops to the chest, 0.25 m below the face; a 50mm cannot hold both
# if it aims at the face). The focus stays on the face (the wince).
cam1.location = Vector((0.18, 0.10, 1.20)); key(cam1, 30)
tgt1.location = Vector((0.14, -0.90, 1.15)); key(tgt1, 30)
foc1.location = Vector((0.15, -0.94, 1.20)); key(foc1, 30)
# hold the reaction framing to the end of S1 (f68)
key(cam1, 68); key(tgt1, 68); key(foc1, 68)

scene.camera = cam1
bpy.ops.wm.save_as_mainfile(filepath=OUT)
print("SAVED", OUT, "| cameras:", len(CAMS), "| objects:", len(bpy.data.objects))
