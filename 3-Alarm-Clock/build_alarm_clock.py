"""
سكربت بناء ساعة منبه ثلاثية الأبعاد (النشاط الثالث) - Blender Python (bpy)
ساعة منبه كلاسيكية بجرسين (Twin Bell) لونها أحمر، بمينا أبيض وأرقام سوداء
وعقارب سوداء + عقرب ثوانٍ أحمر، ومقبض وأرجل وأجراس من الكروم اللامع.
يُبنى المشهد مسطحًا (الوجه للأعلى +Z) ثم يُدار بالكامل 90° ليقف رأسيًا أمام الكاميرا.
يعمل هذا السكربت بوضع الخلفية (Background) عبر سطر الأوامر، ويحفظ .blend ويصدّر PNG تلقائيًا.
"""

import bpy
import bmesh
import math
import os

OUT_DIR = r"C:\Users\moh\Desktop\ثلاثي الابعاد\تصميم ثلاثي الابعاد3"
BLEND_PATH = os.path.join(OUT_DIR, "AlarmClock_Final.blend")
PNG_PATH = os.path.join(OUT_DIR, "AlarmClock_Final.png")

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
    idx = len(obj.data.materials) - 1
    if hasattr(obj.data, "polygons"):
        for p in obj.data.polygons:
            p.material_index = idx

def shade_smooth_obj(obj):
    # نطبّق التنعيم مباشرة على بيانات الميش بدل الاعتماد على تحديد الكائن في الأوبريتور
    # (bpy.ops.object.shade_smooth يعمل فقط على الكائنات "المحددة" فعليًا، وقد يفشل بصمت)
    if hasattr(obj.data, "polygons"):
        for p in obj.data.polygons:
            p.use_smooth = True

red_mat    = new_material("Red_Case",  (0.68, 0.02, 0.015, 1), roughness=0.30, metallic=0.05)
chrome_mat = new_material("Chrome",    (0.86, 0.87, 0.89, 1), roughness=0.12, metallic=1.0)
white_mat  = new_material("Dial_White",(0.94, 0.94, 0.91, 1), roughness=0.35, metallic=0.0)
black_mat  = new_material("Black",     (0.015, 0.015, 0.015, 1), roughness=0.4, metallic=0.0)
red_hand_mat = new_material("Red_Hand",(0.82, 0.04, 0.04, 1), roughness=0.3, metallic=0.0)
gold_mat   = new_material("Gold_Knob", (0.70, 0.52, 0.18, 1), roughness=0.3, metallic=0.85)
floor_mat  = new_material("Floor",     (0.85, 0.85, 0.85, 1), roughness=0.75)

# ============================================================
# أداة عامة: بناء غرض من مضلع مسطح (Outline) ثم إعطاؤه سماكة
# ============================================================
def flat_shape(name, outline_2d, thickness, location, material, rot_z=0.0, bevel=True):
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
    obj.rotation_euler[2] = rot_z

    bpy.ops.object.select_all(action='DESELECT')
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    mod = obj.modifiers.new(name="Solidify", type='SOLIDIFY')
    mod.thickness = thickness
    bpy.ops.object.modifier_apply(modifier=mod.name)
    if bevel:
        bpy.ops.object.modifier_add(type='BEVEL')
        obj.modifiers[-1].width = thickness * 0.25
        obj.modifiers[-1].segments = 2

    apply_mat(obj, material)
    return obj

def boolean_diff(target, cutter):
    mod = target.modifiers.new(name="Boolean", type='BOOLEAN')
    mod.operation = 'DIFFERENCE'
    mod.object = cutter
    bpy.context.view_layer.objects.active = target
    bpy.ops.object.modifier_apply(modifier=mod.name)
    bpy.data.objects.remove(cutter, do_unlink=True)

# ============================================================
# أبعاد عامة (المستوى المسطح: X = يمين/يسار الساعة، Y = اتجاه 12، Z = عمق/سماكة)
# ============================================================
R_CASE   = 0.115
R_RECESS = 0.086
CASE_DEPTH = 0.075
CLOCK_STAND_Z = 0.135  # ارتفاع مركز الساعة عن الأرض بعد الوقوف (يُستخدم لوضع الأرجل بدقة)

