bl_info = {
    "name": "oleite: Turntable Generator",
    "author": "Gabriel Leite",
    "version": (0, 1, 0),
    "blender": (5, 1, 2),
    "location": "View3D > Sidebar > oleite",
    "description": "Creates a turntable setup for the selected objects",
    "category": "3D View",
}

from . import operators
from . import panels

modules = (
    operators,
    panels,
)


def register() -> None:
    for module in modules:
        module.register()


def unregister() -> None:
    for module in reversed(modules):
        module.unregister()
