"""The chip film's world: "silicon at night".

A black glossy floor with faint scribe lines, an iridescent wafer, a jewel-like 5 x 5 die with gold bond pads, glass
blocks with glowing cores, light-carrying copper wires, and numbers as columns of small glass cells whose glow is the
real value. One colour per meaning (matches the lesson): magenta = placed blocks, amber = DMA (the block to place),
ice = blocks not yet placed, cyan = wires, violet = attention, mint = chip facts.

Generic helpers (boxes, cameras, keys, pins, save) come from l2kit.py.
"""
import math

import bmesh
import bpy
from mathutils import Vector

import l2kit as K

lin = K.lin
MAG = lin("#ff2bd6")
AMBER = lin("#ffae1f")
ICE = lin("#cfe4ff")
CYAN = lin("#22d3ee")
VIOLET = lin("#9b6bff")
MINT = lin("#3ee6a8")
GOLD = lin("#d9a441")
NEGC = lin("#4a5cff")          # negative values: deep blue
FAMILY = {"placed": MAG, "current": AMBER, "unplaced": ICE, "wire": CYAN, "attend": VIOLET, "meta": MINT, "raw": ICE}


# ------------------------------------------------------------------------------------------------ materials
def thin_film(m, thickness=520.0, ior=1.46):
    b = K.bsdf(m)
    for nm, v in (("Thin Film Thickness", thickness), ("Thin Film IOR", ior)):
        if nm in b.inputs:
            b.inputs[nm].default_value = v
    return m


_M = {}


def mat(name):
    if name in _M:
        return _M[name]
    if name == "floor":
        m = K.principled("floor", (0.004, 0.005, 0.008, 1), rough=0.22, coat=0.6, coat_rough=0.05)
        nt = m.node_tree
        # faint scribe-line grid (emission), fading out with distance from the set
        tc = nt.nodes.new("ShaderNodeTexCoord")
        mp = nt.nodes.new("ShaderNodeMapping")
        mp.inputs["Scale"].default_value = (1 / 0.9, 1 / 0.9, 1)
        br = nt.nodes.new("ShaderNodeTexBrick")
        br.inputs["Scale"].default_value = 1.0
        br.inputs["Mortar Size"].default_value = 0.012
        br.inputs["Color1"].default_value = (0, 0, 0, 1)
        br.inputs["Color2"].default_value = (0, 0, 0, 1)
        br.inputs["Mortar"].default_value = (1, 1, 1, 1)
        br.offset = 0.0
        br.squash = 1.0
        ln = nt.nodes.new("ShaderNodeVectorMath")
        ln.operation = "LENGTH"
        rg = nt.nodes.new("ShaderNodeMapRange")
        rg.inputs["From Min"].default_value = 3.0
        rg.inputs["From Max"].default_value = 14.0
        rg.inputs["To Min"].default_value = 1.0
        rg.inputs["To Max"].default_value = 0.0
        mul = nt.nodes.new("ShaderNodeMath")
        mul.operation = "MULTIPLY"
        mul2 = nt.nodes.new("ShaderNodeMath")
        mul2.operation = "MULTIPLY"
        mul2.inputs[1].default_value = 0.22
        nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
        nt.links.new(mp.outputs["Vector"], br.inputs["Vector"])
        nt.links.new(tc.outputs["Object"], ln.inputs[0])
        nt.links.new(ln.outputs["Value"], rg.inputs["Value"])
        nt.links.new(br.outputs["Fac"], mul.inputs[0])
        nt.links.new(rg.outputs["Result"], mul.inputs[1])
        nt.links.new(mul.outputs[0], mul2.inputs[0])
        b = K.bsdf(m)
        b.inputs["Emission Color"].default_value = lin("#2a6cff")
        nt.links.new(mul2.outputs[0], b.inputs["Emission Strength"])
    elif name == "wafer":
        m = K.principled("wafer", (0.035, 0.04, 0.05, 1), rough=0.12, metallic=0.85)
        thin_film(m, 560, 1.5)
    elif name == "silicon":
        m = K.principled("silicon", (0.05, 0.055, 0.07, 1), rough=0.16, metallic=0.75, coat=0.4, coat_rough=0.08)
        thin_film(m, 430, 1.46)
    elif name == "ndie":
        m = K.principled("ndie", (0.008, 0.009, 0.014, 1), rough=0.38, metallic=0.7, coat=0.3, coat_rough=0.25)
        thin_film(m, 700, 1.46)
    elif name == "cellsi":
        m = K.principled("cellsi", (0.03, 0.035, 0.05, 1), rough=0.2, metallic=0.6, coat=0.6, coat_rough=0.06,
                         emission=lin("#6fa8ff"), emit=0.035)
        thin_film(m, 610, 1.46)
    elif name == "gold":
        m = K.principled("gold", lin("#e8b04a"), rough=0.22, metallic=1.0)
    elif name == "scribe":
        m = K.principled("scribe", (0.01, 0.012, 0.016, 1), rough=0.5)
    elif name == "glass":
        m = K.principled("glassb", (0.9, 0.95, 1.0, 1), rough=0.06, transmission=1.0, ior=1.45)
    elif name == "smoke":
        m = K.principled("smoke", (0.02, 0.025, 0.035, 1), rough=0.12, coat=0.9, coat_rough=0.03)
    elif name == "steel":
        m = K.principled("steel", (0.6, 0.63, 0.68, 1), rough=0.25, metallic=1.0, aniso=0.5)
    else:
        raise KeyError(name)
    _M[name] = m
    return m