# ============================================================
# 1) هيكل الساعة الأحمر (وعاء مجوّف من الأمام ليظهر المينا الأبيض)
# ============================================================
def build_case():
    bpy.ops.mesh.primitive_cylinder_add(radius=R_CASE, depth=CASE_DEPTH, location=(0, 0, CASE_DEPTH / 2), vertices=96)
    outer = bpy.context.object
    outer.name = "Case_Body"

    bpy.ops.mesh.primitive_cylinder_add(radius=R_RECESS, depth=0.03, location=(0, 0, CASE_DEPTH - 0.01 + 0.015), vertices=96)
    cutter = bpy.context.object
    boolean_diff(outer, cutter)

    bpy.ops.object.modifier_add(type='BEVEL')
    outer.modifiers[-1].width = 0.0025
    outer.modifiers[-1].segments = 3
    shade_smooth_obj(outer)
    apply_mat(outer, red_mat)
    return outer

case = build_case()
RECESS_FLOOR_Z = CASE_DEPTH - 0.01  # 0.065 (يطابق حد قاطع البوليان فعليًا)

# حلقتا كروم زخرفيتان: على حافة الوعاء الخارجية، وعند حد المينا البيضاء
bpy.ops.mesh.primitive_torus_add(location=(0, 0, CASE_DEPTH + 0.001), major_radius=R_CASE - 0.003, minor_radius=0.0035, major_segments=96)
ring_outer = bpy.context.object
ring_outer.name = "Trim_Ring_Outer"
apply_mat(ring_outer, chrome_mat)

bpy.ops.mesh.primitive_torus_add(location=(0, 0, RECESS_FLOOR_Z + 0.002), major_radius=R_RECESS, minor_radius=0.0035, major_segments=96)
ring_inner = bpy.context.object
ring_inner.name = "Trim_Ring_Dial"
apply_mat(ring_inner, chrome_mat)

# ============================================================
# 2) المينا البيضاء
# ============================================================
DIAL_R = R_RECESS - 0.006
bpy.ops.mesh.primitive_cylinder_add(radius=DIAL_R, depth=0.006, location=(0, 0, RECESS_FLOOR_Z + 0.003), vertices=96)
dial = bpy.context.object
dial.name = "Dial_Face"
apply_mat(dial, white_mat)
DIAL_TOP_Z = RECESS_FLOOR_Z + 0.006

# ============================================================
# 3) الأرقام 1-12
# ============================================================
NUM_R = 0.062
FONT_Z = DIAL_TOP_Z + 0.0015

def add_number(txt, angle_deg, size=0.0205):
    ang = math.radians(angle_deg)
    x = NUM_R * math.sin(ang)
    y = NUM_R * math.cos(ang)
    bpy.ops.object.text_add(location=(x, y, FONT_Z))
    obj = bpy.context.object
    obj.name = f"Num_{txt}"
    obj.data.body = txt
    obj.data.align_x = 'CENTER'
    obj.data.align_y = 'CENTER'
    obj.data.size = size
    obj.data.extrude = 0.0016
    obj.data.bevel_depth = 0.0002
    bpy.ops.object.convert(target='MESH')
    obj = bpy.context.object
    apply_mat(obj, black_mat)
    return obj

for i in range(1, 13):
    add_number(str(i), i * 30.0)

def add_label(txt, x, y, size, extrude=0.001):
    bpy.ops.object.text_add(location=(x, y, FONT_Z))
    obj = bpy.context.object
    obj.data.body = txt
    obj.data.align_x = 'CENTER'
    obj.data.align_y = 'CENTER'
    obj.data.size = size
    obj.data.extrude = extrude
    bpy.ops.object.convert(target='MESH')
    obj = bpy.context.object
    obj.name = f"Label_{txt}"
    apply_mat(obj, black_mat)
    return obj

