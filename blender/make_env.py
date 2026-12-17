"""Write the web app's studio environment light: Blender's bundled studio HDRI (CC0, Poly Haven),
encoded as an RGBM PNG (three.js RGBMLoader, max range 64) so it is a plain image file.

Run:  blender -b --factory-startup --python blender/make_env.py
Writes models/studio_env.png.
"""
import bpy, os
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(os.path.dirname(HERE), 'models', 'studio_env.png')
RANGE = 64.0
SRC = os.path.join(os.path.dirname(bpy.app.binary_path), '%d.%d' % bpy.app.version[:2],
                   'datafiles', 'studiolights', 'world', 'studio.exr')

src = bpy.data.images.load(SRC)
w, h = src.size
px = np.empty(w * h * 4, dtype=np.float32)
src.pixels.foreach_get(px)
rgb = px.reshape(-1, 4)[:, :3].astype(np.float64)            # scene-linear
m = np.clip(rgb.max(axis=1) / RANGE, 1e-6, 1.0)
m = np.ceil(m * 255.0) / 255.0
enc = np.clip(rgb / (m[:, None] * RANGE), 0.0, 1.0)
out = np.concatenate([enc, m[:, None]], axis=1).astype(np.float32).ravel()

img = bpy.data.images.new('studio_env', w, h, alpha=True, float_buffer=False)
img.colorspace_settings.name = 'Non-Color'                    # store the code values as they are
img.alpha_mode = 'STRAIGHT'
img.pixels.foreach_set(out)
img.filepath_raw = OUT
img.file_format = 'PNG'
sc = bpy.context.scene
sc.render.image_settings.color_mode = 'RGBA'
sc.render.image_settings.compression = 100
img.save()
print('wrote %s %dx%d (%.0f KB), peak %.1f' % (OUT, w, h, os.path.getsize(OUT) / 1024, rgb.max()))
