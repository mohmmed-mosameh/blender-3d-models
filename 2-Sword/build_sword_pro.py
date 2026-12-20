"""
========================================================================
النشاط الثاني - تصميم ثلاثي الأبعاد (عملي)
سيف احترافي على منصة عرض - Blender Python (bpy)
========================================================================
مكوّنات المشهد:
  - النصل (Blade): مقطع عرضي بميزاب (Fuller) وحدّين حادّين، بأوجه واضحة
  - الحارس (Guard): قوس ذهبي منحني بأطراف كروية مزخرفة
  - الجوهرة (Gem): ياقوتة مفصّصة بخامة شفافة
  - المقبض (Grip): جلد داكن ملفوف بسلك ذهبي حلزوني
  - المقبضة (Pommel): شكل ذهبي مفصّص بجوهرة سفلية
  - المنصة (Pedestal): رخام داكن بثلاث درجات وحواف ذهبية
  - البيئة: غرفة خشبية داكنة + إضاءة درامية ثلاثية
========================================================================
"""

import bpy
import bmesh
import math
import os

OUT_DIR = r"C:\Users\moh\Desktop\ثلاثي الابعاد\تصميم ثلاثي الابعاد2"
BLEND_PATH = os.path.join(OUT_DIR, "Sword_Final.blend")
PNG_PATH = os.path.join(OUT_DIR, "Sword_Final.png")

TAU = math.pi * 2.0


# ========================================================================
# 1) تهيئة المشهد
# ========================================================================
def clear_scene():
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.object.delete(use_global=False)
    for block in (bpy.data.meshes, bpy.data.materials, bpy.data.curves):
        for item in list(block):
            if item.users == 0:
                block.remove(item)


clear_scene()


# ========================================================================
# 2) أدوات بناء الخامات (Materials)
# ========================================================================
def _set(bsdf, key, value):
    """ضبط مدخل في Principled BSDF فقط إذا كان موجودًا في هذا الإصدار"""
    if key in bsdf.inputs:
        bsdf.inputs[key].default_value = value


