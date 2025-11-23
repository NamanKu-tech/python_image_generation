import bpy
import subprocess
import random
import os
import math
import sys
# ===============================
# CONFIG
# ===============================
OUTPUT_DIR = "//renders"      # relative to .blend or current dir
NUM_SCENES = 10000               # number of images to generate
RES_X, RES_Y = 400, 340
PHYS_FRAMES = 70              # how long to simulate

# ===============================
# STYLE PRESETS (BRIGHT, COHESIVE)
# ===============================
STYLE_PRESETS = [
    {
        "name": "vibrant_teal_magenta",
        "bg_color_left":  (0.03, 0.10, 0.25, 1.0),    # deep teal
        "bg_color_right": (0.55, 0.05, 0.60, 1.0),    # magenta-purple
        "palette": [
            (0.10, 0.90, 1.00, 1.0),  # bright electric teal
            (1.00, 0.30, 0.80, 1.0),  # neon pink
            (0.40, 0.10, 1.00, 1.0),  # violet
            (0.95, 0.65, 0.10, 1.0),  # rich orange
            (0.20, 1.00, 0.60, 1.0),  # aqua green
        ],
        "lights": [
            {"type": "AREA", "color": (0.8, 0.9, 1.0), "energy": 2600.0, "pos": (7, -5, 8)},
            {"type": "AREA", "color": (1.0, 0.40, 0.7), "energy": 2200.0, "pos": (-6, 4, 7)},
        ],
    },

    {
        "name": "sunset_orange_cyan",
        "bg_color_left":  (0.05, 0.05, 0.10, 1.0),    # dark blue
        "bg_color_right": (0.95, 0.45, 0.10, 1.0),    # bright orange
        "palette": [
            (0.90, 0.55, 0.10, 1.0), # deep orange
            (0.05, 0.75, 0.95, 1.0), # cyan
            (1.00, 0.85, 0.40, 1.0), # pastel yellow-orange
            (0.15, 0.25, 0.95, 1.0), # royal blue
            (0.65, 0.15, 0.95, 1.0), # purple-magenta
        ],
        "lights": [
            {"type": "AREA", "color": (1.0, 0.9, 0.6), "energy": 2500.0, "pos": (8, -4, 8)},
            {"type": "POINT", "color": (0.3, 0.8, 1.0), "energy": 1400.0, "pos": (-5, 4, 6)},
        ],
    },

    {
        "name": "hyper_blue_pink",
        "bg_color_left":  (0.02, 0.05, 0.15, 1.0),   # deep royal blue
        "bg_color_right": (0.70, 0.10, 0.40, 1.0),   # hot pink-purple
        "palette": [
            (0.25, 0.60, 1.00, 1.0), # electric blue
            (1.00, 0.25, 0.55, 1.0), # hot pink
            (0.20, 1.00, 0.85, 1.0), # mint
            (1.00, 0.65, 0.10, 1.0), # golden orange
            (0.55, 0.25, 1.00, 1.0), # neon purple
        ],
        "lights": [
            {"type": "AREA", "color": (0.7, 0.8, 1.0), "energy": 3000.0, "pos": (6, -6, 9)},
            {"type": "AREA", "color": (1.0, 0.35, 0.6), "energy": 2400.0, "pos": (-6, 3, 8)},
        ],
    },
]



def choose_style(scene_index: int):
    # You can make this depend on scene_index if you want deterministic patterns.
    return random.choice(STYLE_PRESETS)


# ===============================
# BASIC SCENE HELPERS
# ===============================

def ensure_camera():
    scene = bpy.context.scene
    cams = [o for o in scene.objects if o.type == 'CAMERA']
    if cams:
        cam = cams[0]
    else:
        cam_data = bpy.data.cameras.new("Camera")
        cam = bpy.data.objects.new("Camera", cam_data)
        scene.collection.objects.link(cam)
        scene.camera = cam

    cam.location = (0.0, -14.0, 8.0)
    cam.rotation_euler = (math.radians(60), 0.0, 0.0)
    scene.camera = cam


