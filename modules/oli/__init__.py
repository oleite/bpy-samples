import bpy
from mathutils import Vector


def get_world_bounds(objects):
    if len(objects) == 0:
        return

    world_corners = [
        obj.matrix_world @ Vector(corner) for obj in objects for corner in obj.bound_box
    ]

    minimum = Vector(
        (
            min(point.x for point in world_corners),
            min(point.y for point in world_corners),
            min(point.z for point in world_corners),
        )
    )

    maximum = Vector(
        (
            max(point.x for point in world_corners),
            max(point.y for point in world_corners),
            max(point.z for point in world_corners),
        )
    )

    return minimum, maximum