def cell_mat(name, color, strength=0.0):
    """A small glass cell: dark smoked body, emission colour + strength keyable (nodes 'glow' and the BSDF colour)."""
    m = K.principled(name, (0.012, 0.015, 0.022, 1), rough=0.14, coat=0.9, coat_rough=0.04)
    b = K.bsdf(m)
    b.inputs["Emission Color"].default_value = color
    b.inputs["Emission Strength"].default_value = strength
    return m


def key_cell(m, f, color, strength):
    b = K.bsdf(m)
    b.inputs["Emission Color"].default_value = color
    b.inputs["Emission Color"].keyframe_insert("default_value", frame=f)
    b.inputs["Emission Strength"].default_value = strength
    b.inputs["Emission Strength"].keyframe_insert("default_value", frame=f)


def glow_of(v, vmax, family, lo=0.06, hi=3.6, gamma=0.75):
    """A value -> (colour, strength): zero is a dim cell, size is brightness, negative values turn deep blue."""
    if abs(v) < 1e-9:
        return FAMILY[family] if isinstance(family, str) else family, lo
    c = FAMILY[family] if isinstance(family, str) else family
    if v < 0:
        c = NEGC
    return c, lo + hi * min(1.0, abs(v) / vmax) ** gamma


def emit_mat(name, color, strength=0.0):
    return K.light_mat(name, color, strength)