add_label("QUARTZ", 0.0, -0.028, 0.0068)

# ============================================================
# 4) علامات الدقائق (نقاط) حول المينا
# ============================================================
TICK_R = 0.076
for m in range(60):
    ang = math.radians(m * 6.0)
    x = TICK_R * math.sin(ang)
    y = TICK_R * math.cos(ang)
    is_hour = (m % 5 == 0)
    r = 0.0018 if is_hour else 0.0009
    depth = 0.0022
    bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=depth, location=(x, y, FONT_Z), vertices=10)
    tick = bpy.context.object
    tick.name = f"Tick_{m}"
    apply_mat(tick, black_mat)

# ============================================================
# 5) محور العقارب (قبة كروم صغيرة في المركز)
# ============================================================
bpy.ops.mesh.primitive_uv_sphere_add(radius=0.006, location=(0, 0, FONT_Z + 0.003), segments=24, ring_count=16)
hub = bpy.context.object
hub.name = "Hands_Hub"
hub.scale.z = 0.6
bpy.ops.object.transform_apply(scale=True)
apply_mat(hub, chrome_mat)

# ============================================================
# 6) العقارب (زاوية بالدرجات: صفر = 12، تزيد باتجاه دوران الساعة)
# ============================================================
def hand_outline(tail, length, base_w, mid_w, tip_w):
    mid = length * 0.82
    return [
        (-base_w, -tail), (base_w, -tail),
        (base_w, 0.0), (mid_w, mid), (0.0, length), (-mid_w, mid), (-base_w, 0.0),
    ]

HOUR_ANGLE = (10 + 10 / 60) / 12 * 360.0   # 10:10
MIN_ANGLE = (10 / 60) * 360.0
SEC_ANGLE = 18.0

hour_hand = flat_shape(
    "Hour_Hand", hand_outline(0.010, 0.050, 0.0060, 0.0035, 0.0016), 0.0035,
    (0, 0, FONT_Z + 0.001), black_mat, rot_z=-math.radians(HOUR_ANGLE))

minute_hand = flat_shape(
    "Minute_Hand", hand_outline(0.013, 0.074, 0.0050, 0.0026, 0.0012), 0.0032,
    (0, 0, FONT_Z + 0.0045), black_mat, rot_z=-math.radians(MIN_ANGLE))

second_outline = [(-0.0011, -0.020), (0.0011, -0.020), (0.0011, 0.078), (0.0, 0.084), (-0.0011, 0.078)]
second_hand = flat_shape(
    "Second_Hand", second_outline, 0.0018,
    (0, 0, FONT_Z + 0.007), red_hand_mat, rot_z=-math.radians(SEC_ANGLE))

bpy.ops.mesh.primitive_uv_sphere_add(radius=0.0022, location=(0, 0, FONT_Z + 0.0075))
pin = bpy.context.object
pin.name = "Center_Pin"
apply_mat(pin, chrome_mat)

# ============================================================
# 7) الأجراس (Bells) أعلى الساعة
# ============================================================
POST_GAP = 0.010  # فجوة صغيرة واضحة يملأها عمود كروم قصير يربط الجرس بجسم الساعة