def clear_scene_keep_camera():
    scene = bpy.context.scene
    ensure_camera()
    cam = scene.camera

    for obj in list(scene.objects):
        if obj is cam:
            continue
        bpy.data.objects.remove(obj, do_unlink=True)

    # remove unused meshes/materials/lights
    for block in (bpy.data.meshes, bpy.data.materials, bpy.data.lights, bpy.data.curves):
        for datablock in list(block):
            if datablock.users == 0:
                block.remove(datablock)


# ===============================
# WORLD / BACKGROUND
# ===============================

def setup_world_gradient(style: dict):
    scene = bpy.context.scene
    if scene.world is None:
        scene.world = bpy.data.worlds.new("World")

    world = scene.world
    world.use_nodes = True
    nodes = world.node_tree.nodes
    links = world.node_tree.links

    for n in nodes:
        nodes.remove(n)

    tex_coord = nodes.new(type="ShaderNodeTexCoord")
    mapping = nodes.new(type="ShaderNodeMapping")
    gradient = nodes.new(type="ShaderNodeTexGradient")
    color_ramp = nodes.new(type="ShaderNodeValToRGB")
    bg = nodes.new(type="ShaderNodeBackground")
    output = nodes.new(type="ShaderNodeOutputWorld")

    tex_coord.location = (-800, 0)
    mapping.location = (-600, 0)
    gradient.location = (-400, 0)
    color_ramp.location = (-200, 0)
    bg.location = (0, 0)
    output.location = (200, 0)

    gradient.gradient_type = 'LINEAR'

    # style colours
    color_ramp.color_ramp.elements[0].position = 0.0
    color_ramp.color_ramp.elements[0].color = style["bg_color_left"]
    color_ramp.color_ramp.elements[1].position = 1.0
    color_ramp.color_ramp.elements[1].color = style["bg_color_right"]

    links.new(tex_coord.outputs["Generated"], mapping.inputs["Vector"])
    links.new(mapping.outputs["Vector"], gradient.inputs["Vector"])
    links.new(gradient.outputs["Fac"], color_ramp.inputs["Fac"])
    links.new(color_ramp.outputs["Color"], bg.inputs["Color"])
    links.new(bg.outputs["Background"], output.inputs["Surface"])

    bg.inputs["Strength"].default_value = 1.4


# ===============================
# LIGHTS
# ===============================

def add_lights_for_style(style: dict):
    scene = bpy.context.scene

    # remove old lights
    for obj in list(scene.objects):
        if obj.type == 'LIGHT':
            bpy.data.lights.remove(obj.data, do_unlink=True)

    for spec in style["lights"]:
        light_data = bpy.data.lights.new(name="Light", type=spec["type"])
        light_obj = bpy.data.objects.new(name="Light", object_data=light_data)
        scene.collection.objects.link(light_obj)

        light_obj.location = spec["pos"]
        light_data.energy = spec["energy"]
        light_data.color = spec["color"]
        if spec["type"] == "AREA":
            light_data.shape = 'SQUARE'
            light_data.size = 6.0


# ===============================
# MATERIALS
# ===============================

def jitter_color(base_color):
    c = list(base_color)
    for i in range(3):
        c[i] = max(0.0, min(1.0, c[i] + random.uniform(-0.10, 0.10)))
    return tuple(c)


def get_style_color(style: dict):
    return jitter_color(random.choice(style["palette"]))


def create_random_material(style: dict):
    mat = bpy.data.materials.new(name="ShapeMat")
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links

    for n in nodes:
        nodes.remove(n)

    bsdf = nodes.new(type="ShaderNodeBsdfPrincipled")
    bsdf.location = (0, 0)
    output = nodes.new(type="ShaderNodeOutputMaterial")
    output.location = (200, 0)
    links.new(bsdf.outputs["BSDF"], output.inputs["Surface"])

    col = get_style_color(style)
    bsdf.inputs["Base Color"].default_value = col
    bsdf.inputs["Roughness"].default_value = random.uniform(0.25, 0.7)
    bsdf.inputs["Metallic"].default_value = random.uniform(0.1, 0.7)

    return mat