def new_material(name, base_color, roughness=0.5, metallic=0.0,
                 transmission=0.0, ior=1.45, coat=0.0,
                 emission=None, emission_strength=0.0):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = next(n for n in mat.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    _set(bsdf, "Base Color", base_color)
    _set(bsdf, "Roughness", roughness)
    _set(bsdf, "Metallic", metallic)
    _set(bsdf, "IOR", ior)
    _set(bsdf, "Coat Weight", coat)
    if emission is not None:
        _set(bsdf, "Emission Color", emission)
        _set(bsdf, "Emission Strength", emission_strength)
    if "Transmission Weight" in bsdf.inputs:
        _set(bsdf, "Transmission Weight", transmission)
    else:
        _set(bsdf, "Transmission", transmission)
    return mat


def new_textured_material(name, color_a, color_b, roughness=0.5, metallic=0.0,
                          noise_scale=8.0, bump_strength=0.12, detail=6.0,
                          stretch=(1.0, 1.0, 1.0)):
    """خامة بتدرّج لوني عشوائي + نتوءات سطحية (Procedural)"""
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nodes, links = nt.nodes, nt.links
    for n in list(nodes):
        if n.type != 'OUTPUT_MATERIAL':
            nodes.remove(n)

    out = next(n for n in nodes if n.type == 'OUTPUT_MATERIAL')
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    coord = nodes.new("ShaderNodeTexCoord")
    mapping = nodes.new("ShaderNodeMapping")
    noise = nodes.new("ShaderNodeTexNoise")
    ramp = nodes.new("ShaderNodeValToRGB")
    bump = nodes.new("ShaderNodeBump")

    mapping.inputs['Scale'].default_value = stretch
    noise.inputs['Scale'].default_value = noise_scale
    noise.inputs['Detail'].default_value = detail
    ramp.color_ramp.elements[0].position = 0.36
    ramp.color_ramp.elements[0].color = color_a
    ramp.color_ramp.elements[1].position = 0.64
    ramp.color_ramp.elements[1].color = color_b
    bump.inputs['Strength'].default_value = bump_strength

    links.new(coord.outputs['Object'], mapping.inputs['Vector'])
    links.new(mapping.outputs['Vector'], noise.inputs['Vector'])
    links.new(noise.outputs['Fac'], ramp.inputs['Fac'])
    links.new(ramp.outputs['Color'], bsdf.inputs['Base Color'])
    links.new(noise.outputs['Fac'], bump.inputs['Height'])
    links.new(bump.outputs['Normal'], bsdf.inputs['Normal'])
    _set(bsdf, "Roughness", roughness)
    _set(bsdf, "Metallic", metallic)
    links.new(bsdf.outputs['BSDF'], out.inputs['Surface'])
    return mat


def new_plank_material(name, color_light, color_dark, mortar, scale=4.0,
                       roughness=0.55, stretch=(1.0, 1.0, 1.0), offset=0.35):
    """خامة ألواح خشبية (Wood Planks) مع تعرّق وشقوق"""
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nodes, links = nt.nodes, nt.links
    for n in list(nodes):
        if n.type != 'OUTPUT_MATERIAL':
            nodes.remove(n)

    out = next(n for n in nodes if n.type == 'OUTPUT_MATERIAL')
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    coord = nodes.new("ShaderNodeTexCoord")
    mapping = nodes.new("ShaderNodeMapping")
    brick = nodes.new("ShaderNodeTexBrick")
    grain = nodes.new("ShaderNodeTexNoise")
    grain_map = nodes.new("ShaderNodeMapping")
    mix = nodes.new("ShaderNodeMixRGB")
    bump = nodes.new("ShaderNodeBump")

    mapping.inputs['Scale'].default_value = stretch
    brick.inputs['Scale'].default_value = scale
    brick.inputs['Mortar Size'].default_value = 0.004
    brick.inputs['Color1'].default_value = color_light
    brick.inputs['Color2'].default_value = color_dark
    brick.inputs['Mortar'].default_value = mortar
    brick.offset = offset

    grain_map.inputs['Scale'].default_value = (30.0, 2.0, 1.0)
    grain.inputs['Scale'].default_value = 9.0
    grain.inputs['Detail'].default_value = 7.0

    mix.blend_type = 'MULTIPLY'
    mix.inputs['Fac'].default_value = 0.35
    bump.inputs['Strength'].default_value = 0.18

    links.new(coord.outputs['Object'], mapping.inputs['Vector'])
    links.new(mapping.outputs['Vector'], brick.inputs['Vector'])
    links.new(mapping.outputs['Vector'], grain_map.inputs['Vector'])
    links.new(grain_map.outputs['Vector'], grain.inputs['Vector'])
    links.new(brick.outputs['Color'], mix.inputs['Color1'])
    links.new(grain.outputs['Color'], mix.inputs['Color2'])
    links.new(mix.outputs['Color'], bsdf.inputs['Base Color'])
    links.new(brick.outputs['Fac'], bump.inputs['Height'])
    links.new(bump.outputs['Normal'], bsdf.inputs['Normal'])
    _set(bsdf, "Roughness", roughness)
    links.new(bsdf.outputs['BSDF'], out.inputs['Surface'])
    return mat


# ---- خامات المشهد ----
steel_mat  = new_material("Steel_Polished", (0.86, 0.88, 0.92, 1),
                          roughness=0.13, metallic=1.0)
gold_mat   = new_material("Gold_Polished", (0.95, 0.72, 0.28, 1),
                          roughness=0.16, metallic=1.0)
gold_dark  = new_material("Gold_Antique", (0.72, 0.50, 0.16, 1),
                          roughness=0.32, metallic=1.0)
ruby_mat   = new_material("Ruby", (0.80, 0.030, 0.050, 1),
                          roughness=0.05, metallic=0.0,
                          transmission=0.45, ior=1.77, coat=1.0,
                          emission=(0.85, 0.06, 0.09, 1), emission_strength=1.6)
leather_mat = new_textured_material("Leather_Grip",
                                    (0.055, 0.028, 0.018, 1),
                                    (0.11, 0.06, 0.035, 1),
                                    roughness=0.62, noise_scale=40.0,
                                    bump_strength=0.35)
marble_mat = new_textured_material("Marble_Dark",
                                   (0.014, 0.013, 0.017, 1),
                                   (0.048, 0.045, 0.056, 1),
                                   roughness=0.20, noise_scale=3.2,
                                   bump_strength=0.03, detail=8.0)
floor_mat  = new_plank_material("Floor_Planks",
                                (0.062, 0.032, 0.015, 1),
                                (0.040, 0.020, 0.009, 1),
                                (0.011, 0.006, 0.003, 1),
                                scale=3.0, roughness=0.40,
                                stretch=(1.0, 7.0, 1.0), offset=0.35)
wall_mat   = new_plank_material("Wall_Planks",
                                (0.048, 0.027, 0.014, 1),
                                (0.034, 0.018, 0.009, 1),
                                (0.008, 0.004, 0.002, 1),
                                scale=2.2, roughness=0.72,
                                stretch=(0.16, 1.0, 1.0), offset=0.0)


# ========================================================================
# 3) أداة عامة: بناء مجسم من حلقات مقاطع عرضية (Lofting)
# ========================================================================
def loft(name, rings, material, tip=None, base_tip=None, smooth=True):
    """
    rings : قائمة حلقات، كل حلقة قائمة إحداثيات (x, y, z) بنفس عدد النقاط
    tip / base_tip : نقطة تقارب اختيارية في الأعلى / الأسفل
    """
    mesh = bpy.data.meshes.new(name)
    bm = bmesh.new()

    ring_verts = [[bm.verts.new(co) for co in ring] for ring in rings]
    n = len(ring_verts[0])

    if base_tip is not None:
        bv = bm.verts.new(base_tip)
        first = ring_verts[0]
        for j in range(n):
            bm.faces.new((first[j], first[(j + 1) % n], bv))
    else:
        bm.faces.new(ring_verts[0])

    for i in range(len(ring_verts) - 1):
        a, b = ring_verts[i], ring_verts[i + 1]
        for j in range(n):
            k = (j + 1) % n
            bm.faces.new((a[j], a[k], b[k], b[j]))

    if tip is not None:
        tv = bm.verts.new(tip)
        last = ring_verts[-1]
        for j in range(n):
            bm.faces.new((last[j], last[(j + 1) % n], tv))
    else:
        bm.faces.new(ring_verts[-1])

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    bm.to_mesh(mesh)
    bm.free()

    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    obj.data.materials.append(material)

    bpy.ops.object.select_all(action='DESELECT')
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    if smooth:
        bpy.ops.object.shade_smooth()
    else:
        bpy.ops.object.shade_flat()
    return obj


def circle_ring(cx, cy, cz, rx, rz, n=16, axis='Z'):
    """حلقة دائرية/بيضاوية حول محور محدد"""
    pts = []
    for i in range(n):
        a = TAU * i / n
        if axis == 'Z':
            pts.append((cx + rx * math.cos(a), cy + rz * math.sin(a), cz))
        else:  # حول المحور X
            pts.append((cx, cy + rx * math.cos(a), cz + rz * math.sin(a)))
    return pts


# ========================================================================
# 4) النصل (Blade) - مقطع بميزاب Fuller وحدّين حادّين
# ========================================================================
def blade_ring(z, hw, th):
    """
    مقطع عرضي للنصل: حدّ حاد عند الطرفين، كتف سميك، ثم ميزاب غائر بالمنتصف
    hw = نصف العرض   |   th = نصف السماكة
    """
    return [
        (-hw,        0.0,        z),   # الحدّ الأيسر (حاد)
        (-hw * 0.60,  th,        z),   # كتف علوي أيسر
        (-hw * 0.32,  th * 0.55, z),   # حافة الميزاب
        ( 0.0,        th * 0.40, z),   # قاع الميزاب
        ( hw * 0.32,  th * 0.55, z),
        ( hw * 0.60,  th,        z),
        ( hw,        0.0,        z),   # الحدّ الأيمن (حاد)
        ( hw * 0.60, -th,        z),
        ( hw * 0.32, -th * 0.55, z),
        ( 0.0,       -th * 0.40, z),
        (-hw * 0.32, -th * 0.55, z),
        (-hw * 0.60, -th,        z),
    ]


def build_blade():
    stations = [
        (0.015, 0.0385, 0.0112),
        (0.085, 0.0382, 0.0110),
        (0.340, 0.0360, 0.0101),
        (0.560, 0.0326, 0.0091),
        (0.700, 0.0272, 0.0077),
        (0.792, 0.0188, 0.0059),
        (0.846, 0.0098, 0.0037),
    ]
    rings = [blade_ring(z, hw, th) for (z, hw, th) in stations]
    blade = loft("Blade", rings, steel_mat,
                 tip=(0.0, 0.0, 0.900), smooth=False)

    bpy.ops.object.modifier_add(type='BEVEL')
    blade.modifiers[-1].width = 0.0011
    blade.modifiers[-1].segments = 2
    blade.modifiers[-1].harden_normals = False
    return blade


# ========================================================================
# 5) الحارس (Guard) - قوس ذهبي منحني بأطراف كروية
# ========================================================================
def build_guard():
    parts = []

    # (x, نصف السماكة الأمامية, نصف الارتفاع, ارتفاع المركز)
    stations = [
        (-0.118, 0.0058, 0.0052,  0.0330),
        (-0.103, 0.0082, 0.0076,  0.0220),
        (-0.082, 0.0106, 0.0100,  0.0082),
        (-0.056, 0.0130, 0.0122, -0.0018),
        (-0.028, 0.0152, 0.0142, -0.0062),
        ( 0.000, 0.0168, 0.0163, -0.0074),
        ( 0.028, 0.0152, 0.0142, -0.0062),
        ( 0.056, 0.0130, 0.0122, -0.0018),
        ( 0.082, 0.0106, 0.0100,  0.0082),
        ( 0.103, 0.0082, 0.0076,  0.0220),
        ( 0.118, 0.0058, 0.0052,  0.0330),
    ]
    rings = [circle_ring(x, 0.0, cz, ty, tz, n=14, axis='X')
             for (x, ty, tz, cz) in stations]

    guard = loft("Guard", rings, gold_mat,
                 tip=(0.134, 0.0, 0.042),
                 base_tip=(-0.134, 0.0, 0.042), smooth=True)
    parts.append(guard)

    # كرتان مزخرفتان عند طرفي الحارس
    for side in (1, -1):
        bpy.ops.mesh.primitive_uv_sphere_add(
            radius=0.0100, segments=20, ring_count=12,
            location=(side * 0.1325, 0.0, 0.0412))
        cap = bpy.context.object
        cap.name = f"Guard_Cap_{'R' if side > 0 else 'L'}"
        cap.scale = (1.25, 1.0, 1.0)
        bpy.ops.object.transform_apply(scale=True)
        cap.data.materials.append(gold_mat)
        bpy.ops.object.shade_smooth()
        parts.append(cap)

    # كتلة مركزية (Ricasso) يعبر منها النصل
    center_rings = [
        circle_ring(0, 0, -0.030, 0.0225, 0.0140, n=8),
        circle_ring(0, 0, -0.014, 0.0265, 0.0165, n=8),
        circle_ring(0, 0,  0.014, 0.0265, 0.0165, n=8),
        circle_ring(0, 0,  0.030, 0.0215, 0.0135, n=8),
    ]
    block = loft("Guard_Block", center_rings, gold_dark, smooth=False)
    bpy.ops.object.modifier_add(type='BEVEL')
    block.modifiers[-1].width = 0.0022
    block.modifiers[-1].segments = 2
    parts.append(block)

    # ياقوتة مفصّصة على وجهي الكتلة المركزية
    for side in (1, -1):
        bpy.ops.mesh.primitive_ico_sphere_add(
            radius=0.0145, subdivisions=2,
            location=(0.0, side * 0.0150, 0.0))
        gem = bpy.context.object
        gem.name = f"Gem_{'F' if side > 0 else 'B'}"
        gem.scale = (1.0, 0.62, 1.0)
        bpy.ops.object.transform_apply(scale=True)
        gem.data.materials.append(ruby_mat)
        bpy.ops.object.shade_flat()
        parts.append(gem)

        # طوق ذهبي حول الياقوتة
        bpy.ops.mesh.primitive_torus_add(
            location=(0.0, side * 0.0125, 0.0),
            major_radius=0.0155, minor_radius=0.0028,
            major_segments=28, minor_segments=10)
        bezel = bpy.context.object
        bezel.name = f"Gem_Bezel_{'F' if side > 0 else 'B'}"
        bezel.rotation_euler = (math.radians(90), 0, 0)
        bezel.data.materials.append(gold_mat)
        bpy.ops.object.shade_smooth()
        parts.append(bezel)

    return parts


# ========================================================================
# 6) المقبض (Grip) - جلد داكن + سلك ذهبي حلزوني
# ========================================================================
GRIP_TOP = -0.032
GRIP_BOTTOM = -0.235


def build_grip():
    profile = [
        (GRIP_TOP,            0.0140),
        (GRIP_TOP - 0.030,    0.0158),
        (GRIP_TOP - 0.085,    0.0168),
        (GRIP_TOP - 0.145,    0.0158),
        (GRIP_BOTTOM + 0.012, 0.0138),
        (GRIP_BOTTOM,         0.0128),
    ]
    rings = [circle_ring(0, 0, z, r, r, n=20) for (z, r) in profile]
    grip = loft("Grip_Leather", rings, leather_mat, smooth=True)

    # سلك ذهبي ملفوف حلزونيًا حول المقبض
    curve = bpy.data.curves.new("Grip_Wrap_Curve", type='CURVE')
    curve.dimensions = '3D'
    curve.bevel_depth = 0.0030
    curve.bevel_resolution = 3
    curve.use_fill_caps = True

    spline = curve.splines.new('POLY')
    turns, steps = 11, 400
    pts = []
    span = (GRIP_TOP - 0.014) - (GRIP_BOTTOM + 0.014)
    for i in range(steps + 1):
        f = i / steps
        ang = f * turns * TAU
        z = (GRIP_BOTTOM + 0.014) + span * f
        # نصف قطر يتبع انتفاخ المقبض
        r = 0.0148 + 0.0022 * math.sin(math.pi * f)
        pts.append((r * math.cos(ang), r * math.sin(ang), z))

    spline.points.add(len(pts) - 1)
    for i, (x, y, z) in enumerate(pts):
        spline.points[i].co = (x, y, z, 1.0)

    wrap = bpy.data.objects.new("Grip_Wrap", curve)
    bpy.context.collection.objects.link(wrap)
    wrap.data.materials.append(gold_mat)

    return [grip, wrap]


# ========================================================================
# 7) المقبضة السفلية (Pommel) - شكل ذهبي مفصّص + جوهرة
# ========================================================================
def build_pommel():
    parts = []
    top = GRIP_BOTTOM

    profile = [
        (top,          0.0130),
        (top - 0.010,  0.0210),
        (top - 0.026,  0.0300),
        (top - 0.046,  0.0305),
        (top - 0.064,  0.0225),
        (top - 0.076,  0.0120),
    ]
    rings = [circle_ring(0, 0, z, r, r, n=10) for (z, r) in profile]
    pommel = loft("Pommel", rings, gold_mat,
                  tip=(0.0, 0.0, top - 0.088), smooth=False)
    bpy.ops.object.modifier_add(type='BEVEL')
    pommel.modifiers[-1].width = 0.0020
    pommel.modifiers[-1].segments = 2
    parts.append(pommel)

    # جوهرة صغيرة على وجهي المقبضة
    for side in (1, -1):
        bpy.ops.mesh.primitive_ico_sphere_add(
            radius=0.0092, subdivisions=2,
            location=(0.0, side * 0.0245, top - 0.036))
        g = bpy.context.object
        g.name = f"Pommel_Gem_{'F' if side > 0 else 'B'}"
        g.scale = (1.0, 0.55, 1.0)
        bpy.ops.object.transform_apply(scale=True)
        g.data.materials.append(ruby_mat)
        bpy.ops.object.shade_flat()
        parts.append(g)

    return parts, top - 0.088


# ========================================================================
# 8) بناء السيف ورفعه فوق المنصة
# ========================================================================
blade = build_blade()
guard_parts = build_guard()
grip_parts = build_grip()
pommel_parts, sword_bottom_z = build_pommel()

sword_objs = [blade] + guard_parts + grip_parts + pommel_parts


# ========================================================================
# 9) المنصة (Pedestal) - ثلاث درجات رخام داكن بحواف ذهبية
# ========================================================================
def slab(name, half_x, half_y, z_bottom, height, material, bevel=0.004):
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, z_bottom + height / 2))
    obj = bpy.context.object
    obj.name = name
    obj.scale = (half_x * 2, half_y * 2, height)
    bpy.ops.object.transform_apply(scale=True)
    bpy.ops.object.modifier_add(type='BEVEL')
    obj.modifiers[-1].width = bevel
    obj.modifiers[-1].segments = 3
    obj.data.materials.clear()
    obj.data.materials.append(material)
    for poly in obj.data.polygons:
        poly.material_index = 0
    return obj


