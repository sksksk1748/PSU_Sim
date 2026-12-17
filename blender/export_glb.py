"""Export an edited .blend to the web app's GLB, with the same settings as the build scripts.

From a terminal (writes models/<blend name>.glb):
    blender -b blender/dc52.blend --python blender/export_glb.py
    blender -b blender/dc52.blend --python blender/export_glb.py -- models/dc52.glb
    blender -b blender/dc52.blend --python blender/export_glb.py -- out.glb nodraco   (no Draco compression)
Inside Blender: open the .blend, Scripting tab > Open > export_glb.py > Run Script.
The open scene is left as it was (render rig and preview images are only switched off during the export).
"""
import bpy, sys, os

HERE = os.path.dirname(bpy.data.filepath) or os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from lib import core as C  # noqa: E402

args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
draco = 'nodraco' not in args          # 'nodraco': plain GLB, for hosts that can't load the Draco decoder
args = [a for a in args if a != 'nodraco']
name = os.path.splitext(os.path.basename(bpy.data.filepath))[0]
out = os.path.abspath(args[0]) if args else os.path.join(os.path.dirname(HERE), 'models', name + '.glb')
size = C.export_clean(out, draco=draco)
print('exported %s (%.2f MB)' % (out, size / 1e6))
