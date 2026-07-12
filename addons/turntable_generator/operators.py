import math
import os

import bpy
from bpy.props import *

from .turntable_builder import TurntableBuilder, SETUP_KEY, COLLECTION_NAME


class OL_PG_turntable_settings(bpy.types.PropertyGroup):
    material_frames: IntProperty(
        name="Fixed Frames",
        description="Frame count to have a fixed camera and rotating lights",
        default=48,
        min=4,
        soft_max=240,
    )
    orbit_frames: IntProperty(
        name="Rotating Frames",
        description="Frame count to have the camera and lights orbiting together",
        default=48,
        min=4,
        soft_max=240,
    )
    fps: IntProperty(
        name="Frame Rate",
        default=24,
        min=1,
        max=240,
    )
    resolution: IntProperty(
        name="Resolution",
        description="Square output resolution",
        default=1024,
        min=64,
        max=16384,
        subtype="PIXEL",
    )
    camera_lens: FloatProperty(
        name="Lens",
        default=70.0,
        min=20.0,
        max=200.0,
        subtype="DISTANCE_CAMERA",
        unit="CAMERA",
    )
    camera_elevation: FloatProperty(
        name="Elevation",
        default=math.radians(5.0),
        min=0.0,
        max=math.radians(45.0),
        subtype="ANGLE",
        unit="ROTATION",
    )
    camera_margin: FloatProperty(
        name="Frame Margin",
        default=1.01,
        min=0.01,
        max=2.00,
        precision=2,
    )
    environment_strength: FloatProperty(
        name="Environment Strength",
        default=0.2,
        min=0.0,
        max=10.0,
        soft_max=2.0,
    )
    light_strength: FloatProperty(
        name="Light Strength",
        default=0.2,
        min=0.0,
        max=10.0,
        soft_max=3.0,
    )
    samples: IntProperty(
        name="Sample count",
        default=64,
        min=1,
        max=4096,
    )
    use_denoising: BoolProperty(
        name="Denoise",
        default=True,
    )
    output_directory: StringProperty(
        name="Output Directory",
        default="//turntable/",
        subtype="DIR_PATH",
    )
    output_name: StringProperty(
        name="Output Name",
        default="turntable",
    )
    output_format: EnumProperty(
        name="Format",
        items=(
            ("PNG", "PNG Sequence", "Render a PNG image sequence"),
            ("FFMPEG", "MP4 / H.264", "Render an MP4 video"),
        ),
        default="PNG",
    )
    overwrite: BoolProperty(
        name="Overwrite if Existing",
        default=False,
    )


class OL_OT_create_turntable(bpy.types.Operator):
    bl_idname = "ol.create_turntable"
    bl_label = "Build Turntable"
    bl_description = "Build a simple product turntable for Cycles"
    bl_options = {"REGISTER", "UNDO"}

    @classmethod
    def poll(cls, context):
        return any(obj.type == "MESH" for obj in context.selected_objects)

    def execute(self, context):
        objects = [obj for obj in context.selected_objects if obj.type == "MESH"]
        TurntableBuilder(context, objects).build()

        if context.area and context.area.type == "VIEW_3D":
            context.area.spaces.active.region_3d.view_perspective = "CAMERA"

        frame_count = context.scene.frame_end - context.scene.frame_start + 1
        self.report({"INFO"}, f"Built turntable! ({frame_count} frames)")
        return {"FINISHED"}


class OL_OT_render_turntable(bpy.types.Operator):
    bl_idname = "ol.render_turntable"
    bl_label = "Render Turntable"
    bl_description = "Render the current turntable animation"
    bl_options = {"REGISTER"}

    @classmethod
    def poll(cls, context):
        return is_turntable_ready(context.scene)

    def execute(self, context):
        scene = context.scene
        settings = scene.ol_turntable
        output_directory = bpy.path.abspath(settings.output_directory)
        output_name = bpy.path.clean_name(settings.output_name.strip()) or "turntable"

        os.makedirs(output_directory, exist_ok=True)
        scene.render.use_overwrite = settings.overwrite

        if settings.output_format == "PNG":
            scene.render.image_settings.file_format = "PNG"
            scene.render.image_settings.color_mode = "RGB"
            scene.render.image_settings.color_depth = "8"
            scene.render.filepath = os.path.join(output_directory, output_name + "_")
        else:
            scene.render.image_settings.file_format = "FFMPEG"
            scene.render.image_settings.color_mode = "RGB"
            scene.render.ffmpeg.format = "MPEG4"
            scene.render.ffmpeg.codec = "H264"
            scene.render.ffmpeg.constant_rate_factor = "MEDIUM"
            scene.render.ffmpeg.audio_codec = "NONE"
            scene.render.filepath = os.path.join(output_directory, output_name)

        current_frame = scene.frame_current
        try:
            bpy.ops.render.render(animation=True)
        finally:
            scene.frame_set(current_frame)

        self.report({"INFO"}, f"Rendered turntable to {output_directory}")
        return {"FINISHED"}



def is_turntable_ready(scene):
    collection = bpy.data.collections.get(COLLECTION_NAME)
    if not scene.get(SETUP_KEY) or not collection:
        return False
    return True


classes = (
    OL_PG_turntable_settings,
    OL_OT_create_turntable,
    OL_OT_render_turntable,
)


def register():
    for cls in classes:
        bpy.utils.register_class(cls)

    # For persistence etc
    bpy.types.Scene.ol_turntable = PointerProperty(type=OL_PG_turntable_settings)


def unregister():
    if hasattr(bpy.types.Scene, "ol_turntable"):
        del bpy.types.Scene.ol_turntable

    for cls in reversed(classes):
        bpy.utils.unregister_class(cls)