def build_pedestal():
    parts = []
    parts.append(slab("Pedestal_Base", 0.190, 0.190, 0.000, 0.042, marble_mat, 0.006))
    parts.append(slab("Pedestal_Trim1", 0.163, 0.163, 0.042, 0.011, gold_dark, 0.003))

    # الجسم الأوسط: مخروط مقطوع
    body_rings = [
        circle_ring(0, 0, 0.053, 0.150, 0.150, n=4),
        circle_ring(0, 0, 0.130, 0.128, 0.128, n=4),
        circle_ring(0, 0, 0.185, 0.122, 0.122, n=4),
    ]
    body = loft("Pedestal_Body", body_rings, marble_mat, smooth=False)
    body.rotation_euler = (0, 0, math.radians(45))
    bpy.ops.object.modifier_add(type='BEVEL')
    body.modifiers[-1].width = 0.009
    body.modifiers[-1].segments = 3
    parts.append(body)

    parts.append(slab("Pedestal_Trim2", 0.146, 0.146, 0.185, 0.012, gold_dark, 0.003))
    top = slab("Pedestal_Top", 0.158, 0.158, 0.197, 0.024, marble_mat, 0.005)
    parts.append(top)

    top_z = 0.221

    # قاعدة ذهبية صغيرة يستقر عليها السيف
    socket_rings = [
        circle_ring(0, 0, top_z,         0.052, 0.052, n=24),
        circle_ring(0, 0, top_z + 0.012, 0.047, 0.047, n=24),
        circle_ring(0, 0, top_z + 0.023, 0.034, 0.034, n=24),
    ]
    socket = loft("Sword_Socket", socket_rings, gold_mat, smooth=True)
    parts.append(socket)

    return parts, top_z + 0.018


