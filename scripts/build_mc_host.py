from pathlib import Path
import bpy
import bmesh
import math
import os
from mathutils import Vector

import sys
def _resolve_project_dir() -> Path:
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    if "--project" in argv:
        return Path(argv[argv.index("--project") + 1]).resolve()
    return Path(os.environ.get("PROJECT_DIR", ".")).resolve()

PROJ_DIR = _resolve_project_dir()
BLENDER_DIR = PROJ_DIR / "03_视觉设计" / "blender"
BLENDER_DIR.mkdir(parents=True, exist_ok=True)
OUT_BLEND = str(BLENDER_DIR / "mc_host_ep05.blend")
PREVIEW_DIR = str(BLENDER_DIR / "previews_mc")
os.makedirs(PREVIEW_DIR, exist_ok=True)

U = 0.056  # 1 Minecraft pixel unit = 5.6cm -> head = 8U = 44.8cm, super clean studio scale


def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def srgb_to_linear(c):
    if c <= 0.04045:
        return c / 12.92
    return ((c + 0.055) / 1.055) ** 2.4


def hex_rgba(hex_str, a=1.0):
    h = hex_str.lstrip("#")
    return (
        srgb_to_linear(int(h[0:2], 16) / 255.0),
        srgb_to_linear(int(h[2:4], 16) / 255.0),
        srgb_to_linear(int(h[4:6], 16) / 255.0),
        a,
    )


def make_mat(name, hex_color, roughness=0.45, metallic=0.0, specular=0.45, coat=0.0, emission=0.0):
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    bsdf = next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    rgba = hex_rgba(hex_color)
    bsdf.inputs["Base Color"].default_value = rgba
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = specular
    if "Coat Weight" in bsdf.inputs and coat > 0:
        bsdf.inputs["Coat Weight"].default_value = coat
    if emission > 0 and "Emission Color" in bsdf.inputs:
        bsdf.inputs["Emission Color"].default_value = rgba
        bsdf.inputs["Emission Strength"].default_value = emission
    mat.diffuse_color = rgba
    return mat


def create_materials():
    return {
        # Crisp Bare-Bones / Mojang Trailer vinyl-matte palette (punchy, clean, zero muddiness!)
        "skin_main":    make_mat("skin_main",    "#F4C095", roughness=0.48, specular=0.35),
        "skin_shade":   make_mat("skin_shade",   "#E2A77B", roughness=0.50, specular=0.32),
        "skin_blush":   make_mat("skin_blush",   "#EF9880", roughness=0.52, specular=0.25),
        "hair_dark":    make_mat("hair_dark",    "#141822", roughness=0.64, specular=0.22, coat=0.0),
        "hair_accent":  make_mat("hair_accent",  "#1B2130", roughness=0.62, specular=0.24, coat=0.0),
        "brow_dark":    make_mat("brow_dark",    "#1A1513", roughness=0.45, specular=0.30),
        "eye_white":    make_mat("eye_white",    "#FAFBFD", roughness=0.18, specular=0.60, emission=0.12),
        "eye_pupil":    make_mat("eye_pupil",    "#111524", roughness=0.08, specular=0.90, coat=0.60),
        "eye_glint":    make_mat("eye_glint",    "#FFFFFF", roughness=0.05, emission=0.70),
        "mouth_smile":  make_mat("mouth_smile",  "#C96E68", roughness=0.42, specular=0.35),
        "mouth_dark":   make_mat("mouth_dark",   "#4B1822", roughness=0.40, specular=0.25),
        "mouth_tongue": make_mat("mouth_tongue", "#E8717B", roughness=0.40, specular=0.35),
        # Clean stylish outfit: heather-gray hoodie/crewneck + crisp white inner tee + navy-slate accent + jeans + sneakers
        "sweater_main": make_mat("sweater_main", "#BCC6D6", roughness=0.62, specular=0.24),
        "sweater_rib":  make_mat("sweater_rib",  "#99A5B8", roughness=0.66, specular=0.22),
        "sweater_acc":  make_mat("sweater_acc",  "#4E63D6", roughness=0.48, specular=0.35),
        "shirt_white":  make_mat("shirt_white",  "#F9FAFD", roughness=0.52, specular=0.30),
        "pants_dark":   make_mat("pants_dark",   "#262E3E", roughness=0.60, specular=0.25),
        "shoe_white":   make_mat("shoe_white",   "#F5F7FB", roughness=0.38, specular=0.45),
        "shoe_blue":    make_mat("shoe_blue",    "#3366CC", roughness=0.42, specular=0.42),

        # Rich cinematic tech-creator studio room palette
        "backdrop":     make_mat("backdrop",     "#2E2B56", roughness=0.92, specular=0.06),
        "desk_top":     make_mat("desk_top",     "#2B2E3C", roughness=0.34, specular=0.52),
        "desk_edge":    make_mat("desk_edge",    "#1A1D26", roughness=0.34, metallic=0.65),
        "chair_body":   make_mat("chair_body",   "#3F3D62", roughness=0.52, specular=0.32),
        "chair_dark":   make_mat("chair_dark",   "#181A24", roughness=0.36, metallic=0.45),
        "mon_frame":    make_mat("mon_frame",    "#161922", roughness=0.30, metallic=0.35),
        "mon_screen":   make_mat("mon_screen",   "#0D1117", roughness=0.14, specular=0.65, emission=0.35),
        "mon_accent":   make_mat("mon_accent",   "#58D5FF", roughness=0.18, emission=3.4),
        "mon_green":    make_mat("mon_green",    "#48E596", roughness=0.18, emission=2.6),
        "mon_purple":   make_mat("mon_purple",   "#AE94FF", roughness=0.18, emission=2.8),
        "mon_white":    make_mat("mon_white",    "#F2F5FF", roughness=0.18, emission=2.4),
        "led_warm":     make_mat("led_warm",     "#FFAA54", roughness=0.20, emission=4.2),
        "led_cyan":     make_mat("led_cyan",     "#4CD8FF", roughness=0.20, emission=3.8),
        "kb_frame":     make_mat("kb_frame",     "#1F232F", roughness=0.36, specular=0.48),
        "kb_key":       make_mat("kb_key",       "#4B5266", roughness=0.42, specular=0.42),
        "kb_accent":    make_mat("kb_accent",    "#7F72F2", roughness=0.38, specular=0.45),
        "kb_cyan":      make_mat("kb_cyan",      "#48C6EB", roughness=0.38, specular=0.45),
        "pad_dark":     make_mat("pad_dark",     "#1D202C", roughness=0.80, specular=0.14),
        "wood_warm":    make_mat("wood_warm",    "#BA7F4C", roughness=0.52, specular=0.28),
        "wood_slat":    make_mat("wood_slat",    "#9B653B", roughness=0.56, specular=0.25),
        "lamp_shade":   make_mat("lamp_shade",   "#FFE8C4", roughness=0.60, emission=2.6),
        "plant_green":  make_mat("plant_green",  "#3FA96A", roughness=0.50, specular=0.30),
        "plant_dark":   make_mat("plant_dark",   "#2B824E", roughness=0.52, specular=0.28),
        "pot_cream":    make_mat("pot_cream",    "#EBE2D5", roughness=0.56, specular=0.28),
        "mug_coral":    make_mat("mug_coral",    "#E67855", roughness=0.28, specular=0.55, coat=0.35),
        "book_blue":    make_mat("book_blue",    "#3B6CD8", roughness=0.55, specular=0.25),
        "book_amber":   make_mat("book_amber",   "#E29C3B", roughness=0.55, specular=0.25),
        "book_teal":    make_mat("book_teal",    "#2FA39A", roughness=0.55, specular=0.25),
    }


