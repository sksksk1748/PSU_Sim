"""Core helpers for the PSU_Sim Blender models.

Everything is authored in the web app's three.js frame (Y up, same units and
coordinates as index.html) under one ROOT empty that is rotated +90 deg about X.
Blender therefore shows the model upright (Z up), and the glTF export (+Y up)
comes out in the three.js frame again, so coordinates can be copied from index.html.

Naming contract read by index.html:
  part__<id>        one empty per clickable part; its meshes are descendants
  led__0..2, relayled__A/B, socled__0..4, cellcaps, fanblades, cover
  materials pcb_silk / sticker / screen_*   get canvas textures at runtime
"""
import bpy, bmesh, math, os
from mathutils import Vector, Matrix, Euler

TAU = math.tau
S = {'root': None, 'parent': None, 'coll': None, 'parts': None, 'cache': {}, 'decals': {}}


# ------------------------------------------------------------------ colour / materials
def lin(h):
    """sRGB hex (0xRRGGBB or '#rrggbb') -> linear RGB (Blender and glTF store linear)."""
    if isinstance(h, str):
        h = int(h.lstrip('#'), 16)
    c = [((h >> s) & 255) / 255 for s in (16, 8, 0)]
    return tuple(v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4 for v in c)


def MAT(name, color=0x808080, metal=0.0, rough=0.5, coat=0.0, coat_rough=0.08, emit=None, emit_str=1.0,
        alpha=1.0, spec=0.5, image=None, image_alpha=False):
    """Principled BSDF material, cached by name."""
    m = bpy.data.materials.get(name)
    if m:
        return m
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*lin(color), 1)
    b.inputs['Metallic'].default_value = metal
    b.inputs['Roughness'].default_value = rough
    b.inputs['Specular IOR Level'].default_value = spec
    if coat:
        b.inputs['Coat Weight'].default_value = coat
        b.inputs['Coat Roughness'].default_value = coat_rough
    if emit is not None:
        b.inputs['Emission Color'].default_value = (*lin(emit), 1)
        b.inputs['Emission Strength'].default_value = emit_str
    if image is not None:
        tx = nt.nodes.new('ShaderNodeTexImage')
        tx.name = 'image'
        tx.image = image
        tx.location = (-420, 200)
        nt.links.new(tx.outputs['Color'], b.inputs['Base Color'])
        if image_alpha:
            nt.links.new(tx.outputs['Alpha'], b.inputs['Alpha'])
    if alpha < 1 or image_alpha:
        b.inputs['Alpha'].default_value = alpha
        m.surface_render_method = 'BLENDED'
    m.diffuse_color = (*lin(color), alpha)
    m.metallic = metal
    m.roughness = rough
    return m


def set_image(mat, path):
    """Show an image (e.g. the PCB silkscreen exported from the web app) on a material, if the file exists."""
    if not os.path.exists(path):
        return False
    img = bpy.data.images.load(path)
    img.pack()
    nt = mat.node_tree
    b = nt.nodes['Principled BSDF']
    tx = nt.nodes.new('ShaderNodeTexImage')
    tx.name = 'image'
    tx.image = img
    tx.location = (-420, 200)
    nt.links.new(tx.outputs['Color'], b.inputs['Base Color'])
    return True


def strip_image(mat):
    """Remove the preview image (the web app supplies a canvas texture instead)."""
    nt = mat.node_tree
    n = nt.nodes.get('image')
    if n:
        nt.nodes.remove(n)


# ------------------------------------------------------------------ scene / hierarchy
def reset(scene_name):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.name = scene_name
    S.update(root=None, parent=None, coll=None, cache={}, decals={})
    root = bpy.data.objects.new('ROOT', None)
    root.empty_display_size = 2
    root.rotation_euler = (math.pi / 2, 0, 0)   # three.js Y-up frame inside Blender's Z-up world
    sc.collection.objects.link(root)
    S['root'] = root
    S['parent'] = root
    parts = bpy.data.collections.new('parts')
    sc.collection.children.link(parts)
    S['parts'] = parts
    S['coll'] = parts
    return root


def _link(o):
    S['coll'].objects.link(o)


def empty(name, loc=(0, 0, 0), parent=None, size=0.4):
    e = bpy.data.objects.new(name, None)
    e.empty_display_size = size
    e.location = loc
    e.parent = parent or S['parent']
    _link(e)
    return e


def part(pid):
    """Start a clickable part: an empty 'part__<id>' under ROOT, with its own outliner collection."""
    c = bpy.data.collections.new(pid)
    S['parts'].children.link(c)
    S['coll'] = c
    e = empty('part__' + pid, parent=S['root'])
    S['parent'] = e
    return e


def sub(name, loc=(0, 0, 0)):
    """A named empty inside the current part (pivot for a moving piece or a runtime hook)."""
    return empty(name, loc=loc, parent=S['parent'])