pedestal_parts, socket_top_z = build_pedestal()

# رفع السيف ليقف داخل القاعدة الذهبية
lift = socket_top_z - sword_bottom_z
for obj in sword_objs:
    obj.location.z += lift


# ========================================================================
# 10) البيئة: أرضية خشبية + جداران
# ========================================================================
bpy.ops.mesh.primitive_plane_add(size=9, location=(0, 0, 0))
floor = bpy.context.object
floor.name = "Floor"
floor.data.materials.append(floor_mat)

bpy.ops.mesh.primitive_plane_add(size=7, location=(0, 2.3, 1.6))
back_wall = bpy.context.object
back_wall.name = "Wall_Back"
back_wall.rotation_euler = (math.radians(90), 0, 0)
back_wall.data.materials.append(wall_mat)

bpy.ops.mesh.primitive_plane_add(size=7, location=(-2.6, 0, 1.6))
side_wall = bpy.context.object
side_wall.name = "Wall_Side"
side_wall.rotation_euler = (math.radians(90), 0, math.radians(90))
side_wall.data.materials.append(wall_mat)


# ========================================================================
# 11) الإضاءة الدرامية
# ========================================================================
def add_area_light(name, location, rotation, energy, size, color=(1, 1, 1)):
    bpy.ops.object.light_add(type='AREA', location=location)
    lt = bpy.context.object
    lt.name = name
    lt.data.energy = energy
    lt.data.size = size
    lt.data.color = color
    lt.rotation_euler = rotation
    return lt