def make_bell(x_off, radius=0.058):
    # جسم الساعة أسطوانة دائرية المقطع من الأمام (نصف قطرها R_CASE في مستوي X-Y المحلي)،
    # لذا سطحه الحقيقي عند إزاحة x_off عن المركز أخفض من R_CASE بمقدار محسوب من معادلة الدائرة،
    # وليس R_CASE مباشرة (هذا ما كان يجعل العمود معلّقًا فوق السطح بفجوة)
    case_top_y = math.sqrt(max(R_CASE ** 2 - x_off ** 2, 0.0))
    cut_y = case_top_y + POST_GAP      # حافة فتحة الجرس السفلية (نصف الكرة المفتوح يواجه الساعة)
    y = cut_y + radius * 0.22          # مركز الكرة
    z = CASE_DEPTH * 0.42
    bpy.ops.mesh.primitive_uv_sphere_add(radius=radius, location=(x_off, y, z), segments=48, ring_count=28)
    bell = bpy.context.object
    bell.name = f"Bell_{'L' if x_off < 0 else 'R'}"

    # قطع الجزء السفلي من الكرة (على محور Y = ارتفاع الساعة الفعلي بعد التدوير)
    # لنحصل على قبة الجرس مفتوحة من الأسفل، والفتحة (نصف الدائرة المفتوح) تواجه الساعة تمامًا
    bpy.ops.mesh.primitive_cube_add(size=1, location=(x_off, cut_y - 0.5, z))
    cutter = bpy.context.object
    cutter.scale = (radius * 3, 1.0, radius * 3)
    bpy.ops.object.transform_apply(scale=True)
    boolean_diff(bell, cutter)

    bpy.ops.object.modifier_add(type='BEVEL')
    bell.modifiers[-1].width = 0.0015
    shade_smooth_obj(bell)
    apply_mat(bell, red_mat)

    # حلقة كروم رفيعة عند حافة فتحة الجرس المفتوحة (تُظهر أن نصف الكرة مفتوح ومواجه للساعة)
    bpy.ops.mesh.primitive_torus_add(location=(x_off, cut_y, z), major_radius=radius * 0.975, minor_radius=0.0025, major_segments=48)
    rim = bpy.context.object
    rim.name = f"Bell_Rim_{'L' if x_off < 0 else 'R'}"
    rim.rotation_euler[0] = math.radians(90)
    apply_mat(rim, chrome_mat)

    # عمود كروم صغير يربط قاعدة الجرس بسطح جسم الساعة الحقيقي (المنحني) بلا أي فجوة معلّقة
    bpy.ops.mesh.primitive_cylinder_add(radius=0.0095, depth=POST_GAP, location=(x_off, case_top_y + POST_GAP / 2, z), vertices=24)
    post = bpy.context.object
    post.name = f"Bell_Post_{'L' if x_off < 0 else 'R'}"
    post.rotation_euler[0] = math.radians(90)
    shade_smooth_obj(post)
    apply_mat(post, chrome_mat)

    # مسمار/زر كروم قرب قمة الجرس (مائل قليلًا للأمام كما في الصورة المرجعية)
    screw_y = y + radius * 0.80
    screw_z = z + radius * 0.32
    bpy.ops.mesh.primitive_cylinder_add(radius=0.004, depth=0.013, location=(x_off, screw_y, screw_z))
    screw = bpy.context.object
    screw.name = f"Bell_Screw_{'L' if x_off < 0 else 'R'}"
    screw.rotation_euler[0] = math.radians(22)
    apply_mat(screw, chrome_mat)
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.0045, location=(x_off, screw_y + 0.003, screw_z + 0.008))
    cap = bpy.context.object
    apply_mat(cap, chrome_mat)

    return bell, (x_off, y + radius, z)

bell_l, top_l = make_bell(-0.075)
bell_r, top_r = make_bell(0.075)

# ============================================================
# 7-ب) دبوس التنبيه الصغير بين الجرسين (نحاسي، بسيط وقصير كما في الصورة المرجعية بالضبط)
# ============================================================
pin_bottom_y = R_CASE + 0.001
pin_height = 0.015
pin_z = CASE_DEPTH * 0.5

bpy.ops.mesh.primitive_cylinder_add(radius=0.0055, depth=pin_height,
                                     location=(0, pin_bottom_y + pin_height / 2, pin_z), vertices=20)
striker_pin = bpy.context.object
striker_pin.name = "Alarm_Pin"
striker_pin.rotation_euler[0] = math.radians(90)
bpy.ops.object.modifier_add(type='BEVEL')
striker_pin.modifiers[-1].width = 0.002
striker_pin.modifiers[-1].segments = 4
shade_smooth_obj(striker_pin)
apply_mat(striker_pin, gold_mat)