def make_image_screen_mat(name, img_path, emission_strength=1.55):
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    tex = nt.nodes.new("ShaderNodeTexImage")
    img = bpy.data.images.load(img_path, check_existing=True)
    img.pack()
    tex.image = img
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    if "Emission Color" in bsdf.inputs:
        nt.links.new(tex.outputs["Color"], bsdf.inputs["Emission Color"])
        bsdf.inputs["Emission Strength"].default_value = emission_strength
    bsdf.inputs["Roughness"].default_value = 0.16
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.55
    return mat


def build_uv_screen_quad(name, width, height, loc, rot, mat, parent=None, collection=None):
    """Build a crisp UV-mapped screen plane facing -Y locally so UI text reads cleanly left-to-right."""
    bm = bmesh.new()
    hw, hh = width * 0.5, height * 0.5
    # Facing -Y: left is -X (u=0), right is +X (u=1), bottom is -Z (v=0), top is +Z (v=1)
    v0 = bm.verts.new((-hw, 0.0, -hh))
    v1 = bm.verts.new(( hw, 0.0, -hh))
    v2 = bm.verts.new(( hw, 0.0,  hh))
    v3 = bm.verts.new((-hw, 0.0,  hh))
    f = bm.faces.new((v0, v1, v2, v3))
    uv_layer = bm.loops.layers.uv.new("UVMap")
    uvs = ((0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0))
    for loop, uv in zip(f.loops, uvs):
        loop[uv_layer].uv = uv
    mesh = bpy.data.meshes.new(name + "_Mesh")
    bm.to_mesh(mesh)
    bm.free()
    mesh.materials.append(mat)
    obj = bpy.data.objects.new(name, mesh)
    obj.location = loc
    obj.rotation_euler = rot
    if parent:
        obj.parent = parent
    (collection or bpy.context.scene.collection).objects.link(obj)
    return obj


def make_empty(name, loc=(0, 0, 0), parent=None, collection=None):
    e = bpy.data.objects.new(name, None)
    e.empty_display_type = 'PLAIN_AXES'
    e.empty_display_size = 0.08
    e.location = loc
    if parent:
        e.parent = parent
    (collection or bpy.context.scene.collection).objects.link(e)
    return e


def build_box(name, size, loc, mat, bevel=0.012, segs=2, rot=(0, 0, 0), parent=None, collection=None):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, verts=bm.verts, vec=size)
    if bevel > 0:
        bmesh.ops.bevel(bm, geom=list(bm.edges), offset=bevel, segments=segs, profile=0.5, affect='EDGES', clamp_overlap=True)
    mesh = bpy.data.meshes.new(name + "_Mesh")
    bm.to_mesh(mesh)
    bm.free()
    mesh.materials.append(mat)
    for p in mesh.polygons:
        p.use_smooth = True
    obj = bpy.data.objects.new(name, mesh)
    obj.location = loc
    obj.rotation_euler = rot
    if parent:
        obj.parent = parent
    (collection or bpy.context.scene.collection).objects.link(obj)
    return obj


def build_cylinder(name, radius, depth, loc, mat, segs=24, rot=(0, 0, 0), parent=None, collection=None):
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=segs, radius1=radius, radius2=radius, depth=depth)
    mesh = bpy.data.meshes.new(name + "_Mesh")
    bm.to_mesh(mesh)
    bm.free()
    mesh.materials.append(mat)
    for p in mesh.polygons:
        p.use_smooth = True
    obj = bpy.data.objects.new(name, mesh)
    obj.location = loc
    obj.rotation_euler = rot
    if parent:
        obj.parent = parent
    (collection or bpy.context.scene.collection).objects.link(obj)
    return obj


