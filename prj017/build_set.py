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
M_NERVE  = mat('Nerve', (0.9, 0.15, 0.10), 0.3, emission=(1.0, 0.15, 0.08), estr=4.0)
M_DERMIS = mat('Dermis', (0.85, 0.45, 0.40), 0.6)
M_FAT    = mat('Fat', (0.95, 0.80, 0.45), 0.7)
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
box('KnifeBlade', (0.13, -0.60, 0.754), (0.09, 0.016, 0.0018), M_STEEL, rot=(0, 0, 0.5))
box('KnifeHandle', (0.20, -0.56, 0.757), (0.045, 0.016, 0.010), M_DARK, rot=(0, 0, 0.5))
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
box('ScissorA', (-0.10, -0.95, 0.753), (0.05, 0.008, 0.0015), M_STEEL, rot=(0, 0, 0.5))
box('ScissorB', (-0.10, -0.95, 0.754), (0.05, 0.008, 0.0015), M_STEEL, rot=(0, 0, -0.5))
torus('ScissorH1', (-0.13, -0.97, 0.754), 0.008, 0.002, M_RED, rot=(math.pi/2, 0, 0))
torus('ScissorH2', (-0.07, -0.93, 0.754), 0.008, 0.002, M_RED, rot=(math.pi/2, 0, 0))
# 17 pencil
cyl('Pencil', (-0.35, -0.60, 0.752), 0.0035, 0.09, M_YELLOW, rot=(math.pi/2, 0, 1.2))
# 19 sticky-note pad + 20 eraser (v02: foreground props for the wide shots — world density)
box('StickyNotes', (-0.05, -0.45, 0.754), (0.038, 0.038, 0.004), M_YELLOW, rot=(0, 0, 0.2))
box('Eraser', (0.30, -0.48, 0.754), (0.02, 0.01, 0.006), M_WHITE, rot=(0, 0, -0.3))
# 21 payoff paper (v02): A4 sheet held up by Kai's LEFT hand in S12 only —
# hidden on all other frames via hide_render keys in build_kai.py.
box('PayoffPaper', (0.05, -0.70, 1.02), (0.105, 0.0005, 0.1485), M_PAPER, rot=(0.08, 0, 0.06))
# 18 saw-edge paper (macro subject for shots 5-6): jagged fibre edge
box('SawPaper', (-0.15, -0.98, 0.752), (0.11, 0.06, 0.0008), M_PAPER, rot=(0, 0, 0.35))
for i in range(7):
    cone(f'SawTooth{i}', (-0.19 + i*0.013, -0.945, 0.753), 0.004, 0.012, M_PAPER, rot=(math.pi/2, 0, 0.35))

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
for i, (nx, ny) in enumerate(((-0.04, -0.03), (0.0, -0.04), (0.04, -0.02), (-0.02, 0.02), (0.03, 0.03), (0.0, 0.0), (-0.05, 0.01), (0.05, -0.05))):
    sph(f'Nerve{i}', (1.22 + nx, -0.86 + ny, 0.792), 0.009, M_NERVE)
# v02: glowing nerve FIBRES across the disc top (S7/S10 "nerves" legibility)
for i, ang in enumerate((0.3, 1.2, 2.1)):
    cyl(f'NerveFibre{i}', (1.22, -0.86, 0.79), 0.002, 0.11, M_NERVE, rot=(math.pi/2, 0, ang))
# depth gauge beside it: ruler + green "perfect depth" marker
# v02: WIDER (0.015) + taller (0.12) + tick marks + mark moved to the dermis
# level (z=0.767, was 0.815) + repositioned ON the stool at (1.44, -0.78).
box('Gauge', (1.44, -0.78, 0.80), (0.015, 0.02, 0.12), M_WHITE)
for i, gz in enumerate((0.76, 0.78, 0.80, 0.82)):
    box(f'GaugeTick{i}', (1.44, -0.78, gz), (0.018, 0.004, 0.002), M_DARK)
box('GaugeMark', (1.44, -0.78, 0.767), (0.02, 0.024, 0.008), M_GREEN)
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