# الإضاءة الرئيسية: أمامية علوية يسارية دافئة
add_area_light("Key_Light", (1.35, -1.55, 2.15),
               (math.radians(46), 0, math.radians(38)),
               190, 1.1, (1.0, 0.94, 0.85))

# إضاءة حوافّ خلفية قوية تُبرز حواف النصل الحادة
add_area_light("Rim_Light", (-0.95, 1.70, 1.95),
               (math.radians(126), 0, math.radians(-24)),
               420, 0.7, (1.0, 0.78, 0.44))

# إضاءة تعبئة باردة ناعمة من اليسار
add_area_light("Fill_Light", (-1.85, -1.20, 1.30),
               (math.radians(74), 0, math.radians(-56)),
               55, 2.0, (0.60, 0.72, 1.0))

# بقعة ضوء علوية ضيّقة تعطي بريقًا على طول النصل
bpy.ops.object.light_add(type='SPOT', location=(0.20, -0.55, 2.60))
spot = bpy.context.object
spot.name = "Blade_Highlight"
spot.data.energy = 120
spot.data.spot_size = math.radians(30)
spot.data.spot_blend = 0.60
spot.data.shadow_soft_size = 0.06
spot.data.color = (1.0, 0.97, 0.92)
spot.rotation_euler = (math.radians(14), 0, 0)

