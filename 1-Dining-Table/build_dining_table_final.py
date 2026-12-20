"""
سكربت بناء ملف نهائي جاهز: طاولة سفرة + طقم أدوات طعام (نسخة مُحسّنة)
- أشكال شوكة/سكين/ملعقة حقيقية (مبنية كمضلعات مسطحة ثم Solidify)
- أبعاد وألوان مضبوطة
- يحفظ ملف .blend ويصدّر صورة render نهائية تلقائيًا
يعمل هذا السكربت بوضع الخلفية (Background) عبر سطر الأوامر.
"""

import bpy
import bmesh
import math
import os

OUT_DIR = r"C:\Users\moh\Desktop\ثلاثي الابعاد"
BLEND_PATH = os.path.join(OUT_DIR, "DiningTable_Final.blend")
PNG_PATH = os.path.join(OUT_DIR, "DiningTable_Final.png")

# ============================================================
# تنظيف المشهد
# ============================================================
def clear_scene():
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.object.delete(use_global=False)

clear_scene()

# ============================================================
# المواد
# ============================================================
def new_material(name, base_color, roughness=0.5, metallic=0.0, transmission=0.0, ior=1.45):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = base_color
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    if "Transmission Weight" in bsdf.inputs:
        bsdf.inputs["Transmission Weight"].default_value = transmission
    elif "Transmission" in bsdf.inputs:
        bsdf.inputs["Transmission"].default_value = transmission
    if "IOR" in bsdf.inputs:
        bsdf.inputs["IOR"].default_value = ior
    return mat

def apply_mat(obj, mat):
    obj.data.materials.append(mat)

def make_wood_material():
    """خشب بخطوط تعرّق طبيعية (Procedural Wood Grain) بدل لون مسطح"""
    mat = bpy.data.materials.new("Wood")
    mat.use_nodes = True
    nt = mat.node_tree
    nodes = nt.nodes
    links = nt.links
    for n in list(nodes):
        if n.type != 'OUTPUT_MATERIAL':
            nodes.remove(n)
    output = next(n for n in nodes if n.type == 'OUTPUT_MATERIAL')
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    tex_coord = nodes.new("ShaderNodeTexCoord")
    mapping = nodes.new("ShaderNodeMapping")
    noise = nodes.new("ShaderNodeTexNoise")
    ramp = nodes.new("ShaderNodeValToRGB")
    bump = nodes.new("ShaderNodeBump")

    mapping.inputs['Scale'].default_value = (18.0, 2.5, 1.0)
    noise.inputs['Scale'].default_value = 6.0
    noise.inputs['Detail'].default_value = 5.0
    ramp.color_ramp.elements[0].position = 0.35
    ramp.color_ramp.elements[0].color = (0.14, 0.07, 0.03, 1)
    ramp.color_ramp.elements[1].position = 0.65
    ramp.color_ramp.elements[1].color = (0.34, 0.19, 0.10, 1)
    bump.inputs['Strength'].default_value = 0.15

    links.new(tex_coord.outputs['Generated'], mapping.inputs['Vector'])
    links.new(mapping.outputs['Vector'], noise.inputs['Vector'])
    links.new(noise.outputs['Fac'], ramp.inputs['Fac'])
    links.new(ramp.outputs['Color'], bsdf.inputs['Base Color'])
    links.new(noise.outputs['Fac'], bump.inputs['Height'])
    links.new(bump.outputs['Normal'], bsdf.inputs['Normal'])
    bsdf.inputs['Roughness'].default_value = 0.35
    links.new(bsdf.outputs['BSDF'], output.inputs['Surface'])
    return mat