class under:
    """with under(empty): objects created inside go under that empty."""
    def __init__(self, e):
        self.e = e

    def __enter__(self):
        self.prev = S['parent']
        S['parent'] = self.e
        return self.e

    def __exit__(self, *a):
        S['parent'] = self.prev


def add(me, loc=(0, 0, 0), rot=(0, 0, 0), scale=None, name=None, parent=None):
    """Place mesh data (shared data = instance). rot is a three.js Euler (XYZ order)."""
    o = bpy.data.objects.new(name or me.name, me)
    o.rotation_mode = 'ZYX'      # Blender 'ZYX' == three.js 'XYZ'
    o.location = loc
    o.rotation_euler = rot
    if scale is not None:
        o.scale = scale if hasattr(scale, '__len__') else (scale, scale, scale)
    o.parent = parent or S['parent']
    _link(o)
    live = me.get('_live')
    if live:                     # unique mesh: keep the bevel as a live modifier (editable in Blender)
        bw, seg, ang = live
        md = o.modifiers.new('Bevel', 'BEVEL')
        md.width = bw
        md.segments = int(seg)
        md.limit_method = 'ANGLE'
        md.angle_limit = math.radians(ang)
        md.harden_normals = True
        md.use_clamp_overlap = True
        md.miter_outer = 'MITER_ARC'
    return o