# ============================================================
# 8) المقبض العلوي (قوس كروم بين الجرسين)
# ============================================================
def build_handle():
    # نبني القوس كسلسلة نقاط على منحنى نصف-جيبي (Sine) بدل بيزيه بمقابض تلقائية،
    # لضمان قوس نظيف تمامًا بلا أي التواء (S-curve) عند نقاط الاتصال بالأجراس
    curve = bpy.data.curves.new("Handle_Curve", type='CURVE')
    curve.dimensions = '3D'
    curve.bevel_depth = 0.0045
    curve.bevel_resolution = 6
    spline = curve.splines.new('POLY')

    x_l, y_base_l, z_base_l = -0.050, top_l[1] - 0.004, top_l[2] + 0.010
    x_r, y_base_r, z_base_r = 0.050, top_r[1] - 0.004, top_r[2] + 0.010
    y_apex = max(y_base_l, y_base_r) + 0.052
    z_apex = (z_base_l + z_base_r) / 2 + 0.085

    n = 24
    spline.points.add(n)
    for i in range(n + 1):
        t = i / n
        s = math.sin(math.pi * t)  # 0 عند الطرفين، 1 عند القمة (منحنى ناعم بلا التواء)
        x = x_l + (x_r - x_l) * t
        y = (y_base_l + (y_base_r - y_base_l) * t) + (y_apex - (y_base_l + (y_base_r - y_base_l) * t)) * s
        z = (z_base_l + (z_base_r - z_base_l) * t) + (z_apex - (z_base_l + (z_base_r - z_base_l) * t)) * s
        spline.points[i].co = (x, y, z, 1.0)

    obj = bpy.data.objects.new("Handle", curve)
    bpy.context.collection.objects.link(obj)
    bpy.ops.object.select_all(action='DESELECT')
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.convert(target='MESH')
    obj = bpy.context.object
    shade_smooth_obj(obj)
    apply_mat(obj, chrome_mat)
    return obj

handle = build_handle()

# ============================================================
# 10) تجميع كل شيء وتدويره ليقف رأسيًا أمام الكاميرا
# ============================================================
bpy.ops.object.select_all(action='SELECT')
bpy.ops.object.empty_add(type='PLAIN_AXES', location=(0, 0, 0), radius=0.02)
root = bpy.context.object
root.name = "Clock_Root"

bpy.ops.object.select_all(action='DESELECT')
for obj in bpy.context.scene.objects:
    if obj != root and obj.parent is None:
        obj.select_set(True)
root.select_set(False)
bpy.context.view_layer.objects.active = root
bpy.ops.object.parent_set(type='OBJECT', keep_transform=True)

root.rotation_euler[0] = math.radians(90)
root.location.z = CLOCK_STAND_Z

# ============================================================
# 10-ب) الأرجل السفلية (كروم) — تُبنى بعد التدوير بإحداثيات العالم الحقيقية
# X = يمين/يسار، Y = العمق (سالب = ناحية الكاميرا)، Z = الارتفاع
# الساعة بعد التدوير: مركزها (0, -CASE_DEPTH/2, CLOCK_STAND_Z)، وجهها الأمامي عند y = -CASE_DEPTH
# ============================================================
from mathutils import Vector

def make_leg(side):
    # نقطة التثبيت مخفية داخل الهيكل، والقدم متمددة للخارج وللأمام كما في المرجع
    mount = Vector((side * 0.050, -CASE_DEPTH * 0.45, CLOCK_STAND_Z - R_CASE + 0.042))
    foot  = Vector((side * 0.105, -CASE_DEPTH * 1.05, 0.009))

    direction = foot - mount
    length = direction.length
    rot = direction.to_track_quat('Z', 'Y').to_euler()

    bpy.ops.mesh.primitive_cone_add(radius1=0.0085, radius2=0.0045, depth=length,
                                     location=(mount + foot) / 2, vertices=28)
    leg = bpy.context.object
    leg.name = f"Leg_{'L' if side < 0 else 'R'}"
    leg.rotation_euler = rot
    shade_smooth_obj(leg)
    apply_mat(leg, chrome_mat)

    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.0095, location=foot, segments=24, ring_count=14)
    ball = bpy.context.object
    ball.name = f"Foot_{'L' if side < 0 else 'R'}"
    ball.scale = (1.0, 1.0, 0.75)
    bpy.ops.object.transform_apply(scale=True)
    shade_smooth_obj(ball)
    apply_mat(ball, chrome_mat)
    return leg, ball