def build_mc_character(mats, char_col):
    """
    Mojang Official Trailer / Bare Bones stylized block character!
    Clean beveled blocks, 3D layered hair & bangs, real 3D inset expressive eyes/eyelids/brows/mouth,
    and seamless rounded-elbow bendable arms!
    """
    # Seated neatly behind desk with generous elbow/hand clearance above keyboard & mouse!
    rig_root = make_empty("Rig_Root", loc=(0.0, 0.25, 0.53), collection=char_col)
    rig_torso = make_empty("Rig_Torso", loc=(0.0, 0.0, 0.0), parent=rig_root, collection=char_col)

    # ---------------- 1. TORSO (Clean 8U x 4.6U x 10.5U block + crisp crewneck sweater details!) ----------------
    tw, td, th = 8.0 * U, 4.6 * U, 10.2 * U
    build_box("MC_Torso_Main", (tw, td, th), (0, 0, th * 0.5), mats["sweater_main"], bevel=0.014, parent=rig_torso, collection=char_col)
    # Bottom ribbed sweater hem
    build_box("MC_Torso_Hem", (tw + 0.012, td + 0.012, 1.15 * U), (0, 0, 0.58 * U), mats["sweater_rib"], bevel=0.008, parent=rig_torso, collection=char_col)
    # Crisp white inner T-shirt crewneck collar peeking at top center
    build_box("MC_Collar_White", (3.6 * U, td + 0.014, 1.05 * U), (0, -0.002, th - 0.35 * U), mats["shirt_white"], bevel=0.006, parent=rig_torso, collection=char_col)
    build_box("MC_Collar_Rib",   (4.4 * U, td + 0.008, 0.55 * U), (0, -0.004, th - 0.95 * U), mats["sweater_rib"], bevel=0.005, parent=rig_torso, collection=char_col)
    # Minimal stylish chest patch/stripe accent on left chest (viewer's right +X)
    build_box("MC_Chest_Badge", (1.2 * U, 0.22 * U, 0.55 * U), (2.1 * U, -td * 0.5 - 0.004, th * 0.68), mats["sweater_acc"], bevel=0.004, parent=rig_torso, collection=char_col)

    # Clean neck block with extra vertical clearance so head tilts/nods NEVER clip the collar!
    build_box("MC_Neck", (2.8 * U, 2.8 * U, 1.45 * U), (0, 0, th + 0.52 * U), mats["skin_shade"], bevel=0.008, parent=rig_torso, collection=char_col)

    # ---------------- 2. HEAD (Iconic 8.4U cube + 3D Layered Stylized Hair Cap & Bangs!) ----------------
    rig_head = make_empty("Rig_Head", loc=(0.0, 0.0, th + 0.92 * U), parent=rig_torso, collection=char_col)

    hs = 8.4 * U  # crisp Minecraft-trailer chibi head cube!
    build_box("MC_Head_Core", (hs, hs, hs), (0, 0, hs * 0.5), mats["skin_main"], bevel=0.018, parent=rig_head, collection=char_col)

    # Subtle cute rosy blush rectangles flush on front cheeks
    fy = -hs * 0.5 - 0.003
    build_box("MC_Blush_R", (1.35 * U, 0.08 * U, 0.68 * U), (-2.65 * U, fy, 2.35 * U), mats["skin_blush"], bevel=0.003, parent=rig_head, collection=char_col)
    build_box("MC_Blush_L", (1.35 * U, 0.08 * U, 0.68 * U), ( 2.65 * U, fy, 2.35 * U), mats["skin_blush"], bevel=0.003, parent=rig_head, collection=char_col)

    # 3D Layered Hair Helmet (Mojang-trailer extruded hair slabs — clean, sharp, voluminous!)
    # Top main hair cap
    build_box("MC_Hair_Top",   (hs + 0.85*U, hs + 0.85*U, 2.35*U), (0, 0.08*U, hs - 0.35*U), mats["hair_dark"], bevel=0.016, parent=rig_head, collection=char_col)
    # Extra top hair tuft layer for playful volume
    build_box("MC_Hair_CrownL",(3.6*U, 5.8*U, 0.75*U), (-1.9*U, 0.2*U, hs + 0.92*U), mats["hair_dark"], bevel=0.012, parent=rig_head, collection=char_col)
    build_box("MC_Hair_CrownR",(3.8*U, 5.8*U, 0.75*U), ( 1.9*U, 0.2*U, hs + 0.92*U), mats["hair_accent"], bevel=0.012, parent=rig_head, collection=char_col)
    # Back hair slab wrapping cleanly down the back of head
    build_box("MC_Hair_Back",  (hs + 0.82*U, 1.85*U, 6.6*U), (0, hs*0.5 - 0.35*U, 4.5*U), mats["hair_dark"], bevel=0.014, parent=rig_head, collection=char_col)
    # Left & Right side hair slabs + sleek sideburns
    for sx, side in ((-1, "R"), (1, "L")):
        build_box(f"MC_Hair_Side_{side}", (0.85*U, 6.4*U, 5.6*U), (sx*(hs*0.5 + 0.16*U), 0.75*U, 5.2*U), mats["hair_dark"], bevel=0.012, parent=rig_head, collection=char_col)
        build_box(f"MC_Hair_Burn_{side}", (0.72*U, 1.5*U, 2.6*U), (sx*(hs*0.5 + 0.12*U), -2.4*U, 4.6*U), mats["hair_dark"], bevel=0.010, parent=rig_head, collection=char_col)

    # Signature Korean-style 3D chunky parted bangs (cohesive stepped curtain bangs with ONE clean parting gap!)
    bangs = [
        ("MC_Bang_1", 2.6*U, 0.92*U, 2.35*U, -3.25*U, -hs*0.5 - 0.16*U, 6.85*U, "hair_dark"),
        ("MC_Bang_2", 2.3*U, 1.00*U, 1.85*U, -1.30*U, -hs*0.5 - 0.20*U, 7.12*U, "hair_accent"),
        ("MC_Bang_3", 1.7*U, 0.96*U, 2.30*U,  0.22*U, -hs*0.5 - 0.18*U, 6.92*U, "hair_dark"),
        # ONE clean natural forehead parting gap at x = +1.30U!
        ("MC_Bang_4", 2.1*U, 1.00*U, 1.95*U,  2.42*U, -hs*0.5 - 0.20*U, 7.05*U, "hair_dark"),
        ("MC_Bang_5", 2.2*U, 0.92*U, 2.40*U,  3.68*U, -hs*0.5 - 0.16*U, 6.82*U, "hair_accent"),
    ]
    for bname, bw, bd, bh, bx, by, bz, bmat in bangs:
        build_box(bname, (bw, bd, bh), (bx, by, bz), mats[bmat], bevel=0.010, parent=rig_head, collection=char_col)

    # ---------------- 3. REAL 3D EXPRESSIVE MOJANG-TRAILER EYES & EYEBROWS ----------------
    eye_y = -hs * 0.5 - 0.008
    eye_z = 3.85 * U

    # Normal Eyes: crisp white sclera + glossy dark pupil + sparkling highlight + clean brows
    eyes_normal = make_empty("Eyes_Normal", loc=(0, 0, 0), parent=rig_head, collection=char_col)
    for sx, side in ((-1, "R"), (1, "L")):
        ex = sx * 2.15 * U
        # Outer white sclera block (classic Minecraft 2-pixel eye!)
        build_box(f"Eye_Sclera_{side}", (2.15*U, 0.22*U, 1.38*U), (ex, eye_y, eye_z), mats["eye_white"], bevel=0.004, parent=eyes_normal, collection=char_col)
        # Inner dark pupil slightly inward (classic cute Minecraft look!)
        px = ex - sx * 0.32 * U
        build_box(f"Eye_Pupil_{side}",  (1.22*U, 0.28*U, 1.32*U), (px, eye_y - 0.006, eye_z), mats["eye_pupil"], bevel=0.004, parent=eyes_normal, collection=char_col)
        # Crisp specular catchlight dot
        build_box(f"Eye_Glint_{side}",  (0.42*U, 0.12*U, 0.42*U), (px - 0.28*U, eye_y - 0.014, eye_z + 0.30*U), mats["eye_glint"], bevel=0.002, parent=eyes_normal, collection=char_col)
        # Expressive 3D eyebrow above eye
        build_box(f"Brow_Norm_{side}",  (2.25*U, 0.30*U, 0.46*U), (ex, eye_y - 0.012, eye_z + 1.25*U), mats["brow_dark"], bevel=0.005, parent=eyes_normal, collection=char_col)

    # Blink Eyes
    eyes_blink = make_empty("Eyes_Blink", loc=(0, 0, 0), parent=rig_head, collection=char_col)
    for sx, side in ((-1, "R"), (1, "L")):
        ex = sx * 2.15 * U
        build_box(f"Eye_Blink_{side}",  (2.15*U, 0.22*U, 0.30*U), (ex, eye_y, eye_z - 0.22*U), mats["eye_pupil"], bevel=0.003, parent=eyes_blink, collection=char_col)
        build_box(f"Brow_Blink_{side}", (2.25*U, 0.30*U, 0.46*U), (ex, eye_y - 0.012, eye_z + 1.05*U), mats["brow_dark"], bevel=0.005, parent=eyes_blink, collection=char_col)

    # Happy Squint Eyes (^ ^)
    eyes_happy = make_empty("Eyes_Happy", loc=(0, 0, 0), parent=rig_head, collection=char_col)
    for sx, side in ((-1, "R"), (1, "L")):
        ex = sx * 2.15 * U
        build_box(f"Eye_HapL_{side}",  (1.05*U, 0.24*U, 0.36*U), (ex - 0.42*U, eye_y, eye_z + 0.08*U), mats["eye_pupil"], bevel=0.004, rot=(0, -0.42, 0), parent=eyes_happy, collection=char_col)
        build_box(f"Eye_HapR_{side}",  (1.05*U, 0.24*U, 0.36*U), (ex + 0.42*U, eye_y, eye_z + 0.08*U), mats["eye_pupil"], bevel=0.004, rot=(0,  0.42, 0), parent=eyes_happy, collection=char_col)
        build_box(f"Brow_Hap_{side}",  (2.25*U, 0.30*U, 0.44*U), (ex, eye_y - 0.012, eye_z + 1.42*U), mats["brow_dark"], bevel=0.005, parent=eyes_happy, collection=char_col)

    # Serious / Confused Eyes (angled furrowed brows + half-lid!)
    eyes_serious = make_empty("Eyes_Serious", loc=(0, 0, 0), parent=rig_head, collection=char_col)
    for sx, side in ((-1, "R"), (1, "L")):
        ex = sx * 2.15 * U
        build_box(f"Eye_SerW_{side}",  (2.15*U, 0.22*U, 1.02*U), (ex, eye_y, eye_z - 0.12*U), mats["eye_white"], bevel=0.004, parent=eyes_serious, collection=char_col)
        px = ex - sx * 0.28 * U
        build_box(f"Eye_SerP_{side}",  (1.18*U, 0.28*U, 0.98*U), (px, eye_y - 0.006, eye_z - 0.12*U), mats["eye_pupil"], bevel=0.004, parent=eyes_serious, collection=char_col)
        build_box(f"Eye_SerG_{side}",  (0.36*U, 0.12*U, 0.36*U), (px - 0.24*U, eye_y - 0.014, eye_z + 0.10*U), mats["eye_glint"], bevel=0.002, parent=eyes_serious, collection=char_col)
        build_box(f"Brow_Ser_{side}",  (2.35*U, 0.34*U, 0.50*U), (ex, eye_y - 0.016, eye_z + 0.92*U), mats["brow_dark"], bevel=0.005, rot=(0, sx * 0.24, 0), parent=eyes_serious, collection=char_col)

    # ---------------- 4. REFINED FLUSH MOJANG-STYLE MOUTH (NO PROTRUDING BLOCK!) ----------------
    mz = 1.72 * U
    mouth_y = -hs * 0.5 - 0.002  # flush with face skin (zero awkward chin shadow!)
    m_closed = make_empty("Mouth_Closed", loc=(0, 0, 0), parent=rig_head, collection=char_col)
    build_box("M_Smile_Mid", (1.45*U, 0.06*U, 0.24*U), (0, mouth_y, mz), mats["mouth_smile"], bevel=0.002, parent=m_closed, collection=char_col)
    build_box("M_Smile_L",   (0.42*U, 0.06*U, 0.24*U), ( 0.80*U, mouth_y, mz + 0.14*U), mats["mouth_smile"], bevel=0.002, rot=(0, -0.35, 0), parent=m_closed, collection=char_col)
    build_box("M_Smile_R",   (0.42*U, 0.06*U, 0.24*U), (-0.80*U, mouth_y, mz + 0.14*U), mats["mouth_smile"], bevel=0.002, rot=(0,  0.35, 0), parent=m_closed, collection=char_col)

    m_half = make_empty("Mouth_Half", loc=(0, 0, 0), parent=rig_head, collection=char_col)
    build_box("M_Half_In",  (1.30*U, 0.06*U, 0.56*U), (0, mouth_y, mz), mats["mouth_dark"], bevel=0.003, parent=m_half, collection=char_col)
    build_box("M_Half_Tng", (0.95*U, 0.07*U, 0.18*U), (0, mouth_y - 0.001, mz - 0.14*U), mats["mouth_tongue"], bevel=0.002, parent=m_half, collection=char_col)

    # Compact, clean Mojang-trailer elastic viseme mouth (recessed feel + subtle upper teeth sliver!)
    m_open = make_empty("Mouth_Open", loc=(0, 0, 0), parent=rig_head, collection=char_col)
    build_box("M_Open_In",    (1.48*U, 0.06*U, 0.84*U), (0, mouth_y, mz), mats["mouth_dark"], bevel=0.004, parent=m_open, collection=char_col)
    build_box("M_Open_Teeth", (1.28*U, 0.07*U, 0.20*U), (0, mouth_y - 0.002, mz + 0.28*U), mats["eye_white"], bevel=0.002, parent=m_open, collection=char_col)
    build_box("M_Open_Tng",   (0.92*U, 0.07*U, 0.22*U), (0, mouth_y - 0.002, mz - 0.24*U), mats["mouth_smile"], bevel=0.003, parent=m_open, collection=char_col)

    m_flat = make_empty("Mouth_Flat", loc=(0, 0, 0), parent=rig_head, collection=char_col)
    build_box("M_Flat_Bar", (1.35*U, 0.06*U, 0.24*U), (0, mouth_y, mz + 0.04*U), mats["mouth_smile"], bevel=0.002, parent=m_flat, collection=char_col)

    # ---------------- 5. SEAMLESS BENDABLE MINECRAFT-TRAILER ARMS ----------------
    # Clean slim Alex proportions (2.95U x 2.95U) snug against torso (0.015U seam -> zero torso clip & zero shoulder gap!)
    def build_mc_arm(side_sign, suffix):
        aw = 2.95 * U
        sh = make_empty(f"Rig_Arm_{suffix}", loc=(side_sign * (tw * 0.5 + aw * 0.515), 0.0, th - 1.40 * U), parent=rig_torso, collection=char_col)
        # Upper arm sleeve (pivots cleanly around shoulder)
        build_box(f"MC_UpperArm_{suffix}", (aw, aw, 5.2 * U), (0, 0, -1.65 * U), mats["sweater_main"], bevel=0.014, parent=sh, collection=char_col)
        # Seamless elbow joint block
        el = make_empty(f"Rig_Forearm_{suffix}", loc=(0.0, 0.0, -4.15 * U), parent=sh, collection=char_col)
        build_box(f"MC_ElbowCap_{suffix}", (aw * 0.94, aw * 0.94, aw * 0.94), (0, 0, 0), mats["sweater_main"], bevel=0.020, segs=3, parent=el, collection=char_col)
        # Forearm sleeve + cuff
        build_box(f"MC_Forearm_{suffix}", (aw, aw, 3.5 * U), (0, 0, -1.80 * U), mats["sweater_main"], bevel=0.012, parent=el, collection=char_col)
        build_box(f"MC_Cuff_{suffix}",    (aw + 0.006, aw + 0.006, 0.82 * U), (0, 0, -3.45 * U), mats["sweater_rib"], bevel=0.008, parent=el, collection=char_col)

        # Clean Minecraft Hand block (slightly trimmer profile so fingers rest cleanly ON TOP of keys!)
        wr = make_empty(f"Rig_Hand_{suffix}", loc=(0.0, 0.0, -4.00 * U), parent=el, collection=char_col)

        # Hand Pose 1: Open / Standard sleek Minecraft hand block
        h_open = make_empty(f"Hand_{suffix}_Open", loc=(0, 0, 0), parent=wr, collection=char_col)
        build_box(f"MC_HandOpen_{suffix}", (aw * 0.88, aw * 0.82, 2.20 * U), (0, 0, -1.05 * U), mats["skin_main"], bevel=0.012, parent=h_open, collection=char_col)

        # Hand Pose 2: PointOne (sleek blocky fist + clear index finger!)
        h_p1 = make_empty(f"Hand_{suffix}_PointOne", loc=(0, 0, 0), parent=wr, collection=char_col)
        build_box(f"MC_HandP1_Palm_{suffix}", (aw * 0.90, aw * 0.88, 1.95 * U), (0, 0, -0.92 * U), mats["skin_main"], bevel=0.011, parent=h_p1, collection=char_col)
        build_box(f"MC_HandP1_Idx_{suffix}",  (0.95 * U, 0.95 * U, 2.25 * U), (-side_sign * 0.85 * U, -0.35 * U, -2.65 * U), mats["skin_main"], bevel=0.007, parent=h_p1, collection=char_col)

        # Hand Pose 3: PointTwo (peace / "2" sign)
        h_p2 = make_empty(f"Hand_{suffix}_PointTwo", loc=(0, 0, 0), parent=wr, collection=char_col)
        build_box(f"MC_HandP2_Palm_{suffix}", (aw * 0.90, aw * 0.88, 1.95 * U), (0, 0, -0.92 * U), mats["skin_main"], bevel=0.011, parent=h_p2, collection=char_col)
        build_box(f"MC_HandP2_F1_{suffix}",   (0.88 * U, 0.88 * U, 2.20 * U), (-side_sign * 0.85 * U, -0.35 * U, -2.60 * U), mats["skin_main"], bevel=0.006, rot=(0, -side_sign*0.14, 0), parent=h_p2, collection=char_col)
        build_box(f"MC_HandP2_F2_{suffix}",   (0.88 * U, 0.88 * U, 2.20 * U), ( side_sign * 0.45 * U, -0.35 * U, -2.60 * U), mats["skin_main"], bevel=0.006, rot=(0,  side_sign*0.14, 0), parent=h_p2, collection=char_col)

        # Hand Pose 4: ThumbsUp (fist + bold unmistakable raised thumb!)
        h_tu = make_empty(f"Hand_{suffix}_ThumbsUp", loc=(0, 0, 0), parent=wr, collection=char_col)
        build_box(f"MC_HandTU_Palm_{suffix}", (aw * 0.92, aw * 0.92, 2.05 * U), (0, 0, -0.95 * U), mats["skin_main"], bevel=0.011, parent=h_tu, collection=char_col)
        build_box(f"MC_HandTU_Thm_{suffix}",  (1.05 * U, 1.05 * U, 1.95 * U), (-side_sign * 1.45 * U, -0.25 * U, -1.65 * U), mats["skin_main"], bevel=0.007, rot=(0, -side_sign*0.45, 0), parent=h_tu, collection=char_col)

    build_mc_arm(1, "L")
    build_mc_arm(-1, "R")

    # ---------------- 6. SEATED BLOCK LEGS & SNEAKERS ----------------
    for sx, side in ((-1, "R"), (1, "L")):
        lx = sx * 2.05 * U
        # Thigh forward (-Y)
        build_box(f"MC_Thigh_{side}", (3.65*U, 6.2*U, 3.6*U), (lx, -2.0*U, -1.4*U), mats["pants_dark"], bevel=0.012, parent=rig_root, collection=char_col)
        # Shin down (-Z)
        build_box(f"MC_Shin_{side}",  (3.6*U, 3.6*U, 5.4*U),  (lx, -3.9*U, -4.6*U), mats["pants_dark"], bevel=0.012, parent=rig_root, collection=char_col)
        # Crisp white sneaker with cobalt-blue sole & accent
        build_box(f"MC_ShoeTop_{side}",  (3.75*U, 5.4*U, 1.55*U), (lx, -4.75*U, -7.25*U), mats["shoe_white"], bevel=0.010, parent=rig_root, collection=char_col)
        build_box(f"MC_ShoeSole_{side}", (3.85*U, 5.5*U, 0.58*U), (lx, -4.75*U, -8.15*U), mats["shoe_blue"],  bevel=0.006, parent=rig_root, collection=char_col)
        build_box(f"MC_ShoeAcc_{side}",  (3.82*U, 1.4*U, 0.52*U), (lx, -5.65*U, -7.15*U), mats["shoe_blue"],  bevel=0.005, parent=rig_root, collection=char_col)

    # Default hidden alternates
    for name in ("Eyes_Blink", "Eyes_Happy", "Eyes_Serious",
                 "Mouth_Half", "Mouth_Open", "Mouth_Flat",
                 "Hand_L_PointOne", "Hand_L_PointTwo", "Hand_L_ThumbsUp",
                 "Hand_R_PointOne", "Hand_R_PointTwo", "Hand_R_ThumbsUp"):
        bpy.data.objects[name].scale = (0.0001, 0.0001, 0.0001)

    return rig_root