# ضباب حجمي خفيف داخل صندوق يُظهر شعاع الضوء (God Ray)
bpy.ops.mesh.primitive_cube_add(size=1, location=(0.0, 0.10, 1.15))
fog = bpy.context.object
fog.name = "Volumetric_Fog"
fog.scale = (3.4, 3.4, 2.6)
bpy.ops.object.transform_apply(scale=True)

fog_mat = bpy.data.materials.new("Fog")
fog_mat.use_nodes = True
_nt = fog_mat.node_tree
for _n in list(_nt.nodes):
    if _n.type != 'OUTPUT_MATERIAL':
        _nt.nodes.remove(_n)
_out = next(_n for _n in _nt.nodes if _n.type == 'OUTPUT_MATERIAL')
_scatter = _nt.nodes.new("ShaderNodeVolumeScatter")
_scatter.inputs['Density'].default_value = 0.034
_scatter.inputs['Color'].default_value = (1.0, 0.92, 0.80, 1)
_scatter.inputs['Anisotropy'].default_value = 0.35
_nt.links.new(_scatter.outputs['Volume'], _out.inputs['Volume'])
fog.data.materials.append(fog_mat)
fog.visible_shadow = False

# عالم داكن جدًا ليبرز تأثير الإضاءة الدرامية
world = bpy.data.worlds.get("World") or bpy.data.worlds.new("World")
bpy.context.scene.world = world
world.use_nodes = True
bg = next(n for n in world.node_tree.nodes if n.type == 'BACKGROUND')
bg.inputs[0].default_value = (0.045, 0.040, 0.038, 1)
bg.inputs[1].default_value = 0.45