make_leg(-1)
make_leg(1)

# ============================================================
# 11) الأرضية + الخلفية (استوديو أبيض)
# ============================================================
bpy.ops.mesh.primitive_plane_add(size=4, location=(0, 0, 0))
floor = bpy.context.object
floor.name = "Floor"
apply_mat(floor, floor_mat)

bpy.ops.mesh.primitive_plane_add(size=4, location=(0, 1.2, 2.0))
backdrop = bpy.context.object
backdrop.name = "Backdrop"
backdrop.rotation_euler[0] = math.radians(90)
apply_mat(backdrop, floor_mat)

# ============================================================
# 12) الإضاءة (استديو ناعم)
# ============================================================
bpy.ops.object.light_add(type='AREA', location=(0.55, -0.75, CLOCK_STAND_Z + 0.35))
key = bpy.context.object
key.name = "Key_Light"
key.data.energy = 6.5
key.data.size = 1.0
key.rotation_euler = (math.radians(60), 0, math.radians(35))

bpy.ops.object.light_add(type='AREA', location=(-0.7, -0.4, CLOCK_STAND_Z + 0.15))
fill = bpy.context.object
fill.name = "Fill_Light"
fill.data.energy = 3
fill.data.size = 0.8
fill.rotation_euler = (math.radians(70), 0, math.radians(-50))

bpy.ops.object.light_add(type='AREA', location=(0.2, 0.6, CLOCK_STAND_Z + 0.4))
rim = bpy.context.object
rim.name = "Rim_Light"
rim.data.energy = 2.5
rim.data.size = 0.9
rim.rotation_euler = (math.radians(120), 0, math.radians(15))

bpy.ops.object.light_add(type='AREA', location=(0, -0.5, -0.1))
bottom_fill = bpy.context.object
bottom_fill.name = "Bottom_Fill"
bottom_fill.data.energy = 1.5
bottom_fill.data.size = 1.0
bottom_fill.rotation_euler = (math.radians(-100), 0, 0)

world = bpy.data.worlds.get("World") or bpy.data.worlds.new("World")
bpy.context.scene.world = world
world.use_nodes = True
bg = world.node_tree.nodes.get("Background")
if bg:
    bg.inputs[0].default_value = (0.92, 0.92, 0.92, 1)
    bg.inputs[1].default_value = 0.15

# ============================================================
# 13) الكاميرا
# ============================================================
bpy.ops.object.camera_add(location=(0.22, -1.05, 0.30),
                           rotation=(math.radians(87), 0, math.radians(13)))
cam = bpy.context.object
cam.name = "MainCamera"
cam.data.lens = 42
cam.data.dof.use_dof = False

bpy.context.scene.camera = cam

# ============================================================
# إعدادات الرندر + الحفظ + التصدير
# ============================================================
scene = bpy.context.scene
scene.view_settings.view_transform = 'Standard'
scene.render.engine = 'CYCLES'
scene.cycles.device = 'CPU'
scene.cycles.samples = 160
scene.cycles.use_denoising = True
scene.render.resolution_x = 1200
scene.render.resolution_y = 1500
scene.render.filepath = PNG_PATH
scene.render.image_settings.file_format = 'PNG'
scene.render.film_transparent = False

bpy.ops.wm.save_as_mainfile(filepath=BLEND_PATH)
bpy.ops.render.render(write_still=True)
bpy.ops.wm.save_as_mainfile(filepath=BLEND_PATH)

print("=== تم بناء ساعة المنبه + حفظ الملف + تصدير الصورة بنجاح ===")
print("BLEND:", BLEND_PATH)
print("PNG:", PNG_PATH)