def build_studio_set(mats, studio_col):
    # Wide buttery studio cyclorama
    bm = bmesh.new()
    width = 16.0
    pts = [(-5.0, 0.0), (1.3, 0.0)]
    r = 1.6
    for i in range(1, 17):
        ang = (math.pi / 2.0) * (i / 16.0)
        pts.append((1.3 + math.sin(ang) * r, r - math.cos(ang) * r))
    pts.append((1.3 + r, 8.0))
    prev_pair = None
    for (py, pz) in pts:
        v1 = bm.verts.new((-width / 2, py, pz))
        v2 = bm.verts.new((width / 2, py, pz))
        if prev_pair is not None:
            bm.faces.new((prev_pair[0], prev_pair[1], v2, v1))
        prev_pair = (v1, v2)
    mesh = bpy.data.meshes.new("Studio_Backdrop_Mesh")
    bm.to_mesh(mesh)
    bm.free()
    mesh.materials.append(mats["backdrop"])
    for p in mesh.polygons:
        p.use_smooth = True
    cyc = bpy.data.objects.new("Studio_Backdrop", mesh)
    cyc.visible_shadow = False
    studio_col.objects.link(cyc)

    # Desk
    desk_z = 0.72
    desk_y = -0.34
    build_box("Desk_Top", (2.65, 0.94, 0.055), (0.0, desk_y, desk_z), mats["desk_top"], bevel=0.012, collection=studio_col)
    for lx in (-1.20, 1.20):
        for ly in (desk_y - 0.36, desk_y + 0.36):
            build_box(f"Desk_Leg_{lx:.1f}_{ly:.1f}", (0.055, 0.055, desk_z - 0.02), (lx, ly, (desk_z - 0.02) / 2), mats["desk_edge"], bevel=0.008, collection=studio_col)

    # Ergonomic Chair (raised to match higher seated Rig_Root + pushed slightly back for zero torso/arm clip!)
    build_box("Chair_Seat", (0.64, 0.58, 0.075), (0.0, 0.25, 0.45), mats["chair_body"], bevel=0.022, collection=studio_col)
    build_box("Chair_Back", (0.56, 0.08, 0.76), (0.0, 0.55, 0.87), mats["chair_body"], bevel=0.028, rot=(-0.08, 0, 0), collection=studio_col)
    build_cylinder("Chair_Post", 0.035, 0.36, (0.0, 0.25, 0.23), mats["chair_dark"], collection=studio_col)
    for k in range(5):
        ang = k * (2 * math.pi / 5)
        build_box(f"Chair_Foot_{k}", (0.34, 0.04, 0.03), (math.cos(ang)*0.17, 0.25 + math.sin(ang)*0.17, 0.05), mats["chair_dark"], bevel=0.006, rot=(0, 0, ang), collection=studio_col)

    # ---------------- REAL SOFTWARE UI MONITOR TEXTURES ----------------
    tex_dir = str(BLENDER_DIR / "textures")
    mat_gh_ui  = make_image_screen_mat("Mat_Screen_GitHub", os.path.join(tex_dir, "mon_github_ui.png"), emission_strength=1.55)
    mat_ide_ui = make_image_screen_mat("Mat_Screen_IDE",    os.path.join(tex_dir, "mon_vscode_ai.png"), emission_strength=1.55)

    # Left Monitor (for 3/4 wide view — displays real AI Agent / VS Code SKILL.md interface!)
    mon_root = make_empty("Desk_Monitor_Left", loc=(-1.04, -0.34, desk_z + 0.028), collection=studio_col)
    mon_root.rotation_euler = (0.0, 0.0, -0.45)
    build_box("Mon_Base",  (0.24, 0.18, 0.016), (0, 0, 0.008), mats["mon_frame"], bevel=0.005, parent=mon_root, collection=studio_col)
    build_box("Mon_Stand", (0.065, 0.04, 0.23), (0, 0.04, 0.125), mats["mon_frame"], bevel=0.005, parent=mon_root, collection=studio_col)
    build_box("Mon_Body",  (0.68, 0.038, 0.44), (0, 0.015, 0.38), mats["mon_frame"], bevel=0.010, parent=mon_root, collection=studio_col)
    # Screen facing character (+Y -> rotate Z by pi)
    build_uv_screen_quad("Mon_Screen_IDE", 0.63, 0.39, (0, 0.036, 0.38), (0, 0, math.pi), mat_ide_ui, parent=mon_root, collection=studio_col)
    build_box("Mon_BackDiamond", (0.075, 0.008, 0.075), (0, -0.005, 0.39), mats["mon_white"], bevel=0.005, rot=(0, math.radians(45), 0), parent=mon_root, collection=studio_col)
    build_box("Mon_BackInner",   (0.035, 0.010, 0.035), (0, -0.007, 0.39), mats["led_cyan"],  bevel=0.003, rot=(0, math.radians(45), 0), parent=mon_root, collection=studio_col)

    # Right Hero Monitor (clearly visible behind character's left shoulder in front shot — REAL GITHUB DARK UI!)
    mon2 = make_empty("Desk_Monitor_Right", loc=(0.82, 0.02, desk_z + 0.028), collection=studio_col)
    mon2.rotation_euler = (0.0, 0.0, 0.24)
    build_box("Mon2_Base",   (0.24, 0.18, 0.016), (0, 0, 0.008), mats["mon_frame"], bevel=0.004, parent=mon2, collection=studio_col)
    build_box("Mon2_Stand",  (0.065, 0.04, 0.24), (0, 0.04, 0.13), mats["mon_frame"], bevel=0.005, parent=mon2, collection=studio_col)
    build_box("Mon2_Body",   (0.74, 0.038, 0.46), (0, 0.01, 0.40), mats["mon_frame"], bevel=0.010, parent=mon2, collection=studio_col)
    build_uv_screen_quad("Mon2_Screen_GitHub", 0.69, 0.41, (0, -0.012, 0.40), (0, 0, 0), mat_gh_ui, parent=mon2, collection=studio_col)
    # Sleek top monitor lightbar
    build_box("Mon2_Lightbar", (0.42, 0.035, 0.024), (0, -0.02, 0.64), mats["mon_frame"], bevel=0.005, parent=mon2, collection=studio_col)
    build_box("Mon2_LightbarGlow", (0.38, 0.018, 0.008), (0, -0.022, 0.625), mats["led_warm"], bevel=0.002, parent=mon2, collection=studio_col)

    # Desk rear cyan bias LED strip
    build_box("Desk_RearLED", (2.30, 0.016, 0.016), (0.0, desk_y + 0.47, desk_z), mats["led_cyan"], bevel=0.003, collection=studio_col)

    # Desk mat, mechanical keyboard & mouse (positioned cleanly under hovering hands with ZERO clipping!)
    build_box("Desk_Mat", (1.06, 0.44, 0.006), (0.02, -0.24, desk_z + 0.031), mats["pad_dark"], bevel=0.003, collection=studio_col)
    kb_root = make_empty("Desk_Keyboard", loc=(0.02, -0.26, desk_z + 0.036), collection=studio_col)
    build_box("KB_Case", (0.50, 0.19, 0.026), (0, 0, 0.013), mats["kb_frame"], bevel=0.006, parent=kb_root, collection=studio_col)
    for r in range(4):
        for c in range(12):
            if r == 3 and 3 <= c <= 8:
                continue
            kx = -0.215 + c * 0.039
            ky = 0.056 - r * 0.038
            km = "kb_accent" if (r == 0 and c == 0) else ("kb_cyan" if (r == 2 and c == 11) else "kb_key")
            build_box(f"KB_Key_{r}_{c}", (0.031, 0.029, 0.016), (kx, ky, 0.030), mats[km], bevel=0.003, parent=kb_root, collection=studio_col)
    build_box("KB_Space", (0.22, 0.029, 0.016), (0.0, -0.058, 0.030), mats["kb_accent"], bevel=0.003, parent=kb_root, collection=studio_col)
    build_box("Desk_Mouse", (0.082, 0.125, 0.034), (-0.38, -0.23, desk_z + 0.050), mats["kb_frame"], bevel=0.015, collection=studio_col)
    build_box("Desk_MouseWheel", (0.014, 0.030, 0.011), (-0.38, -0.26, desk_z + 0.066), mats["kb_cyan"], bevel=0.003, collection=studio_col)

    # Cozy Foreground Desk Props: Ceramic Coffee Mug + Sleek Studio Condenser Mic!
    mug_root = make_empty("Prop_CoffeeMug", loc=(0.64, -0.44, desk_z + 0.028), collection=studio_col)
    build_cylinder("Mug_Coaster", 0.062, 0.010, (0, 0, 0.005), mats["wood_warm"], segs=20, parent=mug_root, collection=studio_col)
    build_cylinder("Mug_Body",    0.048, 0.105, (0, 0, 0.062), mats["mug_coral"], segs=20, parent=mug_root, collection=studio_col)
    build_box("Mug_Handle", (0.038, 0.018, 0.058), (0.052, 0, 0.064), mats["mug_coral"], bevel=0.006, parent=mug_root, collection=studio_col)

    mic_root = make_empty("Prop_DeskMic", loc=(-0.58, -0.48, desk_z + 0.028), collection=studio_col)
    build_cylinder("Mic_Base",  0.065, 0.018, (0, 0, 0.009), mats["desk_edge"], segs=20, parent=mic_root, collection=studio_col)
    build_cylinder("Mic_Stand", 0.012, 0.12,  (0, 0, 0.075), mats["desk_edge"], segs=12, parent=mic_root, collection=studio_col)
    build_cylinder("Mic_Body",  0.034, 0.13,  (0, 0, 0.185), mats["mon_frame"], segs=20, rot=(0.24, 0, -0.25), parent=mic_root, collection=studio_col)
    build_cylinder("Mic_Ring",  0.036, 0.012, (0, 0.006, 0.155), mats["led_cyan"], segs=20, rot=(0.24, 0, -0.25), parent=mic_root, collection=studio_col)

    # ---------------- RICH TECH-CREATOR STUDIO BACK WALL ELEMENTS ----------------
    wall_y = 2.62
    # Warm Oak Acoustic Slat Panels flanking left & right of studio wall!
    for side_x in (-1.35, 1.35):
        for s_i in range(6):
            sx = side_x + (s_i - 2.5) * 0.115
            build_box(f"Wall_Slat_{side_x:.1f}_{s_i}", (0.062, 0.045, 3.2), (sx, wall_y, 1.6), mats["wood_slat"], bevel=0.006, collection=studio_col)

    # Left Floating Wall Shelf (upper-left background — visible cleanly in front & 3/4 cameras!)
    sh_l = make_empty("Shelf_Left", loc=(-0.92, wall_y - 0.14, 1.98), collection=studio_col)
    build_box("ShelfL_Board", (0.96, 0.26, 0.042), (0, 0, 0), mats["wood_warm"], bevel=0.008, parent=sh_l, collection=studio_col)
    build_box("ShelfL_LED",   (0.86, 0.020, 0.014), (0, 0.04, -0.025), mats["led_warm"], bevel=0.003, parent=sh_l, collection=studio_col)
    # Stylized books + glowing cube lamp on left shelf
    build_box("BookL_1", (0.065, 0.17, 0.24), (-0.34, 0, 0.14), mats["book_blue"],  bevel=0.006, parent=sh_l, collection=studio_col)
    build_box("BookL_2", (0.058, 0.16, 0.21), (-0.27, 0, 0.125), mats["book_amber"], bevel=0.006, parent=sh_l, collection=studio_col)
    build_box("BookL_3", (0.062, 0.17, 0.23), (-0.17, 0, 0.135), mats["mug_coral"],  bevel=0.006, rot=(0, 0.18, 0), parent=sh_l, collection=studio_col)
    # Glowing mini cube desk lamp
    build_box("CubeLamp_Base", (0.14, 0.14, 0.03), (0.18, 0, 0.036), mats["mon_frame"], bevel=0.005, parent=sh_l, collection=studio_col)
    build_box("CubeLamp_Glow", (0.12, 0.12, 0.12), (0.18, 0, 0.112), mats["led_warm"],  bevel=0.010, parent=sh_l, collection=studio_col)
    # Mini succulent pot on shelf
    build_box("ShelfL_Pot",   (0.11, 0.11, 0.10), (0.37, 0, 0.072), mats["pot_cream"],   bevel=0.008, parent=sh_l, collection=studio_col)
    build_box("ShelfL_Plant", (0.12, 0.12, 0.11), (0.37, 0, 0.172), mats["plant_green"], bevel=0.008, parent=sh_l, collection=studio_col)

    # Right Floating Wall Shelf (upper-right background!)
    sh_r = make_empty("Shelf_Right", loc=(0.98, wall_y - 0.14, 1.84), collection=studio_col)
    build_box("ShelfR_Board", (0.86, 0.24, 0.042), (0, 0, 0), mats["wood_warm"], bevel=0.008, parent=sh_r, collection=studio_col)
    build_box("ShelfR_LED",   (0.76, 0.020, 0.014), (0, 0.04, -0.025), mats["led_cyan"], bevel=0.003, parent=sh_r, collection=studio_col)
    build_box("BookR_1", (0.22, 0.17, 0.055), (-0.22, 0, 0.050), mats["book_teal"],  bevel=0.005, parent=sh_r, collection=studio_col)
    build_box("BookR_2", (0.20, 0.16, 0.050), (-0.22, 0, 0.105), mats["book_blue"],  bevel=0.005, rot=(0, 0, 0.12), parent=sh_r, collection=studio_col)
    build_box("Trophy_Cube", (0.13, 0.13, 0.13), (0.16, 0, 0.095), mats["mon_purple"], bevel=0.010, rot=(0.2, 0.3, 0.4), parent=sh_r, collection=studio_col)

    # Geometric Minimalist LED Accent Bars on Center-Back Wall (framed cleanly behind character's silhouette!)
    build_box("Wall_LED_Bar1", (0.68, 0.024, 0.036), (-0.15, wall_y - 0.01, 2.38), mats["led_cyan"],   bevel=0.006, parent=None, collection=studio_col)
    build_box("Wall_LED_Bar2", (0.42, 0.024, 0.036), ( 0.38, wall_y - 0.01, 2.24), mats["mon_purple"], bevel=0.006, parent=None, collection=studio_col)

    # Blocky Potted Plant (floor left)
    plant_root = make_empty("Prop_Plant", loc=(-1.12, 0.42, 0.0), collection=studio_col)
    build_box("Plant_Stand", (0.34, 0.34, 0.42), (0, 0, 0.21), mats["wood_warm"], bevel=0.012, parent=plant_root, collection=studio_col)
    build_box("Plant_Pot",   (0.24, 0.24, 0.22), (0, 0, 0.53), mats["pot_cream"], bevel=0.014, parent=plant_root, collection=studio_col)
    build_box("Plant_Bush1", (0.28, 0.28, 0.22), (0, 0, 0.74), mats["plant_green"], bevel=0.012, parent=plant_root, collection=studio_col)
    build_box("Plant_Bush2", (0.18, 0.18, 0.16), (0.04, -0.03, 0.90), mats["plant_dark"], bevel=0.010, parent=plant_root, collection=studio_col)

    # Cozy Warm Tripod Floor Lamp (back-left)
    lamp_root = make_empty("Prop_Lamp", loc=(-1.38, 0.88, 0.0), collection=studio_col)
    for k in range(3):
        ang = k * (2 * math.pi / 3) + 0.3
        build_cylinder(f"Lamp_Leg_{k}", 0.016, 1.44,
                       (math.cos(ang)*0.12, math.sin(ang)*0.12, 0.70), mats["wood_warm"], segs=12,
                       rot=(math.sin(ang)*0.14, -math.cos(ang)*0.14, 0), parent=lamp_root, collection=studio_col)
    build_cylinder("Lamp_Shade", 0.21, 0.32, (0, 0, 1.54), mats["lamp_shade"], segs=24, parent=lamp_root, collection=studio_col)