# ========================================================================
# 12) الكاميرا (زاوية 3/4 منخفضة تعطي إحساسًا ملحميًا)
# ========================================================================
bpy.ops.object.empty_add(type='PLAIN_AXES', location=(0, 0, 0.70), radius=0.05)
look_at = bpy.context.object
look_at.name = "Camera_Target"

bpy.ops.object.camera_add(location=(1.02, -2.38, 0.88))
cam = bpy.context.object
cam.name = "MainCamera"
cam.data.lens = 35
cam.data.sensor_fit = 'VERTICAL'

track = cam.constraints.new('TRACK_TO')
track.target = look_at
track.track_axis = 'TRACK_NEGATIVE_Z'
track.up_axis = 'UP_Y'

cam.data.dof.use_dof = True
cam.data.dof.focus_object = look_at
cam.data.dof.aperture_fstop = 3.2

bpy.context.scene.camera = cam


# ========================================================================
# 13) إعدادات الإخراج (Render) + الحفظ + التصدير
# ========================================================================
QUICK = os.environ.get("SWORD_QUICK") == "1"   # وضع معاينة سريعة للتجريب

scene = bpy.context.scene
scene.render.engine = 'CYCLES'
scene.cycles.device = 'CPU'
scene.cycles.samples = 24 if QUICK else 220
scene.cycles.use_denoising = True
scene.cycles.max_bounces = 6 if QUICK else 12
scene.cycles.transmission_bounces = 4 if QUICK else 10

scene.render.resolution_x = 1200
scene.render.resolution_y = 1500
scene.render.resolution_percentage = 35 if QUICK else 100
scene.render.filepath = PNG_PATH
scene.render.image_settings.file_format = 'PNG'

# معالجة لونية سينمائية
try:
    scene.view_settings.view_transform = 'AgX'
    scene.view_settings.look = 'AgX - Medium High Contrast'
except (TypeError, AttributeError):
    scene.view_settings.view_transform = 'Filmic'
scene.view_settings.exposure = 0.10

bpy.ops.wm.save_as_mainfile(filepath=BLEND_PATH)
bpy.ops.render.render(write_still=True)
bpy.ops.wm.save_as_mainfile(filepath=BLEND_PATH)

print("=== تم بناء السيف الاحترافي + حفظ الملف + تصدير الصورة ===")
print("BLEND:", BLEND_PATH)
print("PNG:", PNG_PATH)