wood_mat    = make_wood_material()
ceramic_mat = new_material("Ceramic", (0.96, 0.95, 0.90, 1), roughness=0.12)
metal_mat   = new_material("Metal",   (0.80, 0.81, 0.83, 1), roughness=0.25, metallic=0.9)
handle_mat  = new_material("Handle",  (0.03, 0.03, 0.03, 1), roughness=0.35, metallic=0.0)
glass_mat   = new_material("Glass",   (0.85, 0.92, 1.00, 1), roughness=0.01, transmission=1.0)
floor_mat   = new_material("Floor",   (0.75, 0.72, 0.68, 1), roughness=0.5)
runner_mat  = new_material("Runner",  (0.55, 0.47, 0.36, 1), roughness=0.6)
napkin_mat  = new_material("Napkin",  (0.90, 0.87, 0.79, 1), roughness=0.75)
wax_mat     = new_material("Wax",     (0.93, 0.89, 0.78, 1), roughness=0.35)
brass_mat   = new_material("Brass",   (0.70, 0.53, 0.18, 1), roughness=0.22, metallic=0.9)

def make_flame_material():
    mat = bpy.data.materials.new("Flame")
    mat.use_nodes = True
    nt = mat.node_tree
    for n in list(nt.nodes):
        nt.nodes.remove(n)
    output = nt.nodes.new("ShaderNodeOutputMaterial")
    emission = nt.nodes.new("ShaderNodeEmission")
    emission.inputs["Color"].default_value = (1.0, 0.55, 0.12, 1)
    emission.inputs["Strength"].default_value = 18.0
    nt.links.new(emission.outputs["Emission"], output.inputs["Surface"])
    return mat

flame_mat = make_flame_material()

# ============================================================
# الطاولة
# ============================================================
TABLE_L, TABLE_W, TABLE_H = 1.5, 0.9, 0.75
TOP_THICK = 0.04
LEG_SIZE = 0.06

def make_table():
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, TABLE_H - TOP_THICK / 2))
    top = bpy.context.object
    top.name = "Table_Top"
    top.scale = (TABLE_L, TABLE_W, TOP_THICK)
    bpy.ops.object.transform_apply(scale=True)
    bpy.ops.object.modifier_add(type='BEVEL')
    top.modifiers[-1].width = 0.006
    apply_mat(top, wood_mat)

    leg_h = TABLE_H - TOP_THICK
    offsets = [
        ( TABLE_L / 2 - 0.08,  TABLE_W / 2 - 0.08),
        (-TABLE_L / 2 + 0.08,  TABLE_W / 2 - 0.08),
        ( TABLE_L / 2 - 0.08, -TABLE_W / 2 + 0.08),
        (-TABLE_L / 2 + 0.08, -TABLE_W / 2 + 0.08),
    ]
    for i, (x, y) in enumerate(offsets):
        bpy.ops.mesh.primitive_cube_add(size=1, location=(x, y, leg_h / 2))
        leg = bpy.context.object
        leg.name = f"Table_Leg_{i+1}"
        leg.scale = (LEG_SIZE, LEG_SIZE, leg_h)
        bpy.ops.object.transform_apply(scale=True)
        apply_mat(leg, wood_mat)

make_table()
TABLE_TOP_Z = TABLE_H

# ============================================================
# أداة عامة: بناء غرض من مضلع مسطح (Outline) ثم إعطاؤه سماكة
# ============================================================
def flat_shape(name, outline_2d, thickness, location, material):
    mesh = bpy.data.meshes.new(name)
    bm = bmesh.new()
    verts = [bm.verts.new((vx, vy, 0.0)) for vx, vy in outline_2d]
    bm.faces.new(verts)
    bm.normal_update()
    bm.to_mesh(mesh)
    bm.free()

    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    obj.location = location

    bpy.ops.object.select_all(action='DESELECT')
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    mod = obj.modifiers.new(name="Solidify", type='SOLIDIFY')
    mod.thickness = thickness
    bpy.ops.object.modifier_apply(modifier=mod.name)
    bpy.ops.object.modifier_add(type='BEVEL')
    obj.modifiers[-1].width = thickness * 0.3
    obj.modifiers[-1].segments = 2

    apply_mat(obj, material)
    return obj