def setup_lighting_and_render(scene):
    scene.render.engine = 'CYCLES'
    scene.cycles.device = 'GPU'
    # Enable OptiX or CUDA GPU backend cleanly
    prefs = bpy.context.preferences.addons.get('cycles')
    if prefs:
        cprefs = prefs.preferences
        for dev_type in ('OPTIX', 'CUDA', 'HIP', 'ONEAPI', 'METAL'):
            try:
                cprefs.compute_device_type = dev_type
                cprefs.get_devices()
                gpus = [d for d in cprefs.devices if d.type == dev_type]
                if gpus:
                    for d in cprefs.devices:
                        d.use = (d.type == dev_type)
                    print(f"[CYCLES] Activated GPU backend: {dev_type} ({len(gpus)} device(s))", flush=True)
                    break
            except Exception:
                continue

    scene.cycles.samples = 40
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_threshold = 0.03
    scene.cycles.use_denoising = True
    try:
        scene.cycles.denoiser = 'OPENIMAGEDENOISE'
        scene.cycles.denoising_input_passes = 'RGB_ALBEDO_NORMAL'
    except TypeError:
        pass
    scene.cycles.max_bounces = 6
    scene.cycles.diffuse_bounces = 3
    scene.cycles.glossy_bounces = 2
    scene.cycles.transmission_bounces = 2
    scene.cycles.transparent_max_bounces = 4
    scene.cycles.caustics_reflective = False
    scene.cycles.caustics_refractive = False

    scene.render.resolution_x = 1080
    scene.render.resolution_y = 1440
    scene.render.resolution_percentage = 100
    scene.render.fps = 30
    scene.render.image_settings.file_format = 'PNG'
    scene.render.image_settings.color_mode = 'RGBA'

    # Punchy cinematic contrast
    scene.view_settings.view_transform = 'AgX'
    for look_name in ('AgX - Medium High Contrast', 'AgX - High Contrast', 'AgX - Punchy', 'AgX - Base Contrast'):
        try:
            scene.view_settings.look = look_name
            break
        except TypeError:
            continue
    scene.view_settings.exposure = 0.08

    world = bpy.data.worlds.new("Studio_World")
    scene.world = world
    world.use_nodes = True
    bg = next(n for n in world.node_tree.nodes if n.type == "BACKGROUND")
    bg.inputs["Color"].default_value = hex_rgba("#2B285C")
    bg.inputs["Strength"].default_value = 0.22

    lights_col = bpy.data.collections.new("Lights")
    scene.collection.children.link(lights_col)

    def add_area_light(name, loc, target, energy, size, color_hex, cast_shadow=True):
        ldata = bpy.data.lights.new(name=name, type='AREA')
        ldata.energy = energy
        ldata.size = size
        ldata.color = hex_rgba(color_hex)[:3]
        ldata.use_shadow = cast_shadow
        lobj = bpy.data.objects.new(name, ldata)
        lobj.location = loc
        direction = Vector(target) - Vector(loc)
        lobj.rotation_euler = direction.to_track_quat('-Z', 'Y').to_euler()
        lights_col.objects.link(lobj)
        return lobj

    def add_point_light(name, loc, energy, radius, color_hex):
        ldata = bpy.data.lights.new(name=name, type='POINT')
        ldata.energy = energy
        ldata.shadow_soft_size = radius
        ldata.color = hex_rgba(color_hex)[:3]
        lobj = bpy.data.objects.new(name, ldata)
        lobj.location = loc
        lights_col.objects.link(lobj)
        return lobj

    # CINEMATIC WARM-KEY + ELECTRIC-CYAN-RIM + WARM-AMBER PRACTICAL STUDIO RIG!
    # 1. Warm Golden-Peach Key Softbox (sculpting face & sweater from front-left-high)
    add_area_light("Light_Key",      loc=(-1.9, -2.6, 2.5), target=(0.0, 0.1, 1.15), energy=360, size=1.5, color_hex="#FFE8CC", cast_shadow=True)
    # 2. Controlled Cool Shadow Fill (keeps rich cinematic contrast, never flat!)
    add_area_light("Light_Fill",     loc=( 2.6, -2.0, 1.9), target=(0.0, 0.1, 1.10), energy=82,  size=2.4, color_hex="#9CC0FF", cast_shadow=False)
    # 3. Punchy Electric Cyan Rim Backlight (carves crisp glowing halo on black hair & shoulders!)
    add_area_light("Light_Rim_Cyan", loc=( 1.3,  1.4, 2.5), target=(0.0, 0.2, 1.25), energy=340, size=1.2, color_hex="#5FD0FF", cast_shadow=True)
    # 4. Warm Amber Rim / Floor Lamp Practical Bounce (paints warm-to-cool gradient across back-left wall!)
    add_point_light("Light_LampWarm", loc=(-1.32, 0.92, 1.56), energy=155, radius=0.28, color_hex="#FF9B44")
    # 5. Subtle Cool Violet-Cyan Wall Wash behind desk
    add_area_light("Light_WallWash", loc=( 0.5,  1.2, 2.4), target=(0.6, 2.6, 1.7), energy=140, size=1.6, color_hex="#7C6CFF", cast_shadow=False)