# ------------------------------------------------------------------ mesh building
class MB:
    """bmesh builder; set mb.mi = k (material slot) before adding geometry."""
    def __init__(self):
        self.bm = bmesh.new()
        self.mi = 0
        self._uv = None

    @property
    def uv(self):
        if self._uv is None:
            self._uv = self.bm.loops.layers.uv.verify()
        return self._uv

    def _new(self, before):
        new = [f for f in self.bm.faces if f not in before]
        for f in new:
            f.material_index = self.mi
        return new

    def _snap(self):
        return set(self.bm.faces)

    # --- primitives (three.js frame, Y up) -----------------------------------------------
    def box(self, w, h, d, c=(0, 0, 0), rot=None):
        b = self._snap()
        r = bmesh.ops.create_cube(self.bm, size=1.0)
        vs = r['verts']
        bmesh.ops.scale(self.bm, vec=(w, h, d), verts=vs)
        if rot:
            bmesh.ops.rotate(self.bm, cent=(0, 0, 0), matrix=Euler(rot, 'ZYX').to_matrix(), verts=vs)
        bmesh.ops.translate(self.bm, vec=c, verts=vs)
        return self._new(b)

    def boxy(self, w, h, d, x=0, z=0, yb=0.0):
        """Box standing on y = yb (like index.html's pbox)."""
        return self.box(w, h, d, (x, yb + h / 2, z))

    def cyl(self, r, h, seg=32, axis='y', c=(0, 0, 0), r2=None, caps=True):
        b = self._snap()
        res = bmesh.ops.create_cone(self.bm, cap_ends=caps, cap_tris=False, segments=seg,
                                    radius1=r, radius2=r if r2 is None else r2, depth=h)
        vs = res['verts']
        if axis == 'y':
            bmesh.ops.rotate(self.bm, cent=(0, 0, 0), matrix=Matrix.Rotation(-math.pi / 2, 3, 'X'), verts=vs)
        elif axis == 'x':
            bmesh.ops.rotate(self.bm, cent=(0, 0, 0), matrix=Matrix.Rotation(math.pi / 2, 3, 'Y'), verts=vs)
        bmesh.ops.translate(self.bm, vec=c, verts=vs)
        return self._new(b)

    def _orient(self, vs, axis, c):
        R = {'x': Matrix.Rotation(-math.pi / 2, 3, 'Z'), '-x': Matrix.Rotation(math.pi / 2, 3, 'Z'),
             'z': Matrix.Rotation(math.pi / 2, 3, 'X'), '-z': Matrix.Rotation(-math.pi / 2, 3, 'X'),
             '-y': Matrix.Rotation(math.pi, 3, 'X')}.get(axis)
        if R is not None:
            bmesh.ops.rotate(self.bm, cent=(0, 0, 0), matrix=R, verts=vs)
        bmesh.ops.translate(self.bm, vec=c, verts=vs)

    def lathe(self, prof, seg=48, axis='y', c=(0, 0, 0), a0=0.0, a1=TAU):
        """Revolve a (radius, height) polyline around local +y; radius 0 closes a pole.
        axis: 'y', '-y', 'x' (height runs along +x), '-x', 'z', '-z'."""
        b = self._snap()
        full = abs(a1 - a0 - TAU) < 1e-6
        n = seg if full else seg + 1
        rings = []
        for (r, y) in prof:
            if r <= 1e-7:
                rings.append([self.bm.verts.new((0, y, 0))])
                continue
            rings.append([self.bm.verts.new((r * math.cos(a0 + (a1 - a0) * i / seg), y,
                                             -r * math.sin(a0 + (a1 - a0) * i / seg))) for i in range(n)])
        for k in range(len(rings) - 1):
            A, B = rings[k], rings[k + 1]
            for i in range(seg):
                i2 = (i + 1) % n if full else i + 1
                if len(A) == 1 and len(B) == 1:
                    continue
                if len(A) == 1:
                    self.bm.faces.new((A[0], B[i2], B[i]))
                elif len(B) == 1:
                    self.bm.faces.new((A[i], A[i2], B[0]))
                else:
                    self.bm.faces.new((A[i], A[i2], B[i2], B[i]))
        vs = [v for ring in rings for v in ring]
        self._orient(vs, axis, c)
        new = self._new(b)
        bmesh.ops.recalc_face_normals(self.bm, faces=new)
        return new

    def loft_loop(self, prof, seg, a0=0.0, a1=TAU, axis='y', c=(0, 0, 0), caps=True):
        """Revolve a closed (radius, height) loop (torus-like cross-section)."""
        b = self._snap()
        full = abs(a1 - a0 - TAU) < 1e-6
        n = seg if full else seg + 1
        grid = []
        for i in range(n):
            a = a0 + (a1 - a0) * i / seg
            ca, sa = math.cos(a), math.sin(a)
            grid.append([self.bm.verts.new((r * ca, y, -r * sa)) for (r, y) in prof])
        m = len(prof)
        for i in range(seg):
            i2 = (i + 1) % n if full else i + 1
            for j in range(m):
                j2 = (j + 1) % m
                self.bm.faces.new((grid[i][j], grid[i][j2], grid[i2][j2], grid[i2][j]))
        if not full and caps:
            self.bm.faces.new(list(reversed(grid[0])))
            self.bm.faces.new(grid[-1])
        self._orient([v for g in grid for v in g], axis, c)
        new = self._new(b)
        bmesh.ops.recalc_face_normals(self.bm, faces=new)
        return new

    def prism(self, poly, depth, plane='xy', c=(0, 0, 0)):
        """Extrude a 2D outline, centred on its plane. plane 'xy': outline (x, y), depth along z.
        'zy': outline (z, y), depth along x. 'xz': outline (x, z), depth along y."""
        b = self._snap()
        vs = [self.bm.verts.new((p[0], p[1], 0)) for p in poly]
        f = self.bm.faces.new(vs)
        r = bmesh.ops.extrude_face_region(self.bm, geom=[f])
        top = [e for e in r['geom'] if isinstance(e, bmesh.types.BMVert)]
        bmesh.ops.translate(self.bm, vec=(0, 0, depth), verts=top)
        allv = list(set(vs) | set(top))
        bmesh.ops.translate(self.bm, vec=(0, 0, -depth / 2), verts=allv)
        if plane == 'zy':      # (z, y, d) -> (d, y, z)
            bmesh.ops.transform(self.bm, matrix=Matrix(((0, 0, 1), (0, 1, 0), (1, 0, 0))).to_4x4(), verts=allv)
        elif plane == 'xz':    # (x, z, d) -> (x, d, z)
            bmesh.ops.transform(self.bm, matrix=Matrix(((1, 0, 0), (0, 0, 1), (0, 1, 0))).to_4x4(), verts=allv)
        bmesh.ops.translate(self.bm, vec=c, verts=allv)
        new = self._new(b)
        bmesh.ops.recalc_face_normals(self.bm, faces=new)
        return new

    def sweep(self, path, profile, closed=False, caps=True, up=None):
        """Sweep a 2D profile [(u, v)] along a 3D path. With 'up' the frame is fixed:
        v along up, u along T x up (outward for a CCW loop seen from +up). Otherwise parallel transport."""
        b = self._snap()
        P = [Vector(p) for p in path]
        L = len(P)
        T = []
        for i in range(L):
            if closed:
                t = P[(i + 1) % L] - P[i - 1]
            else:
                t = P[min(i + 1, L - 1)] - P[max(i - 1, 0)]
            T.append(t.normalized())
        frames = []
        if up is not None:
            U = Vector(up).normalized()
            for i in range(L):
                N = T[i].cross(U).normalized()
                B = N.cross(T[i]).normalized()
                frames.append((N, B))
        else:
            ref = Vector((0, 1, 0)) if abs(T[0].y) < 0.9 else Vector((1, 0, 0))
            n = (ref - T[0] * ref.dot(T[0])).normalized()
            for i in range(L):
                if i:
                    n = n - T[i] * n.dot(T[i])
                    if n.length < 1e-9:
                        n = ref - T[i] * ref.dot(T[i])
                    n.normalize()
                frames.append((n, T[i].cross(n)))
        rings = []
        for i in range(L):
            N, B = frames[i]
            rings.append([self.bm.verts.new(P[i] + N * u + B * v) for (u, v) in profile])
        m = len(profile)
        for i in range(L if closed else L - 1):
            A, Bv = rings[i], rings[(i + 1) % L]
            for k in range(m):
                self.bm.faces.new((A[k], A[(k + 1) % m], Bv[(k + 1) % m], Bv[k]))
        if caps and not closed:
            self.bm.faces.new(list(reversed(rings[0])))
            self.bm.faces.new(rings[-1])
        new = self._new(b)
        bmesh.ops.recalc_face_normals(self.bm, faces=new)
        return new

    def tube(self, pts, r, seg=10, closed=False, caps=True, samples=None, smooth_path=True, up=None):
        P = [Vector(p) for p in pts]
        if smooth_path and len(P) > 2:
            P = catmull(P, samples or max(8, 6 * len(P)), closed)
        prof = [(r * math.cos(TAU * k / seg), r * math.sin(TAU * k / seg)) for k in range(seg)]
        return self.sweep(P, prof, closed=closed, caps=caps, up=up)

    def quad_uv(self, w, h, c=(0, 0, 0), normal='y'):
        """UV-mapped quad facing 'normal' ('y', '-y', '+x', '-x', '+z', '-z'); u runs left->right and
        v bottom->top for a viewer facing it (for 'y': u along +x, v along -z)."""
        _ = self.uv
        b = self._snap()
        hw, hh = w / 2, h / 2
        q = {'y': [(-hw, 0, hh), (hw, 0, hh), (hw, 0, -hh), (-hw, 0, -hh)],
             '-y': [(-hw, 0, -hh), (hw, 0, -hh), (hw, 0, hh), (-hw, 0, hh)],
             '-x': [(0, -hh, -hw), (0, -hh, hw), (0, hh, hw), (0, hh, -hw)],
             '+x': [(0, -hh, hw), (0, -hh, -hw), (0, hh, -hw), (0, hh, hw)],
             '+z': [(-hw, -hh, 0), (hw, -hh, 0), (hw, hh, 0), (-hw, hh, 0)],
             '-z': [(hw, -hh, 0), (-hw, -hh, 0), (-hw, hh, 0), (hw, hh, 0)]}[normal]
        vs = [self.bm.verts.new(Vector(p) + Vector(c)) for p in q]
        f = self.bm.faces.new(vs)
        for lp, t in zip(f.loops, [(0, 0), (1, 0), (1, 1), (0, 1)]):
            lp[self.uv].uv = t
        f.material_index = self.mi
        return [f]

    def cyl_patch(self, r, h, ac, aw, c=(0, 0, 0), seg=16, along_axis=False):
        """Partial cylinder (axis +y) for print on a can. ac = facing angle (from +x toward +z),
        aw = angular width. UV: u around (left->right from outside), v up; along_axis: text runs up the axis."""
        _ = self.uv
        b = self._snap()
        rows = []
        for j in range(2):
            y = -h / 2 + h * j
            rows.append([self.bm.verts.new((c[0] + r * math.cos(ac + aw / 2 - aw * i / seg), c[1] + y,
                                            c[2] + r * math.sin(ac + aw / 2 - aw * i / seg))) for i in range(seg + 1)])
        for i in range(seg):
            f = self.bm.faces.new((rows[0][i], rows[0][i + 1], rows[1][i + 1], rows[1][i]))
            for lp, (ii, jj) in zip(f.loops, [(i, 0), (i + 1, 0), (i + 1, 1), (i, 1)]):
                u, v = ii / seg, jj
                lp[self.uv].uv = (v, 1 - u) if along_axis else (u, v)
        return self._new(b)

    def disc_uv(self, r, c=(0, 0, 0), normal='-x', seg=40):
        """UV-mapped disc (the inscribed circle of the UV square)."""
        _ = self.uv
        b = self._snap()
        ax = {'y': ((1, 0, 0), (0, 0, -1)), '-y': ((1, 0, 0), (0, 0, 1)), '-x': ((0, 0, 1), (0, 1, 0)),
              '+x': ((0, 0, -1), (0, 1, 0)), '+z': ((1, 0, 0), (0, 1, 0)), '-z': ((-1, 0, 0), (0, 1, 0))}[normal]
        U, V = Vector(ax[0]), Vector(ax[1])
        ring = [self.bm.verts.new(Vector(c) + (U * math.cos(TAU * i / seg) + V * math.sin(TAU * i / seg)) * r) for i in range(seg)]
        f = self.bm.faces.new(ring)
        for lp, i in zip(f.loops, range(seg)):
            lp[self.uv].uv = (0.5 + 0.5 * math.cos(TAU * i / seg), 0.5 + 0.5 * math.sin(TAU * i / seg))
        return self._new(b)

    def transform(self, faces, loc=(0, 0, 0), rot=None, scale=None):
        vs = list({v for f in faces for v in f.verts})
        if scale is not None:
            bmesh.ops.scale(self.bm, vec=scale if hasattr(scale, '__len__') else (scale,) * 3, verts=vs)
        if rot:
            bmesh.ops.rotate(self.bm, cent=(0, 0, 0), matrix=Euler(rot, 'ZYX').to_matrix(), verts=vs)
        bmesh.ops.translate(self.bm, vec=loc, verts=vs)
        return faces

    # --- finish --------------------------------------------------------------------------
    def mesh(self, name, mats, bevel=0.0, seg=2, angle=32, smooth=True, bake=False, flat=False):
        """Make mesh data. bevel > 0 bevels sharp edges with hardened normals: as a live modifier
        on each object (editable), or evaluated into the data when bake=True (needed for shared data)."""
        me = bpy.data.meshes.new(name)
        self.bm.normal_update()
        self.bm.to_mesh(me)
        self.bm.free()
        for m in mats:
            me.materials.append(m)
        if flat:
            me.shade_flat()
        elif smooth:
            me.shade_smooth()
            me.set_sharp_from_angle(angle=math.radians(angle))
        if bevel > 0 and not bake:
            me['_live'] = (bevel, seg, angle)
        elif bevel > 0:
            tmp = bpy.data.objects.new('_tmp', me)
            bpy.context.scene.collection.objects.link(tmp)
            md = tmp.modifiers.new('bevel', 'BEVEL')
            md.width = bevel
            md.segments = seg
            md.limit_method = 'ANGLE'
            md.angle_limit = math.radians(angle)
            md.harden_normals = True
            md.use_clamp_overlap = True
            md.miter_outer = 'MITER_ARC'
            dg = bpy.context.evaluated_depsgraph_get()
            me2 = bpy.data.meshes.new_from_object(tmp.evaluated_get(dg), preserve_all_data_layers=True, depsgraph=dg)
            bpy.data.objects.remove(tmp)
            bpy.data.meshes.remove(me)
            me2.name = name
            me = me2
        return me