def create_ground_material(style: dict):
    mat = bpy.data.materials.new(name="GroundMat")
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links

    for n in nodes:
        nodes.remove(n)

    bsdf = nodes.new(type="ShaderNodeBsdfPrincipled")
    output = nodes.new(type="ShaderNodeOutputMaterial")
    bsdf.location = (0, 0)
    output.location = (200, 0)
    links.new(bsdf.outputs["BSDF"], output.inputs["Surface"])

    # darker version of a palette colour
    col = list(get_style_color(style))
    for i in range(3):
        col[i] *= 0.25
    bsdf.inputs["Base Color"].default_value = tuple(col)
    bsdf.inputs["Roughness"].default_value = 0.6
    bsdf.inputs["Metallic"].default_value = 0.1

    return mat


# ===============================
# GEOMETRY / OBJECTS
# ===============================

def add_ground_plane(scene, style: dict):
    bpy.ops.mesh.primitive_plane_add(size=1.0, location=(0.0, 0.0, 0.0))
    plane = scene.objects.active if hasattr(scene.objects, "active") else bpy.context.active_object
    if plane is None:
        plane = bpy.context.active_object

    plane.scale = (18.0, 18.0, 1.0)
    plane.name = "Ground"

    mat = create_ground_material(style)
    plane.data.materials.append(mat)

    bpy.ops.rigidbody.object_add()
    plane.rigid_body.type = 'PASSIVE'
    plane.rigid_body.friction = 0.8
    plane.rigid_body.restitution = 0.1

    return plane


def add_shape_mesh(shape_type: str, location, scale_factor):
    if shape_type == "CUBE":
        bpy.ops.mesh.primitive_cube_add(location=location)
    elif shape_type == "SPHERE":
        bpy.ops.mesh.primitive_uv_sphere_add(location=location, segments=32, ring_count=16)
    elif shape_type == "ICO":
        bpy.ops.mesh.primitive_ico_sphere_add(location=location, subdivisions=3)
    elif shape_type == "CYLINDER":
        bpy.ops.mesh.primitive_cylinder_add(location=location, vertices=32)
    elif shape_type == "CONE":
        bpy.ops.mesh.primitive_cone_add(location=location, vertices=32)
    elif shape_type == "TORUS":
        bpy.ops.mesh.primitive_torus_add(location=location, major_segments=36, minor_segments=18)
    else:
        bpy.ops.mesh.primitive_uv_sphere_add(location=location, segments=24, ring_count=12)

    obj = bpy.context.active_object

    # non-uniform scale for visual irregularity
    sx = scale_factor * random.uniform(0.7, 1.5)
    sy = scale_factor * random.uniform(0.7, 1.5)
    sz = scale_factor * random.uniform(0.7, 1.5)
    obj.scale = (sx, sy, sz)

    # random rotation
    obj.rotation_euler = (
        random.uniform(0, 2 * math.pi),
        random.uniform(0, 2 * math.pi),
        random.uniform(0, 2 * math.pi),
    )

    return obj


def add_random_shape(scene, style: dict):
    # Bias: more small objects, fewer large
    size_choice = random.random()
    if size_choice < 0.6:
        scale_factor = random.uniform(0.25, 0.55)
    elif size_choice < 0.9:
        scale_factor = random.uniform(0.55, 1.0)
    else:
        scale_factor = random.uniform(1.0, 1.5)

    # Spawn above ground so physics can drop them
    x = random.uniform(-7.0, 7.0)
    y = random.uniform(-1.0, 6.0)
    z = random.uniform(3.0, 8.0)

    shape_type = random.choice(["CUBE", "SPHERE", "ICO", "CYLINDER", "CONE", "TORUS"])
    obj = add_shape_mesh(shape_type, (x, y, z), scale_factor)

    mat = create_random_material(style)
    obj.data.materials.append(mat)

    bpy.ops.rigidbody.object_add()
    obj.rigid_body.type = 'ACTIVE'
    obj.rigid_body.mass = random.uniform(0.5, 4.0)
    obj.rigid_body.friction = random.uniform(0.2, 0.8)
    obj.rigid_body.restitution = random.uniform(0.0, 0.4)
    obj.rigid_body.angular_damping = random.uniform(0.0, 0.2)
    obj.rigid_body.linear_damping = random.uniform(0.0, 0.2)