# ============================================================
# أشكال أدوات الطعام (خطوط تحديد كل أداة من الأعلى Top View)
# محور Y: 0 = طرف اليد (القريب من الشخص) --> يزيد باتجاه الطاولة
# ============================================================
THICK = 0.004

def fork_outline():
    return [
        (-0.005, 0.000), (-0.005, 0.110), (-0.013, 0.130), (-0.013, 0.200),
        (-0.0063, 0.200), (-0.0063, 0.155), (-0.0033, 0.155), (-0.0033, 0.200),
        ( 0.0034, 0.200), ( 0.0034, 0.155), ( 0.0064, 0.155), ( 0.0064, 0.200),
        ( 0.013, 0.200), ( 0.013, 0.130), ( 0.005, 0.110), ( 0.005, 0.000),
    ]

def knife_handle_outline():
    return [
        (-0.006, 0.000), (-0.006, 0.110), (0.006, 0.110), (0.006, 0.000),
    ]

def knife_blade_outline():
    # ظهر مستقيم (الجهة x=+0.006) وحدّ قص منحني بارز (الجهة x=-) ينتهي برأس مدبب
    return [
        (-0.006, 0.110), (-0.014, 0.150), (-0.005, 0.205), (0.006, 0.225), (0.006, 0.110),
    ]

def spoon_outline():
    return [
        (-0.005, 0.000), (-0.005, 0.110), (-0.014, 0.125), (-0.017, 0.145),
        (-0.016, 0.170), (-0.009, 0.195), ( 0.000, 0.202), ( 0.009, 0.195),
        ( 0.016, 0.170), ( 0.017, 0.145), ( 0.014, 0.125), ( 0.005, 0.110),
        ( 0.005, 0.000),
    ]

def make_fork(location):
    return flat_shape("Fork", fork_outline(), THICK, location, metal_mat)

def make_knife(location):
    handle = flat_shape("Knife_Handle", knife_handle_outline(), THICK, location, handle_mat)
    blade = flat_shape("Knife_Blade", knife_blade_outline(), THICK, location, metal_mat)
    return [handle, blade]

def make_spoon(location):
    return flat_shape("Spoon", spoon_outline(), THICK, location, metal_mat)

def make_plate(location):
    x, y, z = location
    bpy.ops.mesh.primitive_cylinder_add(radius=0.13, depth=0.015, location=(x, y, z + 0.0075))
    plate = bpy.context.object
    plate.name = "Plate"
    bpy.ops.object.modifier_add(type='BEVEL')
    plate.modifiers[-1].width = 0.008
    apply_mat(plate, ceramic_mat)
    return plate

def make_cup(location):
    x, y, z = location
    bpy.ops.mesh.primitive_cylinder_add(radius=0.035, depth=0.12, location=(x, y, z + 0.06))
    cup = bpy.context.object
    cup.name = "Cup"
    bpy.ops.object.modifier_add(type='BEVEL')
    cup.modifiers[-1].width = 0.003
    apply_mat(cup, glass_mat)
    return cup

def make_napkin(location):
    """منديل ملفوف (Roll) مع خاتم زينة ذهبي حواليه"""
    x, y, z = location
    radius = 0.022
    length = 0.15

    bpy.ops.mesh.primitive_cylinder_add(radius=radius, depth=length, location=(x, y, z + radius))
    roll = bpy.context.object
    roll.name = "Napkin_Roll"
    roll.rotation_euler = (0, math.radians(90), 0)
    bpy.ops.object.modifier_add(type='BEVEL')
    roll.modifiers[-1].width = 0.004
    apply_mat(roll, napkin_mat)

    bpy.ops.mesh.primitive_torus_add(location=(x, y, z + radius), major_radius=radius + 0.006, minor_radius=0.006)
    ring = bpy.context.object
    ring.name = "Napkin_Ring"
    ring.rotation_euler = (0, math.radians(90), 0)
    apply_mat(ring, brass_mat)

    return [roll, ring]