def cached(key, fn):
    """Build mesh data once and reuse it (linked duplicates -> GPU instances in the GLB)."""
    c = S['cache']
    if key not in c:
        c[key] = fn()
    return c[key]


def catmull(P, n, closed=False):
    out = []
    m = len(P)
    segs = m if closed else m - 1
    k = max(2, n // segs)
    for s in range(segs):
        p0 = P[(s - 1) % m] if closed else P[max(s - 1, 0)]
        p1, p2 = P[s % m], P[(s + 1) % m]
        p3 = P[(s + 2) % m] if closed else P[min(s + 2, m - 1)]
        for i in range(k):
            t = i / k
            t2, t3 = t * t, t * t * t
            out.append(0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t2 + (-p0 + 3 * p1 - 3 * p2 + p3) * t3))
    if not closed:
        out.append(P[-1])
    return out


def rrect(w, d, r, n=4, cx=0.0, cz=0.0):
    """Rounded rectangle outline (CCW), corner radius r, n segments per corner."""
    pts = []
    r = min(r, w / 2 - 1e-4, d / 2 - 1e-4)
    for (sx, sz, a0) in ((1, 1, 0.0), (-1, 1, math.pi / 2), (-1, -1, math.pi), (1, -1, 1.5 * math.pi)):
        ccx, ccz = cx + sx * (w / 2 - r), cz + sz * (d / 2 - r)
        for i in range(n + 1):
            a = a0 + (math.pi / 2) * i / n
            pts.append((ccx + r * math.cos(a), ccz + r * math.sin(a)))
    return pts