# ------------------------------------------------------------------------------------------------ the set
def world(sc, strength=1.0):
    w = bpy.data.worlds.new("world")
    sc.world = w
    w.use_nodes = True
    nt = w.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Strength"].default_value = strength
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    e = ramp.color_ramp.elements
    e[0].position, e[0].color = 0.0, (0.006, 0.008, 0.02, 1)
    e[1].position, e[1].color = 0.35, (0.001, 0.001, 0.003, 1)
    m = e.new(0.06)
    m.color = (0.02, 0.018, 0.05, 1)
    nt.links.new(tc.outputs["Generated"], sep.inputs[0])
    nt.links.new(sep.outputs["Z"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bg.inputs["Color"])
    nt.links.new(bg.outputs[0], out.inputs[0])


def floor_and_wafer():
    bpy.ops.mesh.primitive_plane_add(size=80, location=(0, 0, -0.002))
    fl = bpy.context.active_object
    fl.name = "floor"
    fl.data.materials.append(mat("floor"))
    bpy.ops.mesh.primitive_cylinder_add(vertices=192, radius=6.2, depth=0.03, location=(0, 0, 0.013))
    wf = bpy.context.active_object
    wf.name = "wafer"
    wf.data.materials.append(mat("wafer"))
    for p in wf.data.polygons:
        p.use_smooth = True
    # neighbour dies on the wafer (dark silicon squares, so the wafer reads as a wafer)
    P = 2.9
    for i in range(-2, 3):
        for j in range(-2, 3):
            if (i, j) == (0, 0):
                continue
            cx, cy = i * P, j * P
            if math.hypot(cx, cy) + 1.4 * 1.414 > 6.1:
                continue
            K.rbox(f"nd{i}{j}", (2.7, 2.7, 0.03), bevel=0.004, seg=2, mat=mat("ndie"), loc=(cx, cy, 0.043))


DIE_P = 0.5            # cell pitch on the die
DIE_Z = 0.16           # top of the die cells


def die_xy(cx, cy):
    """Lesson cell (x, y) -> world (x, y): y=0 is the far row, so 'above' on the board is further from the camera."""
    return ((cx - 2) * DIE_P, (2 - cy) * DIE_P)


def die():
    """The 5 x 5 die: silicon body, 25 slightly raised cells, a seal ring and gold bond pads. Returns pad objects
    in a fixed order (front edge left->right, then right edge front->back, ...)."""
    root = K.empty("die")
    S = 5 * DIE_P + 0.36
    K.rbox("die_body", (S, S, 0.1), bevel=0.012, seg=3, mat=mat("silicon"), loc=(0, 0, 0.08), parent=root)
    K.rbox("die_seal", (S - 0.08, S - 0.08, 0.012), bevel=0.004, seg=2, mat=mat("steel"), loc=(0, 0, 0.128), parent=root)
    K.rbox("die_core", (5 * DIE_P + 0.04, 5 * DIE_P + 0.04, 0.016), bevel=0.004, seg=2, mat=mat("scribe"), loc=(0, 0, 0.134), parent=root)
    cells = {}
    for cy in range(5):
        for cx in range(5):
            x, y = die_xy(cx, cy)
            cells[(cx, cy)] = K.rbox(f"cell_{cx}{cy}", (DIE_P - 0.03, DIE_P - 0.03, 0.022), bevel=0.006, seg=3,
                                     mat=mat("cellsi"), loc=(x, y, 0.147), parent=root)
    pads = []
    n = 6
    half = S / 2 - 0.09
    for side in range(4):
        for k in range(n):
            u = -half + 0.2 + k * (2 * half - 0.4) / (n - 1)
            if side == 0:
                loc = (u, -half, 0.141)
            elif side == 1:
                loc = (half, u, 0.141)
            elif side == 2:
                loc = (-u, half, 0.141)
            else:
                loc = (-half, -u, 0.141)
            pads.append(K.rbox(f"pad_{side}_{k}", (0.1, 0.1, 0.012), bevel=0.003, seg=2, mat=mat("gold"), loc=loc))
    return root, cells, pads


def block(name, family, loc, size=0.34, h=0.18, glow=3.0):
    """A glass block with a glowing core. Returns (root, core_material). Pins: <name>_top, <name>_front."""
    root = K.empty(name, loc)
    c = FAMILY[family]
    core_m = cell_mat(name + "_core", c, glow)
    K.rbox(name + "_core", (size * 0.62, size * 0.62, h * 0.55), bevel=0.02, seg=4, mat=core_m, loc=(0, 0, h / 2), parent=root)
    shell = K.rbox(name + "_shell", (size, size, h), bevel=0.035, seg=5, mat=mat("glass"), loc=(0, 0, h / 2), parent=root)
    shell.visible_shadow = False
    K.rbox(name + "_base", (size * 0.92, size * 0.92, 0.02), bevel=0.006, seg=2, mat=mat("steel"), loc=(0, 0, 0.01), parent=root)
    K.empty(name + "_top", (0, 0, h + 0.02), parent=root)
    K.empty(name + "_front", (0, -size / 2, h / 2), parent=root)
    return root, core_m


def column(name, n, loc, family, cell=0.085, gap=0.016, parent=None, start=0.0):
    """A vertical column of n glass cells standing at loc (base). Returns (root, [cell materials]).
    Pins: <name>_c<k> (k = 0 at the bottom), <name>_top. Grow it with root.scale."""
    root = K.empty(name, loc, parent)
    mats = []
    pitch = cell + gap
    K.rbox(name + "_foot", (cell + 0.03, cell + 0.03, 0.012), bevel=0.004, seg=2, mat=mat("steel"), loc=(0, 0, 0.006), parent=root)
    for k in range(n):
        m = cell_mat(f"{name}_m{k}", FAMILY[family] if isinstance(family, str) else family, start)
        z = 0.012 + gap + k * pitch + cell / 2
        K.rbox(f"{name}_c{k}", (cell, cell, cell), bevel=0.012, seg=3, mat=m, loc=(0, 0, z), parent=root)
        K.empty(f"{name}_p{k}", (cell / 2 + 0.01, 0, z), parent=root)
        mats.append(m)
    K.empty(name + "_top", (0, 0, 0.012 + gap + n * pitch + 0.02), parent=root)
    return root, mats


def tube(name, a, b, r, mat_, lift=0.0, res=24):
    """A straight (or gently lifted) light tube a -> b as a bevelled curve with use_path (for Follow Path).
    Grow with data.bevel_factor_end."""
    a, b = Vector(a), Vector(b)
    cu = bpy.data.curves.new(name, "CURVE")
    cu.dimensions = "3D"
    cu.bevel_depth = r
    cu.bevel_resolution = 4
    cu.resolution_u = res
    cu.use_fill_caps = True
    cu.use_path = True
    cu.path_duration = 100
    cu.bevel_factor_mapping_end = "SPLINE"
    sp = cu.splines.new("BEZIER")
    sp.bezier_points.add(1)
    p0, p1 = sp.bezier_points
    mid = (a + b) / 2 + Vector((0, 0, lift))
    for p, co, h1, h2 in ((p0, a, a + (mid - a) * 0.0 - (mid - a) * 0.3, a + (mid - a) * 0.66),
                          (p1, b, b + (mid - b) * 0.66, b - (mid - b) * 0.3)):
        p.co = co
        p.handle_left_type = p.handle_right_type = "FREE"
        p.handle_left, p.handle_right = h1, h2
    o = bpy.data.objects.new(name, cu)
    K._link(o)
    cu.materials.append(mat_)
    o.visible_shadow = False
    return o


def follower(name, curve, r, mat_):
    """A small glowing bead that rides `curve` (Follow Path, fixed position). Key with ride()."""
    bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=12, radius=r, location=(0, 0, 0))
    o = bpy.context.active_object
    o.name = name
    o.data.materials.append(mat_)
    for p in o.data.polygons:
        p.use_smooth = True
    c = o.constraints.new("FOLLOW_PATH")
    c.name = "path"
    c.target = curve
    c.use_fixed_location = True
    o.visible_shadow = False
    o.scale = (0, 0, 0)
    return o