def make_runner():
    length = TABLE_L * 0.85
    width = 0.30
    thick = 0.006
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, TABLE_TOP_Z + thick / 2))
    runner = bpy.context.object
    runner.name = "Table_Runner"
    runner.scale = (length, width, thick)
    bpy.ops.object.transform_apply(scale=True)
    bpy.ops.object.modifier_add(type='BEVEL')
    runner.modifiers[-1].width = 0.012
    runner.modifiers[-1].segments = 3
    apply_mat(runner, runner_mat)
    return runner

def make_candle(location, runner_thick=0.006):
    x, y, z = location
    base_z = z + runner_thick

    # صحن نحاسي عريض تحت الشمعة
    bpy.ops.mesh.primitive_cylinder_add(radius=0.05, depth=0.007, location=(x, y, base_z + 0.0035))
    saucer = bpy.context.object
    saucer.name = "Candle_Saucer"
    bpy.ops.object.modifier_add(type='BEVEL')
    saucer.modifiers[-1].width = 0.002
    apply_mat(saucer, brass_mat)

    # كأس الحامل (الشمعة تجلس بداخله)
    cup_h = 0.025
    bpy.ops.mesh.primitive_cylinder_add(radius=0.022, depth=cup_h, location=(x, y, base_z + 0.007 + cup_h / 2))
    cup = bpy.context.object
    cup.name = "Candle_Cup"
    bpy.ops.object.modifier_add(type='BEVEL')
    cup.modifiers[-1].width = 0.002
    apply_mat(cup, brass_mat)

    # الشمعة (تبرز من فوق الكأس)
    candle_h = 0.13
    candle_bottom = base_z + 0.007 + 0.006
    bpy.ops.mesh.primitive_cylinder_add(radius=0.016, depth=candle_h, location=(x, y, candle_bottom + candle_h / 2))
    candle = bpy.context.object
    candle.name = "Candle_Wax"
    bpy.ops.object.modifier_add(type='BEVEL')
    candle.modifiers[-1].width = 0.0015
    apply_mat(candle, wax_mat)
    candle_top = candle_bottom + candle_h

    # الفتيلة
    wick_h = 0.012
    bpy.ops.mesh.primitive_cylinder_add(radius=0.0015, depth=wick_h, location=(x, y, candle_top + wick_h / 2))
    wick = bpy.context.object
    wick.name = "Candle_Wick"
    apply_mat(wick, handle_mat)

    # اللهب
    flame_z = candle_top + wick_h + 0.013
    bpy.ops.mesh.primitive_cone_add(radius1=0.007, radius2=0.0, depth=0.026, location=(x, y, flame_z))
    flame = bpy.context.object
    flame.name = "Candle_Flame"
    apply_mat(flame, flame_mat)

    # إضاءة دافئة خفيفة تصدر من اللهب فعليًا
    bpy.ops.object.light_add(type='POINT', location=(x, y, flame_z))
    glow = bpy.context.object
    glow.name = "Candle_Glow"
    glow.data.energy = 4.0
    glow.data.color = (1.0, 0.6, 0.25)
    glow.data.shadow_soft_size = 0.02

    return [saucer, cup, candle, wick, flame, glow]

# ============================================================
# بناء طقم واحد كامل عند الأصل، ثم نسخه ودورانه لأربع جهات حول الطاولة
# ============================================================
def build_place_setting_template():
    z = TABLE_TOP_Z
    plate = make_plate((0, 0.15, z))
    cup   = make_cup((0.16, 0.27, z))
    fork  = make_fork((-0.16, 0.02, z + THICK / 2))
    knife_parts = make_knife((0.16, 0.02, z + THICK / 2))
    spoon = make_spoon((0.22, 0.02, z + THICK / 2))
    napkin_parts = make_napkin((-0.26, 0.06, z))

    bpy.ops.object.empty_add(type='PLAIN_AXES', location=(0, 0, 0), radius=0.05)
    empty = bpy.context.object
    empty.name = "PlaceSetting_Template"
    for obj in [plate, cup, fork, spoon] + knife_parts + napkin_parts:
        obj.parent = empty
    return empty