def circle(r, n=32, cx=0.0, cz=0.0):
    return [(cx + r * math.cos(TAU * i / n), cz + r * math.sin(TAU * i / n)) for i in range(n)]


def curve_panel(name, outline, holes, depth, bevel=0.0, bres=1, plane='zy', c=(0, 0, 0), mats=()):
    """Sheet with holes from a filled 2D curve (outline + hole loops), extruded to 'depth'.
    plane 'zy': points are (z, y), thickness along x. 'xz': points are (x, z), thickness along y.
    'xy': points are (x, y), thickness along z (a front panel)."""
    cu = bpy.data.curves.new(name + '_cv', 'CURVE')
    cu.dimensions = '2D'
    cu.fill_mode = 'BOTH' if depth > 0 else 'FRONT'
    cu.extrude = max(depth / 2 - bevel, 0.0)
    cu.bevel_depth = bevel
    cu.bevel_resolution = bres
    for loop in [outline] + list(holes):
        sp = cu.splines.new('POLY')
        sp.points.add(len(loop) - 1)
        for p, (a, b) in zip(sp.points, loop):
            p.co = (a, b, 0, 1)
        sp.use_cyclic_u = True
    ob = bpy.data.objects.new('_cv', cu)
    bpy.context.scene.collection.objects.link(ob)
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(ob.evaluated_get(dg), depsgraph=dg)
    bpy.data.objects.remove(ob)
    bpy.data.curves.remove(cu)
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6)
    M = {'zy': Matrix(((0, 0, 1), (0, 1, 0), (1, 0, 0))), 'xy': Matrix.Identity(3)}.get(plane, Matrix(((1, 0, 0), (0, 0, 1), (0, 1, 0))))
    bmesh.ops.transform(bm, matrix=M.to_4x4(), verts=bm.verts)
    bmesh.ops.translate(bm, vec=c, verts=bm.verts)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me)
    bm.free()
    me.name = name
    for m in mats:
        me.materials.append(m)
    me.shade_smooth()
    me.set_sharp_from_angle(angle=math.radians(35))
    ax = {'zy': 0, 'xy': 2}.get(plane, 1)
    for p in me.polygons:
        if abs(p.normal[ax]) > 0.999:
            p.use_smooth = False
    return me