def setup_cameras(scene):
    cam_col = bpy.data.collections.new("Cameras")
    scene.collection.children.link(cam_col)

    def add_cam(name, loc, target, lens=52.0, dof_dist=None, fstop=3.2):
        cdata = bpy.data.cameras.new(name)
        cdata.lens = lens
        cdata.sensor_width = 36.0
        if dof_dist is not None:
            cdata.dof.use_dof = True
            cdata.dof.focus_distance = dof_dist
            cdata.dof.aperture_fstop = fstop
        cobj = bpy.data.objects.new(name, cdata)
        cobj.location = loc
        direction = Vector(target) - Vector(loc)
        cobj.rotation_euler = direction.to_track_quat('-Z', 'Y').to_euler()
        cam_col.objects.link(cobj)
        return cobj

    c_front = add_cam("cam_front_desk",  loc=( 0.06, -2.90, 1.50), target=( 0.06, 0.18, 1.36), lens=50.0, dof_dist=3.06, fstop=3.4)
    c_wide  = add_cam("cam_wide_34",     loc=(-1.32, -3.15, 1.58), target=(-0.22, -0.05, 1.00), lens=44.0, dof_dist=3.32, fstop=4.2)
    c_close = add_cam("cam_closeup",     loc=( 0.0,  -2.02, 1.40), target=( 0.0,  0.22, 1.35), lens=58.0, dof_dist=2.22, fstop=3.0)
    c_alpha = add_cam("cam_front_alpha", loc=( 0.0,  -2.25, 1.24), target=( 0.0,  0.22, 1.16), lens=54.0, dof_dist=2.45, fstop=5.6)

    scene.camera = c_front
    return c_front, c_wide, c_close, c_alpha