def ride(o, f0, f1, u0, u1, pop=4):
    """Bead travels the curve from u0 to u1 between f0 and f1, popping in and out."""
    c = o.constraints["path"]
    for f, u in ((f0, u0), (f1, u1)):
        c.offset_factor = u
        o.keyframe_insert(f'constraints["path"].offset_factor', frame=f)
    for f, s in ((f0 - pop, 0.0), (f0, 1.0), (f1, 1.0), (f1 + pop, 0.0)):
        o.scale = (s, s, s)
        o.keyframe_insert("scale", frame=f)


def lights(focus=(0, 0, 0.8)):
    fx, fy, fz = focus
    K.soft_light("key", (fx - 5.0, fy - 6.0, fz + 6.5), focus, 2600.0, 9.0, (0.86, 0.92, 1.0))
    K.soft_light("top", (fx + 0.5, fy, fz + 8.0), focus, 900.0, 10.0, (1.0, 1.0, 1.0))
    K.soft_light("rimM", (fx + 6.0, fy + 6.5, fz + 2.2), focus, 2200.0, 6.0, (1.0, 0.45, 0.85))
    K.soft_light("rimC", (fx - 6.5, fy + 5.5, fz + 2.0), focus, 1900.0, 6.0, (0.35, 0.8, 1.0))
    K.soft_light("low", (fx + 2.0, fy - 7.0, fz - 0.2), focus, 300.0, 8.0, (1.0, 0.75, 0.55))


def configure(sc, samples=128, exposure=0.0):
    K.configure(sc, samples=samples, exposure=exposure, glare=True)
    sc.view_settings.look = "AgX - High Contrast"
    nt = sc.node_tree
    gl = [n for n in nt.nodes if n.bl_idname == "CompositorNodeGlare"][0]
    gl.threshold = 1.3
    gl.mix = -0.72
    gl.size = 8
    # a light vignette + a touch of lens distortion, for a filmed look
    comp = [n for n in nt.nodes if n.bl_idname == "CompositorNodeComposite"][0]
    ld = nt.nodes.new("CompositorNodeLensdist")
    ld.inputs[1].default_value = -0.008
    ld.inputs[2].default_value = 0.012
    nt.links.new(gl.outputs["Image"], ld.inputs["Image"])
    nt.links.new(ld.outputs["Image"], comp.inputs["Image"])