# ------------------------------------------------------------------ printed markings (decal atlas)
FONT = {}


def font(bold=True):
    k = 'b' if bold else 'r'
    if k not in FONT:
        path = 'C:/Windows/Fonts/' + ('arialbd.ttf' if bold else 'arial.ttf')
        FONT[k] = bpy.data.fonts.load(path) if os.path.exists(path) else None
    return FONT[k]


def decal(text, w, h, loc=(0, 0, 0), normal='y', rot=(0, 0, 0), color='#e8e8e8', bg=None, size=1.0,
          bold=True, shape='quad', r=0.0, ac=0.0, aw=0.0, along_axis=False, border=None, name='print'):
    """Printed marking. Geometry gets 0..1 UVs now; finish_decals() renders every distinct decal into
    one atlas and remaps the UVs. Identical decals share mesh data (-> instanced in the GLB)."""
    key = (text, round(w, 4), round(h, 4), normal, color, bg, size, bold, shape, round(r, 4), round(ac, 4), round(aw, 4), along_axis, border)
    D = S['decals']
    if key not in D:
        mb = MB()
        if shape == 'cyl':
            mb.cyl_patch(r, h, ac, aw, seg=max(6, int(aw / 0.12)), along_axis=along_axis)
            cw, ch = (h, r * aw) if along_axis else (r * aw, h)
        elif shape == 'disc':
            mb.disc_uv(w / 2, normal=normal)
            cw, ch = w, w
        else:
            mb.quad_uv(w, h, normal=normal)
            cw, ch = w, h
        me = mb.mesh('print_%d' % len(D), [], flat=True)
        D[key] = {'mesh': me, 'text': text, 'w': cw, 'h': ch, 'color': color, 'bg': bg, 'size': size, 'bold': bold, 'border': border}
    return add(D[key]['mesh'], loc=loc, rot=rot, name=name)


def finish_decals(tag, px_per_unit=420, atlas=2048, out_dir=None):
    """Render all distinct decals into one atlas (EEVEE, transparent background) and map them onto it."""
    D = list(S['decals'].values())
    if not D:
        return None
    pad = 4
    while True:
        x = y = rowh = 0
        for d in sorted(D, key=lambda d: -d['h']):
            cw = max(8, int(d['w'] * px_per_unit))
            ch = max(8, int(d['h'] * px_per_unit))
            if x + cw + pad > atlas:
                x = 0
                y += rowh + pad
                rowh = 0
            d['cell'] = (x, y, cw, ch)
            x += cw + pad
            rowh = max(rowh, ch)
        if y + rowh <= atlas:
            break
        px_per_unit *= 0.9
    main = bpy.context.scene
    sc = bpy.data.scenes.new('decal_atlas')
    sc.render.engine = 'BLENDER_EEVEE'
    sc.render.resolution_x = atlas
    sc.render.resolution_y = atlas
    sc.render.film_transparent = True
    sc.render.filter_size = 0.9
    sc.view_settings.view_transform = 'Standard'
    sc.render.image_settings.file_format = 'PNG'
    sc.render.image_settings.color_mode = 'RGBA'
    sc.eevee.taa_render_samples = 16
    cam = bpy.data.objects.new('atlas_cam', bpy.data.cameras.new('atlas_cam'))
    cam.data.type = 'ORTHO'
    cam.data.ortho_scale = atlas
    cam.location = (atlas / 2, -atlas / 2, 100)
    sc.collection.objects.link(cam)
    sc.camera = cam

    def emis(col):
        key = 'emit_' + col
        m = bpy.data.materials.get(key)
        if m:
            return m
        m = bpy.data.materials.new(key)
        m.use_nodes = True
        nt = m.node_tree
        nt.nodes.clear()
        e = nt.nodes.new('ShaderNodeEmission')
        e.inputs['Color'].default_value = (*lin(col), 1)
        o = nt.nodes.new('ShaderNodeOutputMaterial')
        nt.links.new(e.outputs[0], o.inputs[0])
        return m

    def rect(cx, cy, w, h, col, z):
        me = bpy.data.meshes.new('q')
        me.from_pydata([(-w / 2, -h / 2, 0), (w / 2, -h / 2, 0), (w / 2, h / 2, 0), (-w / 2, h / 2, 0)], [], [(0, 1, 2, 3)])
        me.materials.append(emis(col))
        q = bpy.data.objects.new('q', me)
        q.location = (cx, cy, z)
        sc.collection.objects.link(q)

    for d in D:
        cx, cy, cw, ch = d['cell']
        ox, oy = cx + cw / 2, -(cy + ch / 2)
        if d['bg']:
            rect(ox, oy, cw + 2, ch + 2, d['bg'], -1)
        if d['border']:
            t = max(2, ch * 0.06)
            for (bw, bh, bx, by) in ((cw, t, 0, ch / 2 - t), (cw, t, 0, -ch / 2 + t), (t, ch, cw / 2 - t, 0), (t, ch, -cw / 2 + t, 0)):
                rect(ox + bx, oy + by, bw, bh, d['border'], 0.5)
        if not d['text']:
            continue
        cu = bpy.data.curves.new('txt', 'FONT')
        cu.body = d['text']
        cu.align_x = 'CENTER'
        cu.align_y = 'CENTER'
        cu.size = 100
        f = font(d['bold'])
        if f:
            cu.font = f
        cu.materials.append(emis(d['color']))
        t = bpy.data.objects.new('txt', cu)
        main.collection.objects.link(t)          # measure in the main scene's depsgraph
        bpy.context.view_layer.update()
        tw, th = t.dimensions.x, t.dimensions.y
        main.collection.objects.unlink(t)
        sc.collection.objects.link(t)
        if tw > 0 and th > 0:
            k = min(cw * 0.92 / tw, ch * 0.84 / th) * d['size']
            t.scale = (k, k, 1)
        t.location = (ox, oy, 0)
    out_dir = out_dir or bpy.app.tempdir
    path = os.path.join(out_dir, '_prints_%s.png' % tag)
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True, scene=sc.name)
    img = bpy.data.images.load(path)
    img.name = 'prints_' + tag
    img.pack()
    try:
        os.remove(path)
    except OSError:
        pass
    for o in list(sc.collection.objects):
        bpy.data.objects.remove(o)
    bpy.data.scenes.remove(sc)
    mat = MAT('prints_' + tag, 0xffffff, rough=0.55, image=img, image_alpha=True)
    for d in D:
        cx, cy, cw, ch = d['cell']
        u0, u1 = (cx + 0.5) / atlas, (cx + cw - 0.5) / atlas
        v1, v0 = 1 - (cy + 0.5) / atlas, 1 - (cy + ch - 0.5) / atlas
        me = d['mesh']
        for lp in me.uv_layers.active.data:
            u, v = lp.uv
            lp.uv = (u0 + u * (u1 - u0), v0 + v * (v1 - v0))
        me.materials.clear()
        me.materials.append(mat)
    return img