def add_random_shapes(scene, style: dict, count: int):
    for _ in range(count):
        add_random_shape(scene, style)


# ===============================
# PHYSICS
# ===============================

def ensure_rigidbody_world(scene):
    if scene.rigidbody_world is None:
        bpy.ops.rigidbody.world_add()
    # API changed in 4.x; avoid touching missing attributes.


def simulate_physics(scene, frames: int):
    scene.frame_start = 1
    scene.frame_end = frames
    scene.frame_set(1)

    # Stepping the timeline lets Blender run the rigid body sim.
    for f in range(1, frames + 1):
        scene.frame_set(f)


# ===============================
# RENDER SETUP
# ===============================

def setup_render(scene, filepath: str):
    scene.render.engine = 'CYCLES'
    scene.render.filepath = filepath
    scene.render.image_settings.file_format = 'PNG'
    scene.render.resolution_x = RES_X
    scene.render.resolution_y = RES_Y
    scene.render.resolution_percentage = 100

    # Cycles samples; tweak if too slow
    scene.cycles.samples = 64
    scene.cycles.use_adaptive_sampling = True


# ===============================
# MAIN BUILD + RENDER LOOP
# ===============================

def build_scene_and_render(scene_index: int, out_dir: str):
    print(f"--- Building scene {scene_index + 1}/{NUM_SCENES} ---")
    scene = bpy.context.scene
    clear_scene_keep_camera()
    ensure_camera()

    style = choose_style(scene_index)

    setup_world_gradient(style)
    add_lights_for_style(style)
    add_ground_plane(scene, style)

    # Many objects: images with more objects look better for your use case
    num_shapes = random.randint(120, 180)
    add_random_shapes(scene, style, num_shapes)

    ensure_rigidbody_world(scene)
    simulate_physics(scene, PHYS_FRAMES)
    scene.frame_set(PHYS_FRAMES)

    filepath = os.path.join(out_dir, f"scene_{scene_index:04d}.png")
    setup_render(scene, filepath)
    bpy.ops.render.render(write_still=True)


START_INDEX = 688
END_INDEX   = 10000
WORKERS     = 8   # choose between 5–10


def run_worker(start, end):
    """Launch a blender worker to render scenes[start, end)."""
    env = os.environ.copy()
    env["SCENE_START"] = str(start)
    env["SCENE_END"]   = str(end)

    return subprocess.Popen([
        sys.executable,
        "--background",
        "--python",
        __file__
    ], env=env)


START_INDEX = 688
END_INDEX   = 10000
WORKERS     = 8   # 5–10 is fine


def run_worker(start, end):
    """Launch a blender worker to render scenes [start, end)."""
    env = os.environ.copy()
    env["SCENE_START"] = str(start)
    env["SCENE_END"]   = str(end)

    # Call the Blender binary, not Python
    cmd = [
        "blender",              # assumes `blender` is on PATH
        "-b",
        "-P", os.path.abspath(__file__)
    ]
    return subprocess.Popen(cmd, env=env)


def main_master():
    total = END_INDEX - START_INDEX
    chunk = math.ceil(total / WORKERS)

    print(f"MASTER: generating scenes {START_INDEX} → {END_INDEX-1}")
    print(f"Splitting into {WORKERS} workers, chunk size = {chunk}")

    workers = []
    for i in range(WORKERS):
        s = START_INDEX + i * chunk
        e = min(s + chunk, END_INDEX)
        if s >= END_INDEX:
            break

        print(f"  Worker {i}: scenes {s} → {e-1}")
        workers.append(run_worker(s, e))

    for p in workers:
        p.wait()

    print("MASTER: all workers completed.")


if __name__ == "__main__":
    # Worker mode if env vars present
    s = os.getenv("SCENE_START")
    e = os.getenv("SCENE_END")

    if s and e:
        s = int(s)
        e = int(e)
        print(f"WORKER: rendering scenes {s} → {e-1}")

        out_dir = bpy.path.abspath(OUTPUT_DIR)
        os.makedirs(out_dir, exist_ok=True)

        for idx in range(s, e):
            build_scene_and_render(idx, out_dir)

        sys.exit(0)

    # Otherwise: master mode
    main_master()