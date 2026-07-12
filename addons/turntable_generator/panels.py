import bpy

from .operators import is_turntable_ready


class OL_PT_turntable_panel(bpy.types.Panel):
    bl_label = "Product Turntable"
    bl_idname = "OL_PT_turntable_panel"
    bl_space_type = "VIEW_3D"
    bl_region_type = "UI"
    bl_category = "OLEITE"

    def draw(self, context):
        layout = self.layout
        layout.use_property_split = True
        layout.use_property_decorate = False

        settings = context.scene.ol_turntable
        setup_ready = is_turntable_ready(context.scene)

        animation = layout.box()
        animation.label(text="Animation", icon="ACTION")
        animation.prop(settings, "material_frames")
        animation.prop(settings, "orbit_frames")
        animation.prop(settings, "fps")

        output = layout.box()
        output.label(text="Output", icon="OUTPUT")
        output.prop(settings, "resolution")
        output.prop(settings, "output_directory")
        output.prop(settings, "output_name")
        output.prop(settings, "output_format")

        layout.separator()
        layout.operator(
            "ol.create_turntable",
            text="Rebuild Turntable" if setup_ready else "Build Turntable",
            icon="VIEW_CAMERA",
        )
        layout.operator("ol.render_turntable", icon="RENDER_ANIMATION")

        if setup_ready:
            total_frames = settings.material_frames + settings.orbit_frames
            duration = total_frames / settings.fps
            layout.label(
                text=f"{total_frames} frames · {duration:.1f} seconds",
                icon="CHECKMARK",
            )
            layout.label(text="Rebuild after changing setup settings", icon="INFO")
        else:
            layout.label(text="Select meshes, then build the setup", icon="INFO")


class OL_PT_turntable_advanced(bpy.types.Panel):
    bl_label = "Advanced"
    bl_idname = "OL_PT_turntable_advanced"
    bl_parent_id = "OL_PT_turntable_panel"
    bl_options = {"DEFAULT_CLOSED"}
    bl_space_type = "VIEW_3D"
    bl_region_type = "UI"
    bl_category = "OL"

    def draw(self, context):
        layout = self.layout
        layout.use_property_split = True
        layout.use_property_decorate = False
        settings = context.scene.ol_turntable

        camera = layout.box()
        camera.label(text="Camera", icon="CAMERA_DATA")
        camera.prop(settings, "camera_lens")
        camera.prop(settings, "camera_elevation")
        camera.prop(settings, "camera_margin")

        lighting = layout.box()
        lighting.label(text="Lighting", icon="LIGHT")
        lighting.prop(settings, "environment_strength")
        lighting.prop(settings, "light_strength")

        render = layout.box()
        render.label(text="Render", icon="RENDER_STILL")
        render.prop(settings, "samples")
        render.prop(settings, "use_denoising")
        render.prop(settings, "overwrite")


classes = (
    OL_PT_turntable_panel,
    OL_PT_turntable_advanced,
)


def register():
    for cls in classes:
        bpy.utils.register_class(cls)


def unregister():
    for cls in reversed(classes):
        bpy.utils.unregister_class(cls)