# ------------------------------------------------------------------ preview render + export
def studio(sc=None, floor_y=-0.11, hdri='studio.exr', hdri_strength=0.9):
    """Studio lighting and a floor for preview renders, in collection 'render_rig' (not exported).
    Lighting = Blender's bundled studio HDRI (reflections, soft fill) + area key/rim lights;
    the camera sees a dark backdrop instead of the HDRI."""
    sc = sc or bpy.context.scene
    rig = bpy.data.collections.new('render_rig')
    sc.collection.children.link(rig)
    sc.render.engine = 'BLENDER_EEVEE'
    sc.eevee.taa_render_samples = 128
    for k, v in (('use_raytracing', True), ('use_shadows', True), ('use_fast_gi', True)):
        try:
            setattr(sc.eevee, k, v)
        except Exception:
            pass
    try:
        sc.eevee.ray_tracing_options.resolution_scale = '1'
        sc.eevee.ray_tracing_options.trace_max_roughness = 0.6
    except Exception:
        pass
    sc.view_settings.view_transform = 'AgX'
    try:
        sc.view_settings.look = 'AgX - Medium High Contrast'
    except Exception:
        pass
    w = bpy.data.worlds.new('studio')
    w.use_nodes = True
    nt = w.node_tree
    for n in list(nt.nodes):
        if n.type != 'OUTPUT_WORLD':
            nt.nodes.remove(n)
    out = [n for n in nt.nodes if n.type == 'OUTPUT_WORLD'][0]
    env = nt.nodes.new('ShaderNodeTexEnvironment')
    hp = os.path.join(os.path.dirname(bpy.app.binary_path), '%d.%d' % bpy.app.version[:2], 'datafiles', 'studiolights', 'world', hdri)
    if os.path.exists(hp):
        env.image = bpy.data.images.load(hp, check_existing=True)
    mapn = nt.nodes.new('ShaderNodeMapping')
    mapn.inputs['Rotation'].default_value = (0, 0, math.radians(-70))
    tc = nt.nodes.new('ShaderNodeTexCoord')
    nt.links.new(tc.outputs['Generated'], mapn.inputs['Vector'])
    nt.links.new(mapn.outputs['Vector'], env.inputs['Vector'])
    b_env = nt.nodes.new('ShaderNodeBackground')
    b_env.inputs['Strength'].default_value = hdri_strength
    nt.links.new(env.outputs['Color'], b_env.inputs['Color'])
    b_cam = nt.nodes.new('ShaderNodeBackground')
    b_cam.inputs['Color'].default_value = (*lin(0x0e131a), 1)
    b_cam.inputs['Strength'].default_value = 1.0
    lp = nt.nodes.new('ShaderNodeLightPath')
    mix = nt.nodes.new('ShaderNodeMixShader')
    nt.links.new(lp.outputs['Is Camera Ray'], mix.inputs[0])
    nt.links.new(b_env.outputs[0], mix.inputs[1])
    nt.links.new(b_cam.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], out.inputs['Surface'])
    sc.world = w
    for nm, loc, energy, size, col in (('key', (-16, 18, 26), 9000, 12, 0xfff3e4), ('fill', (20, 14, 12), 2200, 16, 0xdde8ff),
                                      ('rim', (12, -22, 14), 5000, 8, 0xcfe0ff), ('top', (0, 0, 30), 1600, 30, 0xffffff)):
        L = bpy.data.lights.new(nm, 'AREA')
        L.energy = energy
        L.size = size
        L.color = lin(col)
        o = bpy.data.objects.new(nm, L)
        o.location = loc
        o.rotation_euler = (Vector((0, 0, 1)) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
        rig.objects.link(o)
    fm = bpy.data.meshes.new('floor')
    bm = bmesh.new()
    bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=90)
    bm.to_mesh(fm)
    bm.free()
    fm.materials.append(MAT('floor', 0x10151c, rough=0.72))
    fo = bpy.data.objects.new('floor', fm)
    fo.location = (0, 0, floor_y)
    rig.objects.link(fo)
    return rig