def main():
    clear_scene()
    scene = bpy.context.scene
    mats = create_materials()

    char_col = bpy.data.collections.new("Character")
    studio_col = bpy.data.collections.new("Studio_Set")
    scene.collection.children.link(char_col)
    scene.collection.children.link(studio_col)

    build_mc_character(mats, char_col)
    build_studio_set(mats, studio_col)
    setup_lighting_and_render(scene)
    c_front, c_wide, c_close, c_alpha = setup_cameras(scene)

    # Save master .blend
    bpy.ops.wm.save_as_mainfile(filepath=OUT_BLEND)

    # Render a quick 4-pose comparison sheet in Cycles GPU
    scene.render.resolution_x = 540
    scene.render.resolution_y = 720
    scene.cycles.samples = 36

    def show_only(group, active):
        for n in group:
            bpy.data.objects[n].scale = (1, 1, 1) if n == active else (0.0001, 0.0001, 0.0001)

    poses = [
        ("mc_01_point_one.png", c_front, False,
         (0, 0, -3), (-3, 4, -5),
         (-38, 12, 8), (-44, -8, -10),
         (-64, -22, -12), (-102, 12, 14),
         "Eyes_Normal", "Mouth_Half", "Hand_L_Open", "Hand_R_PointOne"),
        ("mc_02_typing_34.png", c_wide, False,
         (-8, 0, 0), (-10, 3, -8),
         (-48, 6, 12), (-46, -4, -14),
         (-48, -6, -12), (-42, 4, 14),
         "Eyes_Normal", "Mouth_Closed", "Hand_L_Open", "Hand_R_Open"),
        ("mc_03_nocross_close.png", c_close, False,
         (3, 0, 0), (-2, 4, 10),
         (-66, 16, -28), (-88, -32, -38),
         (-60, -16, 28), (-88, 32, 38),
         "Eyes_Serious", "Mouth_Flat", "Hand_L_Open", "Hand_R_Open"),
        ("mc_04_happy_wave.png", c_front, False,
         (-2, 0, -3), (-2, 7, -4),
         (-34, 14, 8), (-42, -8, -8),
         (-72, -34, -16), (-98, 22, 18),
         "Eyes_Happy", "Mouth_Open", "Hand_L_Open", "Hand_R_Open"),
    ]

    for fname, cam, hide_s, torso, head, al, fl, ar, fr, eye, mth, hl, hr in poses:
        scene.camera = cam
        studio_col.hide_render = hide_s
        scene.render.film_transparent = hide_s
        bpy.data.objects["Rig_Torso"].rotation_euler = tuple(math.radians(a) for a in torso)
        bpy.data.objects["Rig_Head"].rotation_euler  = tuple(math.radians(a) for a in head)
        bpy.data.objects["Rig_Arm_L"].rotation_euler = tuple(math.radians(a) for a in al)
        bpy.data.objects["Rig_Forearm_L"].rotation_euler = tuple(math.radians(a) for a in fl)
        bpy.data.objects["Rig_Arm_R"].rotation_euler = tuple(math.radians(a) for a in ar)
        bpy.data.objects["Rig_Forearm_R"].rotation_euler = tuple(math.radians(a) for a in fr)
        show_only(["Eyes_Normal", "Eyes_Blink", "Eyes_Happy", "Eyes_Serious"], eye)
        show_only(["Mouth_Closed", "Mouth_Half", "Mouth_Open", "Mouth_Flat"], mth)
        show_only(["Hand_L_Open", "Hand_L_PointOne", "Hand_L_PointTwo", "Hand_L_ThumbsUp"], hl)
        show_only(["Hand_R_Open", "Hand_R_PointOne", "Hand_R_PointTwo", "Hand_R_ThumbsUp"], hr)
        scene.render.filepath = os.path.join(PREVIEW_DIR, fname)
        bpy.ops.render.render(write_still=True)

    # Restore clean pose & save
    scene.camera = c_front
    studio_col.hide_render = False
    scene.render.film_transparent = False
    scene.render.resolution_x = 1080
    scene.render.resolution_y = 1440
    bpy.ops.wm.save_as_mainfile(filepath=OUT_BLEND)
    print("MC_PREVIEW_DONE")


if __name__ == "__main__":
    main()