# ---------------------------------------------------------------- lighting
w = bpy.data.worlds.new('World'); scene.world = w; w.use_nodes = True
w.node_tree.nodes['Background'].inputs[0].default_value = (0.05, 0.045, 0.04, 1)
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
box('BackdropBlue', (1.25, -1.38, 0.75), (0.50, 0.01, 0.75), M_BACKDROP)
# v02 round 2: blue backdrop behind the DESK — covers the shadowed floor gap
# between the desk's far edge (y=-1.0) and the back wall (y=-1.42), which
# rendered as a black band across S1/S3/S5/S6. Low (z 0.4-1.3) so it reads as
# a backsplash, not a panel; the wall clock/poster above z 1.3 stay visible.
box('BackdropDesk', (0.0, -1.35, 0.85), (1.4, 0.01, 0.9), M_BACKDROP)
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
def shot_cam(name, lens, pos, target_loc, fstop=None):
    tgt = empty(name + '_Target', target_loc, size=0.04)
    cam_data = bpy.data.cameras.new(name)
    cam_data.lens = lens
    if fstop:
        cam_data.dof.use_dof = True
        cam_data.dof.focus_object = tgt
        cam_data.dof.aperture_fstop = fstop
    cam = bpy.data.objects.new(name, cam_data)
    scene.collection.objects.link(cam)
    cam.location = pos
    c = cam.constraints.new('TRACK_TO'); c.target = tgt
    c.track_axis = 'TRACK_NEGATIVE_Z'; c.up_axis = 'UP_Y'
    return cam, tgt

SHOTS = [
    # (name, lens, pos, target, fstop) — clause order from the PRJ-017 draft script
    # v02 changes: S1 tighter (fingertip larger) + knife in frame; S3 closer/higher
    # (feet out of frame); S5/S6 moved to the front-right diagonal — v01 position
    # put Kai's LEFT arm 0.15 m in front of the lens (the brown blur); f/4 for DOF;
    # S7-S11 re-aimed at the moved XS disc (1.22, -0.86) with DISTINCT framings;
    # S12 re-staged for the payoff (held paper + knife); S13 = S1 framing exactly.
    ('Shot01_hook',       50, (0.15, 0.75, 1.22), (0.20, -0.70, 0.90), None),   # cl.1 yelp — Kai yanks finger back
    ('Shot02_fingertip',  85, (0.30, 0.10, 1.12), (0.21, -0.50, 0.76), 4.0), # cl.2 barely visible cut (r3: pulled back + right — hand and paper at near-equal distance, fingertip + cut line centred)
    ('Shot03_split',      50, (0.0, 1.05, 1.30),  (0.30, -0.62, 0.90), None),  # cl.3 paper vs knife (r2: 50mm — feet out)
    ('Shot04_edge',       85, (-0.10, -0.05, 1.00), (0.16, -0.56, 0.752), 2.8),# cl.4 paper looks smooth
    ('Shot05_saw',        100, (0.18, -0.48, 0.88), (-0.15, -0.95, 0.753), 4.0), # cl.5 microscope: a saw
    ('Shot06_tear',       85, (0.18, -0.48, 0.88), (-0.15, -0.95, 0.753), 4.0),  # cl.6 tears, doesn't slice
    ('Shot07_nerves',     85, (1.25, -0.20, 1.05), (1.22, -0.86, 0.78), 2.8),  # cl.7 packed with sensors
    ('Shot08_density',    50, (1.31, 0.05, 1.20), (1.31, -0.86, 0.77), None),  # cl.8 fingertip bright, palm dim
    ('Shot09_depth',      50, (1.70, -0.20, 1.10), (1.33, -0.82, 0.79), 4.0),  # cl.9 perfect depth (r2: 50mm f/4, pulled back — gauge sharp + disc in frame)
    ('Shot10_firing',     100, (1.05, -0.35, 0.90), (1.22, -0.86, 0.78), 2.8),# cl.10 nerves firing, intact
    ('Shot11_noscab',     85, (1.22, -0.86, 1.45), (1.22, -0.86, 0.78), 2.8), # cl.11 no blood, no scab (top-down)
    ('Shot12_payoff',     35, (0.25, 0.85, 1.05), (0.25, -0.70, 0.85), None),  # cl.12 paper beats knife
    ('Shot13_loop',       50, (0.15, 0.75, 1.22), (0.20, -0.70, 0.90), None),  # cl.13 loop seam = shot 1 framing
]
CAMS = {}
for nm, lens, pos, tgt, fs in SHOTS:
    CAMS[nm], _ = shot_cam(nm, lens, pos, tgt, fs)

# hook camera push-in: 15% dolly toward the target over f0 -> f120 (eased, Bezier default)
cam1 = CAMS['Shot01_hook']
p0 = Vector(cam1.location); tgt1 = Vector((0.20, -0.70, 0.90))
p1 = p0 + (tgt1 - p0) * 0.15
cam1.location = p0; key(cam1, 0)
cam1.location = p1; key(cam1, 120)

scene.camera = cam1
bpy.ops.wm.save_as_mainfile(filepath=OUT)
print("SAVED", OUT, "| cameras:", len(CAMS), "| objects:", len(bpy.data.objects))