def camera(name, eye, target, fov=38, sc=None, coll=None):
    """eye/target in three.js coordinates; fov = vertical field of view (degrees), like the web camera."""
    sc = sc or bpy.context.scene
    E = Vector((eye[0], -eye[2], eye[1]))
    T = Vector((target[0], -target[2], target[1]))
    c = bpy.data.objects.new(name, bpy.data.cameras.new(name))
    c.data.sensor_fit = 'VERTICAL'
    c.data.sensor_height = 24
    c.data.lens = 12 / math.tan(math.radians(fov) / 2)
    c.data.clip_start = 0.1
    c.data.clip_end = 400
    c.location = E
    c.rotation_euler = (T - E).to_track_quat('-Z', 'Y').to_euler()
    (coll or sc.collection).objects.link(c)
    return c


def render(cam, path, w=1920, h=1080, sc=None):
    sc = sc or bpy.context.scene
    sc.camera = cam
    sc.render.resolution_x = w
    sc.render.resolution_y = h
    sc.render.film_transparent = False
    jpg = path.lower().endswith('.jpg')
    sc.render.image_settings.file_format = 'JPEG' if jpg else 'PNG'
    sc.render.image_settings.color_mode = 'RGB'
    if jpg:
        sc.render.image_settings.quality = 90
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)


def stats():
    """Triangles per part (evaluated)."""
    dg = bpy.context.evaluated_depsgraph_get()
    out = {}
    for o in bpy.data.objects:
        if o.type != 'MESH' or o.name == 'floor':
            continue
        p = o
        while p and not p.name.startswith('part__'):
            p = p.parent
        key = p.name[6:] if p else '(none)'
        me = o.evaluated_get(dg).data
        me.calc_loop_triangles()
        out[key] = out.get(key, 0) + len(me.loop_triangles)
    return out


def export(glb_path, draco=True):
    bpy.ops.export_scene.gltf(
        filepath=glb_path, export_format='GLB', use_selection=False, use_visible=True, export_apply=True,
        export_yup=True, export_cameras=False, export_lights=False, export_extras=False, export_gpu_instances=True,
        export_draco_mesh_compression_enable=draco, export_draco_mesh_compression_level=7,
        export_draco_position_quantization=16, export_draco_normal_quantization=12,
        export_draco_texcoord_quantization=14, export_image_format='WEBP', export_image_quality=90)
    return os.path.getsize(glb_path)


def export_clean(glb_path, canvas_mats=('pcb_silk', 'sticker'), draco=True):
    """Export like the build scripts do, from the build or from an edited .blend, and put the scene back:
    the render rig is left out, and the preview images on the materials the web app paints at runtime
    (PCB silkscreen, rating label) are unlinked during the export only."""
    lc = bpy.context.view_layer.layer_collection.children.get('render_rig')
    was = lc.exclude if lc else None
    canvas_mats = tuple(bpy.context.scene.get("canvas_mats", canvas_mats))   # the bench lists its screens here
    if lc:
        lc.exclude = True
    relink = []
    for name in canvas_mats:
        mat = bpy.data.materials.get(name)
        n = mat and mat.use_nodes and mat.node_tree.nodes.get('image')
        if n:
            for l in list(n.outputs['Color'].links):
                relink.append((mat.node_tree, n.outputs['Color'], l.to_socket))
                mat.node_tree.links.remove(l)
    try:
        return export(glb_path, draco)
    finally:
        for nt, a, b in relink:
            nt.links.new(a, b)
        if lc:
            lc.exclude = was