def duplicate_place_setting(template, location, rotation_z):
    bpy.ops.object.select_all(action='DESELECT')
    template.select_set(True)
    for child in template.children:
        child.select_set(True)
    bpy.context.view_layer.objects.active = template
    bpy.ops.object.duplicate()
    new_empty = bpy.context.object
    new_empty.location = location
    new_empty.rotation_euler[2] = rotation_z
    return new_empty

template = build_place_setting_template()
positions = [
    ((-0.35, -TABLE_W / 2, 0), 0),
    (( 0.35, -TABLE_W / 2, 0), 0),
    ((-0.35,  TABLE_W / 2, 0), math.pi),
    (( 0.35,  TABLE_W / 2, 0), math.pi),
]
for loc, rot in positions:
    duplicate_place_setting(template, loc, rot)

bpy.ops.object.select_all(action='DESELECT')
template.select_set(True)
for child in list(template.children):
    child.select_set(True)
bpy.ops.object.delete()

# ============================================================
# مفرش الوسط + الشمعة (عنصر ديكور مركزي)
# ============================================================
make_runner()
make_candle((0, 0, TABLE_TOP_Z))

# ============================================================
# الأرضية
# ============================================================
bpy.ops.mesh.primitive_plane_add(size=6, location=(0, 0, 0))
floor = bpy.context.object
floor.name = "Floor"
apply_mat(floor, floor_mat)

# ============================================================
# الإضاءة
# ============================================================
bpy.ops.object.light_add(type='AREA', location=(1.0, -1.2, 2.2))
key = bpy.context.object
key.name = "Key_Light"
key.data.energy = 90
key.data.size = 1.5
key.rotation_euler = (math.radians(45), 0, math.radians(30))

bpy.ops.object.light_add(type='AREA', location=(-1.5, 1.0, 1.8))
fill = bpy.context.object
fill.name = "Fill_Light"
fill.data.energy = 30
fill.data.size = 2.0
fill.rotation_euler = (math.radians(60), 0, math.radians(-60))

world = bpy.data.worlds.get("World") or bpy.data.worlds.new("World")
bpy.context.scene.world = world
world.use_nodes = True
bg = world.node_tree.nodes.get("Background")
if bg:
    bg.inputs[0].default_value = (0.35, 0.35, 0.37, 1)
    bg.inputs[1].default_value = 0.5

# ============================================================
# الكاميرا (زاوية مضبوطة تشمل الطاولة كاملة)
# ============================================================
bpy.ops.object.camera_add(location=(0, -2.6, 1.9), rotation=(math.radians(63), 0, 0))
cam = bpy.context.object
cam.name = "MainCamera"
cam.data.lens = 35

bpy.ops.object.empty_add(type='PLAIN_AXES', location=(0, -0.3, TABLE_TOP_Z + 0.05), radius=0.03)
focus_target = bpy.context.object
focus_target.name = "Focus_Target"

cam.data.dof.use_dof = True
cam.data.dof.focus_object = focus_target
cam.data.dof.aperture_fstop = 2.0

bpy.context.scene.camera = cam

# ============================================================
# إعدادات الرندر + الحفظ + التصدير
# ============================================================
scene = bpy.context.scene
scene.view_settings.view_transform = 'Standard'
scene.render.engine = 'CYCLES'
scene.cycles.device = 'CPU'
scene.cycles.samples = 150
scene.cycles.use_denoising = True
scene.render.resolution_x = 1920
scene.render.resolution_y = 1080
scene.render.filepath = PNG_PATH
scene.render.image_settings.file_format = 'PNG'

bpy.ops.wm.save_as_mainfile(filepath=BLEND_PATH)
bpy.ops.render.render(write_still=True)
bpy.ops.wm.save_as_mainfile(filepath=BLEND_PATH)

print("=== تم بناء المشهد + حفظ الملف + تصدير الصورة بنجاح ===")
print("BLEND:", BLEND_PATH)
print("PNG:", PNG_PATH)
