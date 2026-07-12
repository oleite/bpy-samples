import math

import bpy
from mathutils import Vector

from oli import get_world_bounds

SETUP_KEY = "ol_turntable_ready"


COLLECTION_NAME = "ol Turntable"
WORLD_NAME = "ol Turntable World"
GROUND_MATERIAL_NAME = "ol Turntable Ground"
MARKER_PREFIX = "ol Turntable - "


CAMERA_NAME = "ol Turntable Camera"
CAMERA_XFORM_NAME = "ol Turntable Camera Transform"
LIGHT_XFORM_NAME = "ol Turntable Light Transform"
TARGET_NAME = "ol Turntable Target"
GROUND_NAME = "ol Turntable Ground"

ENV_COLOR = (0.5, 0.5, 0.5, 1.0)

# Positions, which are multiplied later by the selected assets size (alongside energy)
LIGHTS = (
    ("ol Turntable Key", (-3.0, -4.0, 4.0), 1000.0, 2.5),
    ("ol Turntable Fill", (4.0, -2.0, 2.0), 350.0, 3.5),
    ("ol Turntable Rim", (2.0, 3.0, 4.0), 800.0, 2.0),
)


class TurntableBuilder:
    def __init__(self, context, objects):
        self.context = context
        self.scene = context.scene
        self.settings = self.scene.ol_turntable
        self.objects = objects
        self.collection = None

        bounds_min, bounds_max = get_world_bounds(objects)
        self.bounds_min = Vector(bounds_min)
        self.bounds_max = Vector(bounds_max)
        self.center = (self.bounds_min + self.bounds_max) * 0.5
        self.size = max(max(self.bounds_max - self.bounds_min), 0.1)
        self.floor_z = self.bounds_min.z - self.size * 0.002

    def build(self):
        self.remove_old_setup()
        self.configure_scene()

        self.collection = bpy.data.collections.new(COLLECTION_NAME)
        self.scene.collection.children.link(self.collection)

        target = self.create_empty(TARGET_NAME, self.center, "SPHERE", self.size * 0.05)
        camera_orbit = self.create_empty(
            CAMERA_XFORM_NAME,
            self.center,
            "CIRCLE",
            self.size * 0.35,
        )
        light_orbit = self.create_empty(
            LIGHT_XFORM_NAME,
            Vector(),
            "CIRCLE",
            self.size * 0.45,
        )
        light_orbit.parent = camera_orbit

        self.create_camera(camera_orbit, target)
        self.create_lights(light_orbit, target)
        self.create_ground()
        self.create_world()
        self.create_animation(camera_orbit, light_orbit)

        self.scene[SETUP_KEY] = True
        self.scene.frame_set(self.scene.frame_start)
        self.context.view_layer.update()

    def remove_old_setup(self):
        collection = bpy.data.collections.get(COLLECTION_NAME)
        if collection:
            for obj in list(collection.objects):
                data = obj.data
                bpy.data.objects.remove(obj, do_unlink=True)

                if data and data.users == 0:
                    if isinstance(data, bpy.types.Mesh):
                        bpy.data.meshes.remove(data)
                    elif isinstance(data, bpy.types.Camera):
                        bpy.data.cameras.remove(data)
                    elif isinstance(data, bpy.types.Light):
                        bpy.data.lights.remove(data)

            bpy.data.collections.remove(collection)

        if self.scene.world and self.scene.world.name == WORLD_NAME:
            world = self.scene.world
            self.scene.world = None
            if world.users == 0:
                bpy.data.worlds.remove(world)

        material = bpy.data.materials.get(GROUND_MATERIAL_NAME)
        if material and material.users == 0:
            bpy.data.materials.remove(material)

        for marker in list(self.scene.timeline_markers):
            if marker.name.startswith(MARKER_PREFIX):
                self.scene.timeline_markers.remove(marker)

        self.scene[SETUP_KEY] = False

    def configure_scene(self):
        scene = self.scene
        settings = self.settings

        scene.render.engine = "CYCLES"
        scene.render.resolution_x = settings.resolution
        scene.render.resolution_y = settings.resolution
        scene.render.resolution_percentage = 100
        scene.render.fps = settings.fps
        scene.render.film_transparent = False
        scene.render.use_file_extension = True
        scene.render.use_overwrite = settings.overwrite

        scene.cycles.samples = settings.samples
        scene.cycles.preview_samples = min(settings.samples, 32)
        scene.cycles.use_denoising = settings.use_denoising
        scene.cycles.use_preview_denoising = settings.use_denoising

        scene.view_settings.view_transform = "AgX"
        scene.view_settings.exposure = 0.0
        scene.view_settings.gamma = 1.0

    def create_empty(self, name, location, display_type, display_size):
        obj = bpy.data.objects.new(name, None)
        self.collection.objects.link(obj)
        obj.location = location
        obj.empty_display_type = display_type
        obj.empty_display_size = display_size
        obj.show_in_front = True
        return obj

    def add_track_constraint(self, obj, target):
        constraint = obj.constraints.new("TRACK_TO")
        constraint.target = target
        constraint.track_axis = "TRACK_NEGATIVE_Z"
        constraint.up_axis = "UP_Y"

    def create_camera(self, parent, target):
        camera_data = bpy.data.cameras.new(CAMERA_NAME)
        camera_data.lens = self.settings.camera_lens
        camera_data.sensor_width = 36.0
        camera_data.sensor_height = 36.0

        camera = bpy.data.objects.new(CAMERA_NAME, camera_data)
        self.collection.objects.link(camera)
        camera.parent = parent
        self.add_track_constraint(camera, target)

        distance = self.size * 2.5 * self.settings.camera_margin
        elevation = self.settings.camera_elevation
        camera.location = (
            0.0,
            -math.cos(elevation) * distance,
            math.sin(elevation) * distance,
        )
        camera_data.clip_start = max(self.size * 0.002, 0.001)
        camera_data.clip_end = max(distance + self.size * 20.0, 100.0)
        self.scene.camera = camera

    def create_lights(self, parent, target):
        for name, position, energy, area_size in LIGHTS:
            light_data = bpy.data.lights.new(name, "AREA")
            light_data.shape = "DISK"
            light_data.energy = energy * self.size * self.settings.light_strength
            light_data.size = area_size * self.size

            light = bpy.data.objects.new(name, light_data)
            self.collection.objects.link(light)
            light.parent = parent
            light.location = Vector(position) * self.size
            self.add_track_constraint(light, target)

    def create_ground(self):
        material = bpy.data.materials.new(GROUND_MATERIAL_NAME)
        material.use_nodes = True
        material.diffuse_color = ENV_COLOR

        principled = material.node_tree.nodes.get("Principled BSDF")
        principled.inputs["Base Color"].default_value = ENV_COLOR
        principled.inputs["Roughness"].default_value = 1.0

        mesh = bpy.data.meshes.new(GROUND_NAME)
        mesh.from_pydata(
            ((-1, -1, 0), (1, -1, 0), (1, 1, 0), (-1, 1, 0)),
            (),
            ((0, 1, 2, 3),),
        )
        mesh.materials.append(material)

        ground = bpy.data.objects.new(GROUND_NAME, mesh)
        self.collection.objects.link(ground)
        ground.location = (self.center.x, self.center.y, self.floor_z)
        ground.scale = (self.size * 20.0, self.size * 20.0, 1.0)
        ground.is_shadow_catcher = True

    def create_world(self):
        world = bpy.data.worlds.new(WORLD_NAME)
        world.use_nodes = True

        background = world.node_tree.nodes.get("Background")
        background.inputs["Color"].default_value = ENV_COLOR
        background.inputs["Strength"].default_value = self.settings.environment_strength
        self.scene.world = world

    def create_animation(self, camera_orbit, light_orbit):
        material_frames = self.settings.material_frames
        orbit_frames = self.settings.orbit_frames
        orbit_start = material_frames + 1

        self.scene.frame_start = 1
        self.scene.frame_end = material_frames + orbit_frames

        # The lights rotate first
        self.add_rotation_driver(
            light_orbit,
            f"({math.tau} * (frame - 1) / {material_frames}) "
            f"if frame < {orbit_start} else 0",
        )

        # Then the shared parent rotates the camera and lights together
        self.add_rotation_driver(
            camera_orbit,
            f"0 if frame < {orbit_start} else "
            f"({math.tau} * (frame - {orbit_start}) / {orbit_frames})",
        )

        self.scene.timeline_markers.new(
            f"{MARKER_PREFIX}Material Sweep",
            frame=1,
        )
        self.scene.timeline_markers.new(
            f"{MARKER_PREFIX}Camera Orbit",
            frame=orbit_start,
        )

    def add_rotation_driver(self, obj, expression):
        obj.rotation_mode = "XYZ"
        driver = obj.driver_add("rotation_euler", 2).driver
        driver.type = "SCRIPTED"
        driver.expression = expression
