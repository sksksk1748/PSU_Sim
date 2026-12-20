"""High-detail component generators for the PSU_Sim models.

All positions are in the web app's three.js frame (Y up); Y0 is the top of the main PCB.
Each generator adds objects under the current part (core.part()). Meshes that repeat are
cached and shared, so the GLB stores them once (EXT_mesh_gpu_instancing).
"""
import math
import bmesh
from mathutils import Vector
from .core import (MB, MAT, add, cached, decal, sub, under, curve_panel, rrect, circle, catmull, TAU, S)

Y0 = 0.5
PI = math.pi
ROT = {'y': (0, 0, 0), '-y': (PI, 0, 0), '-x': (0, 0, PI / 2), '+x': (0, 0, -PI / 2), '+z': (PI / 2, 0, 0), '-z': (-PI / 2, 0, 0)}
M = {}


def mats():
    """The shared PBR material library."""
    if M:
        return M
    M.update(
        steel=MAT('steel_zinc', 0xa9b0b8, metal=1, rough=0.42),
        steel_dark=MAT('steel_dark', 0x5f666e, metal=1, rough=0.45),
        screw=MAT('screw_zinc', 0xc3c8ce, metal=1, rough=0.22),
        recess=MAT('screw_recess', 0x2a2d31, metal=1, rough=0.6),
        alu=MAT('alu_extrusion', 0xc4cad2, metal=1, rough=0.28),
        copper=MAT('copper', 0xd6885a, metal=1, rough=0.24),
        enamel=MAT('magnet_wire', 0xc06a2e, metal=1, rough=0.18, coat=1.0, coat_rough=0.05),
        tin=MAT('tin', 0xd0d3d7, metal=1, rough=0.26),
        solder=MAT('solder', 0xdfe2e5, metal=1, rough=0.12),
        gold=MAT('gold', 0xf0c060, metal=1, rough=0.18),
        ferrite=MAT('ferrite', 0x2b2c2f, rough=0.66, spec=0.35),
        core_emi=MAT('core_emi', 0x2e3033, rough=0.45, coat=0.15, coat_rough=0.3),
        core_pfc=MAT('core_pfc', 0x3a3f47, rough=0.42, coat=0.2, coat_rough=0.3),
        core_pfc_y=MAT('core_pfc_yellow', 0xc8b13a, rough=0.45, coat=0.25, coat_rough=0.3),
        epoxy=MAT('epoxy_black', 0x1a1b1d, rough=0.52),
        epoxy_dot=MAT('epoxy_dot', 0x3a3c40, rough=0.35),
        plastic=MAT('plastic_black', 0x17181a, rough=0.42),
        plastic_matte=MAT('plastic_matte', 0x1d1e21, rough=0.62),
        fanplastic=MAT('fan_plastic', 0x1b1c1e, rough=0.5),
        rubber=MAT('rubber', 0x0f0f10, rough=0.86),
        pcb=MAT('pcb_mask', 0x1c5a3a, rough=0.32, coat=0.5),
        pcb_card=MAT('pcb_card', 0x184c34, rough=0.32, coat=0.5),
        pcb_blue=MAT('pcb_blue', 0x1b3d6b, rough=0.32, coat=0.5),
        fr4=MAT('fr4_edge', 0xa8a27a, rough=0.7),
        relay=MAT('relay_blue', 0x2a5cb8, rough=0.3),
        relay_dark=MAT('relay_dark', 0x1f2023, rough=0.34),
        sleeve=MAT('cap_sleeve_navy', 0x1e2b4a, rough=0.26, coat=0.5),
        sleeve_gray=MAT('cap_sleeve_gray', 0x2b3039, rough=0.28, coat=0.5),
        captop=MAT('cap_top_alu', 0xc9ced6, metal=1, rough=0.3),
        poly_can=MAT('polymer_can', 0xb4b9c1, metal=1, rough=0.32),
        poly_band=MAT('polymer_band', 0x5b3a8c, rough=0.35, coat=0.4),
        xcap=MAT('xcap_yellow', 0xe6bf26, rough=0.36),
        ycap=MAT('ycap_blue', 0x2f6fd6, rough=0.4, coat=0.3),
        tape=MAT('tape_yellow', 0xe3bb35, rough=0.48, coat=0.25),
        tape_dark=MAT('tape_margin', 0xc89a1e, rough=0.5),
        kapton=MAT('kapton', 0x9a5410, rough=0.35, coat=0.4),
        film=MAT('film_red', 0xb3262d, rough=0.36),
        ntc=MAT('ntc_coat', 0x2b302b, rough=0.45, coat=0.3),
        ceramic=MAT('ceramic', 0xece7dc, rough=0.62),
        manganin=MAT('manganin', 0xaaa292, metal=0.9, rough=0.3),
        pad=MAT('thermal_pad', 0x8e8b84, rough=0.75),
        latch=MAT('latch_green', 0x3fa34d, rough=0.42),
        white=MAT('plastic_white', 0xe8e6e0, rough=0.5),
        res=MAT('smd_resistor', 0x141414, rough=0.45),
        mlcc=MAT('smd_mlcc', 0x9a7b55, rough=0.55),
        w_brown=MAT('wire_brown', 0x7a4a24, rough=0.45),
        w_blue=MAT('wire_blue', 0x2747a8, rough=0.45),
        w_green=MAT('wire_green', 0x3f9a3c, rough=0.45),
        w_yellow=MAT('wire_yellow', 0xe0c12c, rough=0.45),
        w_red=MAT('wire_red', 0xb82424, rough=0.45),
        w_black=MAT('wire_black', 0x161616, rough=0.45),
        lens=MAT('led_lens', 0x223322, rough=0.25),
        silk=MAT('pcb_silk', 0xffffff, rough=0.4, coat=0.4),
        sticker=MAT('sticker', 0xffffff, rough=0.85, spec=0.15),
    )
    return M


# ------------------------------------------------------------------ small helpers
def screw_mesh(r=0.12, kind='pan'):
    """Pan-head Phillips screw with washer, head top toward local +y."""
    def build():
        m = mats()
        mb = MB()
        mb.mi = 0
        if kind == 'pan':
            prof = [(0, 0.0), (r * 1.35, 0.0), (r * 1.35, 0.018), (r * 1.05, 0.024), (r, 0.04), (r * 0.98, r * 0.42),
                    (r * 0.9, r * 0.56), (r * 0.7, r * 0.64), (r * 0.35, r * 0.67), (0, r * 0.68)]
        else:   # flat countersunk, flush
            prof = [(0, 0.0), (r, 0.0), (r * 0.98, 0.012), (r * 0.6, 0.016), (0, 0.016)]
        mb.lathe(prof, seg=28)
        top = prof[-1][1]
        mb.mi = 1
        for a in (0, PI / 2):
            mb.box(r * 1.05, 0.03, r * 0.2, (0, top - 0.008, 0), rot=(0, a, 0))
        return mb.mesh('screw_%s_%.3f' % (kind, r), [m['screw'], m['recess']], smooth=True, angle=40)
    return cached(('screw', r, kind), build)


def screw(loc, facing='y', r=0.12, kind='pan'):
    return add(screw_mesh(r, kind), loc=loc, rot=ROT[facing], name='screw')


def fillet_mesh(rl=0.045):
    """Solder fillet around a through-hole lead (cone with concave flank)."""
    def build():
        mb = MB()
        mb.lathe([(rl * 2.4, 0.0), (rl * 1.7, 0.012), (rl * 1.25, 0.035), (rl * 1.02, 0.07), (0, 0.072)], seg=16)
        return mb.mesh('fillet_%.3f' % rl, [mats()['solder']], angle=80)
    return cached(('fillet', rl), build)


def fillet(x, z, rl=0.045, y=Y0):
    return add(fillet_mesh(rl), loc=(x, y, z), name='solder')


def smd(x, z, kind='r', rot=0.0, y=Y0, facing='y'):
    """0603 chip resistor / MLCC."""
    def build():
        m = mats()
        mb = MB()
        L, W, H = 0.16, 0.08, 0.045
        mb.mi = 0
        mb.box(L * 0.7, H, W, (0, H / 2, 0))
        mb.mi = 1
        for s in (-1, 1):
            mb.box(L * 0.16, H * 1.04, W * 1.02, (s * L * 0.42, H / 2, 0))
        return mb.mesh('smd_' + kind, [m['res'] if kind == 'r' else m['mlcc'], m['tin']], bevel=0.008, seg=1, bake=True)
    me = cached(('smd', kind), build)
    if facing == 'y':
        return add(me, loc=(x, y, z), rot=(0, rot, 0), name='smd')
    return add(me, loc=(x, y, z), rot=ROT[facing], name='smd')


def wire(mb, pts, r, mi_a, mi_b=None, period=3, seg=10, samples=None):
    """Insulated wire along a smooth path; with mi_b the insulation is striped (green/yellow PE)."""
    mb.mi = mi_a
    faces = mb.tube(pts, r, seg=seg, samples=samples)
    if mi_b is not None:
        for i, f in enumerate(faces[:-2]):
            if ((i // seg) // period) % 2:
                f.material_index = mi_b
    return faces


# ------------------------------------------------------------------ semiconductors
def to247(x, z, w=1.0, text='MOS\n650V', dot=None):
    """TO-247 power transistor standing on the PCB, front toward -x, tab (+x) on a heatsink."""
    m = mats()

    def build():
        mb = MB()
        mb.mi = 0
        mb.prism([(-0.225, 0.6), (0.185, 0.6), (0.185, 2.2), (-0.12, 2.2), (-0.12, 1.74), (-0.225, 1.64)], w, 'xy')
        mb.mi = 1
        mb.box(0.04, 1.6, w * 0.9, (0.205, 1.4, 0))
        for dz in (-0.3, 0, 0.3):
            mb.box(0.05, 0.16, 0.13, (-0.01, 0.52, dz * w))
            mb.box(0.04, 0.52, 0.07, (-0.01, 0.2, dz * w))
        mb.mi = 2
        mb.box(0.04, 1.78, w * 1.14, (0.21, 1.39, 0))
        return mb.mesh('to247_%.2f' % w, [m['epoxy'], m['tin'], m['pad']], bevel=0.014, seg=2, bake=True)
    me = cached(('to247', w), build)
    add(me, loc=(x, Y0, z), name='to247')
    for dz in (-0.3, 0, 0.3):
        fillet(x - 0.01, z + dz * w, 0.035)
    hr = min(0.13, w * 0.12) * 1.5
    screw((x - 0.12, Y0 + 1.85, z), '-x', hr)
    if text:
        decal(text, w * 0.78, 0.5, (x - 0.229, Y0 + 1.12, z), normal='-x', color='#d2d5da', name='marking')
    if dot is not None:
        decal('', 0.13, 0.13, (x - 0.229, Y0 + 1.47, z - 0.3 * w), normal='-x', shape='disc', bg=dot, name='dot')


def heatsink(xs, zc, depth, h, fin_len, n, name='heatsink'):
    """Extruded aluminium heatsink: base plate at xs (+-0.11 in x), fins toward +x, tapered fins with root fillets."""
    m = mats()
    x0, x1 = xs - 0.11, xs + 0.11
    z0, z1 = zc - depth / 2, zc + depth / 2
    pitch = depth / n
    a, b, rf = 0.05, 0.03, 0.035
    pts = [(x0, z0), (x1, z0)]
    for i in range(n):
        c = z0 + (i + 0.5) * pitch
        cx, cz = x1 + rf, c - a - rf
        pts += [(cx + rf * math.cos(t), cz + rf * math.sin(t)) for t in [PI - (PI / 2) * k / 3 for k in range(4)]]
        tx = x1 + fin_len - b
        pts += [(tx + b * math.cos(t), c + b * math.sin(t)) for t in [-PI / 2 + PI * k / 6 for k in range(7)]]
        cx, cz = x1 + rf, c + a + rf
        pts += [(cx + rf * math.cos(t), cz + rf * math.sin(t)) for t in [1.5 * PI - (PI / 2) * k / 3 for k in range(4)]]
    pts += [(x1, z1), (x0, z1)]
    mb = MB()
    mb.mi = 0
    hf = h * 0.92
    mb.prism(pts, hf, 'xz', c=(0, Y0 + hf / 2, 0))
    mb.box(0.22, h - hf + 0.001, depth, (xs, Y0 + hf + (h - hf) / 2 - 0.0005, zc))
    mb.mi = 1
    for zz in (z0 + 0.25, z1 - 0.25):
        mb.cyl(0.05, 0.25, 12, 'y', (xs, Y0 - 0.1, zz))
    add(mb.mesh(name, [m['alu'], m['tin']], bevel=0.012, seg=2, angle=40), name=name)
    for zz in (z0 + 0.25, z1 - 0.25):
        fillet(xs, zz, 0.05)


def ic(x, z, w, d, h, kind='soic', n=4, text='', y=Y0, facing='y', key=None, lead_axis='x'):
    """IC package. kind: 'soic' (gull-wing leads on the +-x sides, n per side), 'qfp' (n per side on 4 sides),
    'qfn' (pads on 4 sides), 'sot' (3 leads), 'smc' (diode with bent tabs). facing: side the top faces."""
    m = mats()

    def build():
        mb = MB()
        lift = 0.012 if kind in ('soic', 'qfp', 'sot') else 0.0
        mb.mi = 0
        mb.box(w, h, d, (0, lift + h / 2, 0))
        mb.mi = 1
        lw, lt = min(0.05, (d / max(n, 1)) * 0.45), 0.012

        def gull(px, pz, sx, sz):
            # lead from the body side outward along (sx, sz), down to the board
            ox, oz = (w / 2 if sx else 0) * abs(sx), (d / 2 if sz else 0) * abs(sz)
            P0 = Vector((px + sx * (ox - 0.005), lift + h * 0.42, pz + sz * (oz - 0.005)))
            out = Vector((sx, 0, sz))
            path = [P0, P0 + out * 0.035, P0 + out * 0.05 + Vector((0, -(lift + h * 0.42) + lt / 2 + 0.004, 0)),
                    P0 + out * 0.11 + Vector((0, -(lift + h * 0.42) + lt / 2 + 0.004, 0))]
            prof = [(-lt / 2, -lw / 2), (lt / 2, -lw / 2), (lt / 2, lw / 2), (-lt / 2, lw / 2)]
            mb.sweep(path, prof, up=(sz, 0, -sx) if sz else (0, 0, 1))   # 'up' = across the lead
        if kind == 'soic':
            for s in (-1, 1):
                for i in range(n):
                    pz = -d / 2 + d * (i + 0.5) / n
                    gull(0, pz, s, 0)
        elif kind == 'qfp':
            for s in (-1, 1):
                for i in range(n):
                    t = -w / 2 + w * (i + 0.5) / n
                    gull(0, t, s, 0)
                    gull(t, 0, 0, s)
        elif kind == 'sot':
            gull(0, 0, 1, 0)
            for pz in (-d * 0.3, d * 0.3):
                gull(0, pz, -1, 0)
        elif kind == 'qfn':
            for s in (-1, 1):
                for i in range(n):
                    t = -w / 2 + w * (i + 0.5) / n
                    mb.box(0.012, h * 0.25, 0.035, (s * w / 2, h * 0.125, t))
                    mb.box(0.035, h * 0.25, 0.012, (t, h * 0.125, s * d / 2))
        elif kind == 'smc':
            for s in (-1, 1):
                mb.box(0.1, 0.02, d * 0.55, (s * (w / 2 + 0.03), 0.01, 0))
                mb.box(0.02, h * 0.5, d * 0.55, (s * (w / 2 + 0.005), h * 0.25, 0))
        mb.mi = 2
        mb.cyl(min(w, d) * 0.06, 0.004, 12, 'y', (-w / 2 + min(w, d) * 0.15, lift + h + 0.001, -d / 2 + min(w, d) * 0.15))
        return mb.mesh('ic_%s' % kind, [m['epoxy'], m['tin'], m['epoxy_dot']], bevel=min(0.012, h * 0.12), seg=1, bake=True, angle=40)
    me = cached(key or ('ic', kind, round(w, 3), round(d, 3), round(h, 3), n), build)
    lift = 0.012 if kind in ('soic', 'qfp', 'sot') else 0.0
    rot = ROT[facing]
    o = add(me, loc=(x, y, z), rot=rot, name='ic_' + kind)
    if text:
        tw, td = w * 0.82, d * 0.6
        if facing == 'y':
            decal(text, tw, td, (x, y + lift + h + 0.003, z), normal='y', color='#bfc3c9', bold=False, name='marking')
        else:
            dvec = {'+z': (0, 0, 1), '-z': (0, 0, -1), '-x': (-1, 0, 0), '+x': (1, 0, 0)}[facing]
            off = lift + h + 0.003
            nm = {'+z': '+z', '-z': '-z', '-x': '-x', '+x': '+x'}[facing]
            decal(text, tw, td, (x + dvec[0] * off, y + dvec[1] * off, z + dvec[2] * off), normal=nm, color='#bfc3c9', bold=False, name='marking')
    return o


def toll(x, y, z, facing='+x', spin=0.0):
    """TOLL / PQFN power MOSFET (SR, ORing): body with exposed copper drain tab and gull leads."""
    m = mats()

    def build():
        mb = MB()
        mb.mi = 0
        mb.box(0.5, 0.08, 0.42, (0, 0.05, 0.03))
        mb.mi = 1
        mb.box(0.46, 0.012, 0.1, (0, 0.006, -0.22))
        for i in range(8):
            mb.box(0.035, 0.012, 0.09, (-0.2 + i * 0.057, 0.006, 0.26))
        mb.mi = 2
        mb.cyl(0.02, 0.004, 10, 'y', (-0.19, 0.091, 0.18))
        return mb.mesh('toll', [m['epoxy'], m['tin'], m['epoxy_dot']], bevel=0.01, seg=1, bake=True)
    me = cached(('toll',), build)
    base = Vector(ROT[facing])
    return add(me, loc=(x, y, z), rot=(base.x, base.y + spin, base.z) if facing == 'y' else ROT[facing], name='mosfet')


# ------------------------------------------------------------------ passives
def ecap(x, z, r, h, sleeve='sleeve', text='450V\n500µF', snap_in=True, stripe='#c9ced6', y=Y0, face=1.85):
    """Aluminium electrolytic: rubber seal, PVC sleeve with curled top, scored aluminium top,
    polarity stripe and print."""
    m = mats()

    def build():
        mb = MB()
        top = h + 0.06
        mb.mi = 2
        mb.lathe([(0, 0.0), (r * 0.84, 0.0), (r * 0.9, 0.025), (r * 0.94, 0.075)], seg=48)
        mb.mi = 0
        prof = [(r * 0.94, 0.075), (r * 0.99, 0.08), (r, 0.11)]
        if not snap_in:
            prof += [(r, 0.15), (r * 0.955, 0.17), (r * 0.955, 0.2), (r, 0.225)]
        prof += [(r, top - 0.05), (r * 0.997, top - 0.022), (r * 0.98, top - 0.006), (r * 0.95, top + 0.004), (r * 0.91, top)]
        mb.lathe(prof, seg=64)
        mb.mi = 1
        mb.lathe([(r * 0.915, top - 0.004), (r * 0.9, top + 0.006), (r * 0.6, top + 0.01), (0, top + 0.012)], seg=64)
        mb.mi = 3
        for a in (0, PI / 2):
            mb.box(r * 1.15, 0.006, max(0.018, r * 0.035), (0, top + 0.012, 0), rot=(0, a + PI / 4, 0))
        return mb.mesh('ecap_%.2f_%.2f_%s' % (r, h, sleeve), [m[sleeve], m['captop'], m['rubber'], m['steel_dark']], angle=30)
    me = cached(('ecap', r, h, sleeve, snap_in), build)
    add(me, loc=(x, y, z), name='ecap')
    yc = y + 0.11 + (h - 0.12) / 2
    hh = h - 0.2
    decal('−    −    −', 0, hh, (x, yc, z), shape='cyl', r=r + 0.003, ac=face - 1.3, aw=0.5, along_axis=True,
          bg=stripe, color='#1e2b4a' if sleeve == 'sleeve' else '#2b3039', name='stripe')
    if text:
        th = min(hh * 0.7, r * 1.5)
        decal(text, 0, th, (x, yc + hh * 0.05, z), shape='cyl', r=r + 0.003, ac=face, aw=1.15, color='#e6eaf0', name='print')


def polycap(x, z, r=0.26, h=0.75, y=Y0):
    """Solid polymer capacitor: aluminium can, coloured band, rubber seal."""
    m = mats()

    def build():
        mb = MB()
        mb.mi = 2
        mb.lathe([(0, 0.0), (r * 0.85, 0.0), (r * 0.93, 0.05)], seg=40)
        mb.mi = 0
        mb.lathe([(r * 0.93, 0.05), (r, 0.07), (r, h * 0.7), (r * 0.99, h - 0.02), (r * 0.94, h), (0, h + 0.004)], seg=40)
        mb.mi = 1
        mb.lathe([(r * 1.012, h * 0.7), (r * 1.012, h - 0.03), (r * 0.998, h - 0.012)], seg=40)
        mb.mi = 3
        mb.box(r * 1.1, 0.006, 0.018, (0, h + 0.004, 0))
        return mb.mesh('polycap', [m['poly_can'], m['poly_band'], m['rubber'], m['steel_dark']], angle=30)
    add(cached(('polycap', r, h), build), loc=(x, y, z), name='polycap')


def smd_rows(cx, cz, nx, nz, dx=0.22, dz=0.16, kinds='rc', y=Y0, rot=0.0):
    k = 0
    for i in range(nx):
        for j in range(nz):
            smd(cx + (i - (nx - 1) / 2) * dx, cz + (j - (nz - 1) / 2) * dz, kinds[k % len(kinds)], rot, y)
            k += 1


def relay(x, z, w, h, d, top_text, color='relay', yb=Y0):
    m = mats()

    def build():
        mb = MB()
        mb.mi = 0
        mb.box(w, h * 0.93, d, (0, h * 0.07 + h * 0.465, 0))
        mb.mi = 1
        mb.box(w * 0.97, h * 0.07, d * 0.97, (0, h * 0.035, 0))
        mb.box(w * 1.006, 0.02, d * 1.006, (0, h * 0.2, 0))
        return mb.mesh('relay_%s' % color, [m[color], m['relay_dark']], bevel=0.035, seg=3, bake=True)
    add(cached(('relay', w, h, d, color), build), loc=(x, yb, z), name='relay')
    decal(top_text, w * 0.78, d * 0.62, (x, yb + h + 0.003, z), normal='y', bg='#e9edf2', color='#20242a', size=0.85, name='label')


def xcap(x, z, w=0.7, h=1.0, d=1.4, text='X2  2.2µF\n310V~  MKP'):
    m = mats()

    def build():
        mb = MB()
        mb.mi = 0
        mb.box(w, h, d, (0, h / 2 + 0.03, 0))
        mb.mi = 1
        for s in (-1, 1):
            mb.box(0.05, 0.1, 0.05, (0, 0.0, s * d * 0.38))
        return mb.mesh('xcap', [m['xcap'], m['tin']], bevel=0.06, seg=3, bake=True)
    add(cached(('xcap', w, h, d), build), loc=(x, Y0, z), name='xcap')
    decal(text, d * 0.85, w * 0.7, (x, Y0 + h + 0.033, z), normal='y', rot=(0, -PI / 2, 0), color='#2a2a22', bold=True, name='print')


def ycap(x, z, y, r=0.34, t=0.12, text='Y1\n2.2nF'):
    """Disc ceramic Y capacitor, face toward +-z, kinked leads to the PCB."""
    m = mats()

    def build():
        mb = MB()
        mb.mi = 0
        prof = [(0, -t / 2), (r * 0.8, -t / 2), (r * 0.97, -t * 0.32), (r, 0), (r * 0.97, t * 0.32), (r * 0.8, t / 2), (0, t / 2)]
        mb.lathe(prof, seg=36, axis='z')
        mb.mi = 1
        for dx in (-0.12, 0.12):
            mb.tube([(dx, -r * 0.6, 0), (dx, -r - 0.05, 0), (dx * 1.25, -r - 0.12, 0.05), (dx * 1.25, -(y - Y0) - 0.08, 0.05)], 0.022, seg=8)
        return mb.mesh('ycap', [m['ycap'], m['tin']], angle=40)
    add(cached(('ycap', r, t, y), build), loc=(x, y, z), name='ycap')
    for dx in (-0.12, 0.12):
        fillet(x + dx * 1.25, z + 0.05, 0.022)
    decal(text, r * 1.15, r * 0.85, (x, y, z + t / 2 + 0.003), normal='+z', color='#e8eef8', name='print')


def ntc(x, z, y, r=0.42, t=0.14, text='NTC\n5Ω'):
    m = mats()

    def build():
        mb = MB()
        mb.mi = 0
        prof = [(0, -t / 2), (r * 0.82, -t / 2), (r * 0.97, -t * 0.3), (r, 0), (r * 0.97, t * 0.3), (r * 0.82, t / 2), (0, t / 2)]
        mb.lathe(prof, seg=36, axis='x')
        mb.mi = 1
        for dz in (-0.15, 0.15):
            mb.tube([(0, -r * 0.6, dz), (0, -r - 0.06, dz), (0.04, -r - 0.14, dz * 1.1), (0.04, -(y - Y0) - 0.08, dz * 1.1)], 0.024, seg=8)
        return mb.mesh('ntc', [m['ntc'], m['tin']], angle=40)
    add(cached(('ntc', r, t, y), build), loc=(x, y, z), name='ntc')
    for dz in (-0.15, 0.15):
        fillet(x + 0.04, z + dz * 1.1, 0.024)
    decal(text, r * 1.2, r * 0.9, (x - t / 2 - 0.003, y, z), normal='-x', color='#e3e6e0', name='print')


def filmcap(x, z, w=0.5, h=0.9, d=0.6, text='MKP\n47nF\n1kV'):
    m = mats()

    def build():
        mb = MB()
        mb.mi = 0
        mb.box(w, h, d, (0, h / 2 + 0.02, 0))
        return mb.mesh('filmcap', [m['film']], bevel=0.05, seg=3, bake=True)
    add(cached(('film', w, h, d), build), loc=(x, Y0, z), name='filmcap')
    decal(text, d * 0.8, h * 0.6, (x - w / 2 - 0.003, Y0 + h * 0.55, z), normal='-x', color='#f0e6e6', name='print')


def fuse(x, z, yc, L=0.95, r=0.2, text='T25A  300V'):
    """Ceramic cartridge fuse in two PCB clips (axis along x)."""
    m = mats()
    mb = MB()
    mb.mi = 0
    mb.lathe([(0, -L / 2 + 0.05), (r, -L / 2 + 0.05), (r, L / 2 - 0.05), (0, L / 2 - 0.05)], seg=32, axis='x')
    mb.mi = 1
    for s in (-1, 1):
        c = s * (L / 2 - 0.05)
        mb.lathe([(0, -0.08), (r * 1.08, -0.08), (r * 1.1, -0.06), (r * 1.1, 0.06), (r * 1.08, 0.08), (0, 0.08)], seg=32, axis='x', c=(c, 0, 0))
    mb.mi = 2
    for s in (-1, 1):
        c = s * (L / 2 - 0.05)
        prof = [(r * 1.12, -0.06), (r * 1.25, -0.06), (r * 1.25, 0.06), (r * 1.12, 0.06)]
        mb.loft_loop(prof, 20, a0=-0.35 * PI, a1=1.35 * PI, axis='x', c=(c, 0, 0))
        hg = (yc - Y0) - r * 1.15
        mb.box(0.12, hg, 0.4, (c, -(yc - Y0) + hg / 2, 0))
        for dz in (-0.12, 0.12):
            mb.box(0.05, 0.2, 0.05, (c, -(yc - Y0) - 0.06, dz))
    add(mb.mesh('fuse', [m['ceramic'], m['tin'], m['tin']], angle=40), loc=(x, yc, z), name='fuse')
    decal(text, 0, L * 0.6, (x, yc, z), shape='cyl', r=r + 0.003, ac=PI, aw=1.2, along_axis=True,
          rot=(0, 0, -PI / 2), color='#2b2b2b', name='print')


# ------------------------------------------------------------------ magnetics
def _se(t, n):
    c, s = math.cos(t), math.sin(t)
    return (math.copysign(abs(c) ** (2 / n), c), math.copysign(abs(s) ** (2 / n), s))


def toroid(x, z, yc, R, tube, core='core_emi', windings=((0.5 * PI, 0.75 * PI),), rw=0.035, base=True, key=None):
    """Vertical toroid (axis along x) with helical windings. windings: list of (centre angle, arc);
    angle 0 = bottom, PI/2 = +z side, PI = top."""
    m = mats()
    a, b, n = tube * 0.95, tube * 1.02, 3.2

    def P(phi, psi, off):
        cs, sn = _se(psi, n)
        rr = R + (a + off) * cs
        return Vector(((b + off) * sn, -rr * math.cos(phi), rr * math.sin(phi)))

    def build():
        mb = MB()
        mb.mi = 0
        prof = [(R + a * cs, b * sn) for cs, sn in (_se(TAU * i / 40, n) for i in range(40))]
        mb.loft_loop(prof, 96, axis='x')
        mb.mi = 1
        ypcb = Y0 - yc - 0.06
        for wi, (pc, arc) in enumerate(windings):
            inner = (R - a) * arc
            N = max(4, int(inner / (2 * rw * 1.06)))
            spt = 18
            pts = []
            for i in range(N * spt + 1):
                s = i / (N * spt)
                pts.append(P(pc - arc / 2 + arc * s, TAU * N * s, rw))

            def lead(p, side):
                if p.y < -R * 0.55:          # end near the bottom: straight down
                    return [p + Vector((0, -0.06, 0)), Vector((p.x, ypcb + 0.16, p.z * 0.92)), Vector((p.x, ypcb, p.z * 0.92))]
                ax = (b + rw * 3) * side     # end near the top: down across the toroid face
                return [Vector((ax * 0.6, p.y + 0.02, p.z)), Vector((ax, p.y - 0.12, p.z * 0.97)),
                        Vector((ax, ypcb + 0.2, p.z * 0.75)), Vector((ax, ypcb, p.z * 0.75))]
            side = 1 if wi % 2 == 0 else -1
            l0, l1 = lead(pts[0], side), lead(pts[-1], side)
            mb.tube(list(reversed(l0)) + pts + l1, rw, seg=8, smooth_path=False)
        if base:
            mb.mi = 2
            bw, bd = R * 1.1, (R + a) * 1.6
            mb.box(bw, 0.14, bd, (0, Y0 - yc + 0.07, 0))
            for s in (-1, 1):
                mb.box(bw * 0.9, 0.14, 0.18, (0, Y0 - yc + 0.17, s * (R * 0.55)))
        return mb.mesh('toroid_%s' % core, [m[core], m['enamel'], m['plastic_matte']], angle=36)
    me = cached(key or ('toroid', R, tube, core, windings, rw, base), build)
    add(me, loc=(x, yc, z), name='toroid')


def ecore(x, z, w, h, d, style='round', turns=None, key=None):
    """E-core inductor on the PCB: split ferrite core (outer legs at +-z), winding visible on +-x."""
    m = mats()
    pt, lt = h * 0.16, d * 0.15

    def build():
        mb = MB()
        mb.mi = 0
        gap = 0.006
        mid = h / 2
        mb.box(w, pt, d, (0, pt / 2, 0))
        mb.box(w, pt, d, (0, h - pt / 2, 0))
        for s in (-1, 1):
            zc = s * (d / 2 - lt / 2)
            mb.box(w, mid - pt - gap / 2, lt, (0, pt + (mid - pt - gap / 2) / 2, zc))
            mb.box(w, mid - pt - gap / 2, lt, (0, mid + gap / 2 + (mid - pt - gap / 2) / 2, zc))
        # bobbin flanges
        mb.mi = 2
        hx, hz = w * 0.6, (d - 2 * lt - 0.03) / 2
        for yy in (pt + 0.015, h - pt - 0.015):
            mb.prism(rrect(2 * hx + 0.06, 2 * hz + 0.02, 0.08, 3), 0.03, 'xz', c=(0, yy, 0))
        # winding turns
        mb.mi = 1
        y_lo, y_hi = pt + 0.04, h - pt - 0.04
        if style == 'edgewise':
            k = turns or 6
            pitch = (y_hi - y_lo) / k
            # flat copper wound on edge: rectangular section, radial width 0.13 inward from the outline
            e = 0.012
            prof = [(e, -pitch * 0.42), (0.13 - e, -pitch * 0.42), (0.13, -pitch * 0.42 + e), (0.13, pitch * 0.42 - e),
                    (0.13 - e, pitch * 0.42), (e, pitch * 0.42), (0, pitch * 0.42 - e), (0, -pitch * 0.42 + e)]
            for i in range(k):
                yy = y_lo + pitch * (i + 0.5)
                loop = [(px, yy, pz) for (px, pz) in rrect(2 * hx, 2 * hz, min(hx, hz) * 0.55, 6)]
                mb.sweep(loop, prof, closed=True, up=(0, 1, 0))
        else:
            rw = 0.042
            k = turns or max(3, int((y_hi - y_lo) / (2 * rw * 1.02)))
            for i in range(k):
                yy = y_lo + rw + (y_hi - y_lo - 2 * rw) * i / max(1, k - 1)
                loop = [(px, yy, pz) for (px, pz) in rrect(2 * (hx - rw), 2 * (hz - rw), min(hx, hz) * 0.5, 6)]
                mb.tube(loop, rw, seg=8, closed=True, smooth_path=False, up=(0, 1, 0))
        # terminations into the board
        mb.mi = 1
        for s in (-1, 1):
            mb.tube([(s * (hx - 0.05), y_lo + 0.05, 0.1 * s), (s * (hx + 0.06), y_lo - 0.02, 0.1 * s), (s * (hx + 0.08), -0.1, 0.1 * s)],
                    0.045 if style == 'edgewise' else 0.035, seg=8)
        return mb.mesh('ecore_%s' % style, [m['ferrite'], m['copper'] if style == 'edgewise' else m['enamel'], m['plastic_matte']],
                       angle=36)
    me = cached(key or ('ecore', w, h, d, style, turns), build)
    add(me, loc=(x, Y0, z), name='inductor')
    for s in (-1, 1):
        fillet(x + s * (w * 0.6 + 0.08), z + 0.1 * s, 0.045)


def transformer(tx, tz, w, d, H, key=None):
    """Planar-ish power transformer: bobbin base with pins, split E cores (legs at +-z), primary under yellow
    tape (-x half) and copper-foil secondary (+x half) with bent copper terminations, steel core clip."""
    m = mats()
    pt, lt = 0.4, 0.35
    legH = H - 0.15 - 2 * pt
    ww, wd, wh = (w + 0.4) / 2, d - 2 * lt - 0.1, legH * 0.9
    wy0 = 0.15 + pt + legH * 0.05

    def half_rr(sign, rc=0.32, n=6):
        """Half of a rounded rectangle (x*sign >= 0), as an (x, z) outline."""
        cx = sign * (ww - rc)
        pts = [(0.0, -wd / 2)]
        a0 = -PI / 2 if sign > 0 else 1.5 * PI
        for (cz, start) in ((-wd / 2 + rc, a0), (wd / 2 - rc, a0 + sign * PI / 2)):
            for i in range(n + 1):
                a = start + sign * (PI / 2) * i / n
                pts.append((cx + rc * math.cos(a), cz + rc * math.sin(a)))
        pts.append((0.0, wd / 2))
        return pts

    def build():
        mb = MB()
        # bobbin base + pin header (-x side)
        mb.mi = 3
        mb.box(w + 0.3, 0.15, d + 0.2, (0, 0.075, 0))
        mb.box(0.25, 0.32, d * 0.9, (-ww - 0.05, 0.16, 0))
        # ferrite
        mb.mi = 0
        gap = 0.006
        mb.box(w, pt, d, (0, 0.15 + pt / 2, 0))
        mb.box(w, pt, d, (0, H - pt / 2, 0))
        half = legH / 2 - gap / 2
        for s in (-1, 1):
            zc = s * (d / 2 - lt / 2)
            mb.box(w, half, lt, (0, 0.15 + pt + half / 2, zc))
            mb.box(w, half, lt, (0, H - pt - half / 2, zc))
        # primary: yellow tape (-x half), margin bands
        lpoly, rpoly = half_rr(-1), half_rr(1)
        mb.mi = 1
        mb.prism(lpoly, wh - 0.12, 'xz', c=(0, wy0 + wh / 2, 0))
        mb.mi = 4
        for yy in (wy0 + 0.03, wy0 + wh - 0.03):
            f = mb.prism(lpoly, 0.06, 'xz', c=(0, yy, 0))
            mb.transform(f, scale=(1.01, 1, 1.01))
        # secondary: copper foil layers with kapton between
        nl = 6
        lay = wh / nl
        for i in range(nl):
            yy = wy0 + lay * (i + 0.5)
            mb.mi = 2
            f = mb.prism(rpoly, lay * 0.78, 'xz', c=(0, yy, 0))
            mb.mi = 5
            f = mb.prism(rpoly, lay * 0.24, 'xz', c=(0, yy + lay * 0.5, 0))
            mb.transform(f, loc=(0, 0, 0), scale=(0.985, 1, 0.985))
        # pins (-x)
        mb.mi = 6
        for dz in (-0.36, -0.12, 0.12, 0.36):
            mb.box(0.06, 0.75, 0.06, (-ww - 0.05, 0.22, dz * d))
            mb.mi = 7
            mb.cyl(0.045, 0.1, 10, 'y', (-ww - 0.05, 0.4, dz * d))
            mb.mi = 6
        # copper straps (+x) down to the board, toward the SR card
        mb.mi = 2
        prof = [(-0.04, -0.2), (0.04, -0.2), (0.04, 0.2), (-0.04, 0.2)]
        for dz in (-0.22, 0.22):
            path = [(ww - 0.12, 1.25, dz * d), (ww + 0.06, 1.25, dz * d), (ww + 0.1, 1.2, dz * d), (ww + 0.1, 0.16, dz * d),
                    (ww + 0.14, 0.05, dz * d), (ww + 0.25, 0.04, dz * d), (ww + 0.72, 0.04, dz * d)]
            mb.sweep(catmull([Vector(p) for p in path], 40), prof, up=(0, 0, 1))
        # steel clip over the core
        mb.mi = 6
        cp = [(0, 0.15 + pt + 0.05, -d / 2 - 0.02), (0, H + 0.02, -d / 2 - 0.02), (0, H + 0.02, d / 2 + 0.02), (0, 0.15 + pt + 0.05, d / 2 + 0.02)]
        mb.sweep(catmull([Vector(p) for p in cp], 60), [(-0.015, -0.16), (0.015, -0.16), (0.015, 0.16), (-0.015, 0.16)], up=(1, 0, 0))
        return mb.mesh('transformer', [m['ferrite'], m['tape'], m['copper'], m['plastic'], m['tape_dark'], m['kapton'], m['steel'], m['enamel']],
                       angle=34)
    me = cached(key or ('xfmr', w, d, H), build)
    add(me, loc=(tx, Y0, tz), name='transformer')


# ------------------------------------------------------------------ boards
def card(x, z, w, h, t=0.08, mat='pcb_card', yb=Y0, header=True):
    """Vertical daughter card (plane x-y), thickness along z, with rounded top corners and a pin header."""
    m = mats()
    mb = MB()
    mb.mi = 0
    poly = [(-w / 2, 0), (w / 2, 0)] + [(w / 2 - 0.12 + 0.12 * math.cos(a), h - 0.12 + 0.12 * math.sin(a)) for a in [PI / 2 * k / 4 for k in range(5)]] + \
           [(-w / 2 + 0.12 + 0.12 * math.cos(a), h - 0.12 + 0.12 * math.sin(a)) for a in [PI / 2 + PI / 2 * k / 4 for k in range(5)]]
    mb.prism(poly, t, 'xy')
    if header:
        mb.mi = 1
        mb.box(w * 0.82, 0.12, 0.2, (0, 0.06, 0))
        mb.mi = 2
        for i in range(12):
            mb.box(0.03, 0.06, 0.03, (-w * 0.38 + i * w * 0.069, 0.14, 0))
    return mb.mesh('card', [m[mat], m['plastic'], m['gold']], bevel=0.008, seg=1, angle=40)


def sr_board(x, zc, label, h=2.2, d=2.6, zs=(-0.8, 0, 0.8), ys=(0.7, 1.45)):
    """Vertical SR card (plane y-z at x) with TOLL MOSFETs on both faces and a copper bar on top."""
    m = mats()
    k = d / 2.6

    def build():
        mb = MB()
        mb.mi = 0
        mb.box(0.12, h, d, (0, h / 2, 0))
        mb.mi = 1
        mb.box(0.22, 0.18, d, (0, h + 0.09, 0))
        for dz in (-1.0, -0.33, 0.33, 1.0):
            mb.box(0.3, 0.05, 0.12, (0, h + 0.2, dz * k))
        mb.mi = 2
        for dz in (-0.33, 0.33):
            mb.cyl(0.06, 0.05, 12, 'y', (0, h + 0.205, dz * k))
        return mb.mesh('sr_board', [m['pcb_card'], m['copper'], m['screw']], bevel=0.008, seg=1, bake=True)
    add(cached(('sr_board', h, d), build), loc=(x, Y0, zc), name='sr_card')
    for f in (-1, 1):
        for dz in zs:
            for yy in ys:
                toll(x + f * 0.06, Y0 + yy, zc + dz, '+x' if f > 0 else '-x')
    decal(label, 0.6, 0.16, (x - 0.062, Y0 + h - 0.18, zc + d * 0.33), normal='-x', color='#eef2ee', name='silk')


def gbj(x, z, yb, t=0.35, h=1.6, d=2.4, text='GBJ3510\n35A  1000V', heat_x=None):
    """GBJ bridge rectifier standing against a heatsink (+x side): flat epoxy body with a through-bolt,
    chamfered pin-1 corner, four leads down to the PCB, front marking toward -x."""
    m = mats()

    def build():
        mb = MB()
        mb.mi = 0
        poly = [(-d / 2, 0), (d / 2, 0), (d / 2, h - 0.14), (d / 2 - 0.14, h), (-d / 2, h)]
        f = mb.prism(poly, t, 'xy')
        mb.transform(f, rot=(0, -PI / 2, 0))
        mb.mi = 1
        for dz in (-0.75, -0.25, 0.25, 0.75):
            mb.box(0.03, 0.12, 0.13, (0, -0.03, dz * d / 2.4))
            mb.box(0.025, yb - Y0 + 0.12, 0.06, (0, -(yb - Y0) / 2 + 0.02, dz * d / 2.4))
        mb.mi = 2
        mb.cyl(0.11, t + 0.002, 20, 'x', (0, h * 0.55, 0))
        return mb.mesh('gbj', [m['epoxy'], m['tin'], m['recess']], bevel=0.02, seg=2, bake=True, angle=40)
    add(cached(('gbj', t, h, d, yb), build), loc=(x, yb, z), name='bridge')
    for dz in (-0.75, -0.25, 0.25, 0.75):
        fillet(x, z + dz * d / 2.4, 0.03)
    screw((x - t / 2, yb + h * 0.55, z), '-x', 0.15)
    decal(text, d * 0.62, h * 0.24, (x - t / 2 - 0.003, yb + h * 0.22, z), normal='-x', color='#c9ccd1', name='marking')
    decal('+    ~    ~    −', d * 0.9, h * 0.12, (x - t / 2 - 0.003, yb + 0.1, z), normal='-x', color='#c9ccd1', name='marking')


def card_edge(x0=14.4, x1=16.0, w=5.6, y=0.42, t=0.16, sig=None, power=None):
    """CRPS card-edge output: PCB tongue with chamfered leading edge and a key slot, gold fingers top
    and bottom (narrow signal fingers, wide power blades), vias stitching the power blades."""
    m = mats()
    sig = sig or [(-2.6 + i * 0.15, 0.1, L) for i, L in enumerate((1.0, 0.8, 1.0, 1.0, 0.65, 1.0, 1.0, 0.8, 1.0, 1.0))]
    power = power or [(-0.65, 0.8, 1.3), (0.3, 0.8, 1.15), (1.25, 0.8, 1.15), (2.2, 0.8, 1.3)]
    key_z, key_w, key_d = -1.07, 0.12, 0.5
    ch = 0.04
    outline = [(x0, -w / 2), (x1 - ch, -w / 2), (x1, -w / 2 + ch), (x1, key_z - key_w / 2), (x1 - key_d, key_z - key_w / 2),
               (x1 - key_d, key_z + key_w / 2), (x1, key_z + key_w / 2), (x1, w / 2 - ch), (x1 - ch, w / 2), (x0, w / 2)]
    mb = MB()
    mb.mi = 0
    mb.prism(outline, t, 'xz', c=(0, y, 0))
    me = mb.mesh('card_edge', [m['pcb'], m['fr4']], bevel=0.006, seg=1, angle=40)
    for p in me.polygons:
        p.material_index = 0 if abs(p.normal.y) > 0.5 else 1
    add(me, name='card_edge')
    mb = MB()
    mb.mi = 0
    for (zc, fw, L) in sig + power:
        for s in (-1, 1):
            mb.box(L, 0.012, fw, (x1 - 0.03 - L / 2, y + s * (t / 2 + 0.006), zc))
    mb.mi = 1
    for (zc, fw, L) in power:
        for i in range(3):
            for j in range(2):
                mb.cyl(0.035, t + 0.03, 12, 'y', (x1 - L - 0.12 - j * 0.12, y, zc - fw * 0.3 + i * fw * 0.3))
    add(mb.mesh('fingers', [m['gold'], m['tin']], bevel=0.003, seg=1, angle=40), name='fingers')
    decal('+12V      +12V      PGND      PGND', w * 0.62, 0.14, (x0 + 0.13, y + t / 2 + 0.002, 0.8), normal='y', rot=(0, PI / 2, 0),
          color='#e6efe8', name='silk')


def shunt(cx, z, text='R0.2m'):
    """Manganin bridge shunt soldered to two copper pads (current sense)."""
    m = mats()
    mb = MB()
    mb.mi = 0
    for x in (cx - 0.45, cx + 0.45):
        mb.box(0.36, 0.04, 0.72, (x, Y0 + 0.02, z))
    mb.mi = 1
    path = round_poly([(cx - 0.6, Y0 + 0.075, z), (cx - 0.4, Y0 + 0.075, z), (cx - 0.4, Y0 + 0.38, z), (cx + 0.4, Y0 + 0.38, z),
                       (cx + 0.4, Y0 + 0.075, z), (cx + 0.6, Y0 + 0.075, z)], 0.07, 6)
    mb.sweep(path, [(-0.035, -0.3), (0.035, -0.3), (0.035, 0.3), (-0.035, 0.3)], up=(0, 0, 1))
    add(mb.mesh('shunt', [m['copper'], m['manganin']], bevel=0.008, seg=2, angle=40), name='shunt')
    decal(text, 0.5, 0.2, (cx, Y0 + 0.4155, z), normal='y', color='#3a3a36', name='print')


# ------------------------------------------------------------------ fan
def fan(fx, fy, fz, S_=3.4, D=1.0, hub_text='12V DC\n0.95A', cable=True, scale=1.0, rotor='fanblades'):
    """40 mm-class fan (axis x): two flanges, venturi ring, corner posts, rear motor struts.
    Rotor (hub + 7 swept, twisted blades) under the empty named by 'rotor' at the axis.
    scale shrinks the whole fan about its centre (dc800 has two smaller fans, rotors 'fanblades' and 'fanblades_2')."""
    if scale != 1.0:
        unit = sub('fan_unit', (fx, fy, fz))
        unit.scale = (scale, scale, scale)
        with under(unit):
            return fan(0.0, 0.0, 0.0, S_, D, hub_text, cable, 1.0, rotor)
    m = mats()
    mb = MB()
    holes = [circle(1.62, 72)] + [circle(0.12, 16, sz, sy) for sz in (-1.42, 1.42) for sy in (-1.42, 1.42)]
    for xo in (-D / 2 + 0.09, D / 2 - 0.09):
        me_fl = curve_panel('fan_flange', rrect(S_, S_, 0.28, 5), holes, 0.18, bevel=0.025, bres=2, plane='zy', c=(xo, 0, 0))
        add(me_fl, loc=(fx, fy, fz), name='fan_flange').data.materials.append(m['fanplastic'])
    mb.mi = 0
    mb.lathe([(1.62, -D / 2 + 0.17), (1.62, D / 2 - 0.17), (1.74, D / 2 - 0.17), (1.74, -D / 2 + 0.17)], seg=72, axis='x')
    for sz in (-1.42, 1.42):
        for sy in (-1.42, 1.42):
            mb.lathe([(0.12, -D / 2 + 0.17), (0.12, D / 2 - 0.17), (0.21, D / 2 - 0.17), (0.21, -D / 2 + 0.17)], seg=16, axis='x', c=(0, sy, sz))
            ang = math.atan2(sy, sz)
            f = mb.box(D - 0.34, 0.08, 0.5, (0, 0, 0))
            mb.transform(f, loc=(0, 1.62 * 0.0, 0), rot=(-ang, 0, 0))
            mb.transform(f, loc=(0, math.sin(ang) * 1.88, math.cos(ang) * 1.88))
    # rear motor base + 4 struts
    xr = D / 2 - 0.1
    mb.lathe([(0, xr - 0.06), (0.6, xr - 0.06), (0.6, xr + 0.06), (0, xr + 0.06)], seg=40, axis='x')
    for k in range(4):
        a0 = PI / 4 + k * PI / 2
        pts = []
        for i in range(9):
            t = i / 8
            rr = 0.55 + (1.66 - 0.55) * t
            a = a0 + 0.35 * t
            pts.append(Vector((xr, rr * math.cos(a), rr * math.sin(a))))
        mb.sweep(pts, [(-0.035, -0.06), (0.035, -0.06), (0.035, 0.06), (-0.035, 0.06)], up=(1, 0, 0))
    add(mb.mesh('fan_frame', [m['fanplastic']], angle=36), loc=(fx, fy, fz), name='fan_frame')
    # rotor
    rot = sub(rotor, (fx, fy, fz))
    with under(rot):
        mb = MB()
        mb.mi = 0
        mb.lathe([(0, -0.43), (0.42, -0.43), (0.53, -0.41), (0.59, -0.36), (0.6, -0.3), (0.6, 0.36), (0.0, 0.36)], seg=56, axis='x')
        r0, r1, ns, nt = 0.57, 1.56, 12, 9
        th = 0.045
        for bi in range(7):
            ai = bi * TAU / 7
            top, bot = [], []
            for i in range(ns + 1):
                s = i / ns
                r = r0 + (r1 - r0) * s
                da = 0.62 + 0.3 * s
                A = 0.62 - 0.22 * s
                ac = ai + 0.3 * s * s
                rowt, rowb = [], []
                for j in range(nt + 1):
                    t = j / nt - 0.5
                    al = ac + t * da
                    xx = -t * A - 0.05 * (1 - 4 * t * t)
                    p = Vector((xx, r * math.cos(al), r * math.sin(al)))
                    tk = th * (0.55 + 0.45 * (1 - 4 * t * t)) * (1 - 0.35 * s)
                    rowt.append(mb.bm.verts.new(p + Vector((-tk / 2, 0, 0))))
                    rowb.append(mb.bm.verts.new(p + Vector((tk / 2, 0, 0))))
                top.append(rowt)
                bot.append(rowb)
            fs = []
            for i in range(ns):
                for j in range(nt):
                    fs.append(mb.bm.faces.new((top[i][j], top[i][j + 1], top[i + 1][j + 1], top[i + 1][j])))
                    fs.append(mb.bm.faces.new((bot[i][j], bot[i + 1][j], bot[i + 1][j + 1], bot[i][j + 1])))
            for i in range(ns):
                for j in (0, nt):
                    fs.append(mb.bm.faces.new((top[i][j], top[i + 1][j], bot[i + 1][j], bot[i][j])))
            for j in range(nt):
                fs.append(mb.bm.faces.new((top[ns][j], top[ns][j + 1], bot[ns][j + 1], bot[ns][j])))
                fs.append(mb.bm.faces.new((top[0][j], bot[0][j], bot[0][j + 1], top[0][j + 1])))
            bmesh.ops.recalc_face_normals(mb.bm, faces=fs)
        add(mb.mesh('fan_rotor', [m['fanplastic']], angle=50), name='fan_rotor')
        decal(hub_text, 0.84, 0.84, (-0.433, 0, 0), normal='-x', shape='disc', bg='#c9a440', color='#2a2214', size=0.62, name='hub_label')
    if not cable:
        return
    # cable: 3 wires from the frame to a header on the PCB
    mb = MB()
    for i, mk in enumerate(('w_red', 'w_black', 'w_blue')):
        o = (i - 1) * 0.07
        wire(mb, [(D / 2 - 0.05, -1.55, 1.45 + o), (D / 2 + 0.25, -1.62, 1.35 + o), (D / 2 + 0.6, -1.66, 1.0 + o),
                  (D / 2 + 1.0, Y0 - fy + 0.3, 0.95 + o), (D / 2 + 1.2, Y0 - fy + 0.18, 0.95 + o)], 0.032, ('w_red', 'w_black', 'w_blue').index(mk), seg=8)
    mb.mi = 3
    mb.box(0.3, 0.22, 0.34, (D / 2 + 1.33, Y0 - fy + 0.11, 0.95))
    add(mb.mesh('fan_cable', [m['w_red'], m['w_black'], m['w_blue'], m['white']], angle=40), loc=(fx, fy, fz), name='fan_cable')


# ------------------------------------------------------------------ housing pieces
def honeycomb(cz, cy, R, hr=0.1, web=0.04):
    """Hex holes (pointy-top) inside a circle, as (z, y) loops."""
    px = math.sqrt(3) * hr + web
    py = px * math.sqrt(3) / 2
    out = []
    rows = int(R / py) + 2
    for j in range(-rows, rows + 1):
        yy = cy + j * py
        off = px / 2 if j % 2 else 0
        cols = int(R / px) + 2
        for i in range(-cols, cols + 1):
            zz = cz + i * px + off
            if math.hypot(zz - cz, yy - cy) + hr <= R:
                out.append([(zz + hr * math.cos(PI / 2 + k * PI / 3), yy + hr * math.sin(PI / 2 + k * PI / 3)) for k in range(6)])
    return out


def hex_field(x0, x1, z0, z1, hr=0.09, web=0.035):
    """Hex holes over a rectangle, as (x, z) loops."""
    px = math.sqrt(3) * hr + web
    py = px * math.sqrt(3) / 2
    out = []
    j = 0
    zz = z0 + hr
    while zz <= z1 - hr:
        off = px / 2 if j % 2 else 0
        xx = x0 + hr + off
        while xx <= x1 - hr:
            out.append([(xx + hr * math.cos(PI / 2 + k * PI / 3), zz + hr * math.sin(PI / 2 + k * PI / 3)) for k in range(6)])
            xx += px
        zz += py
        j += 1
    return out


def busbar_connector():
    """52 V / RTN busbar clip connector at the rear (x 14.4..16.6), signal block, internal copper bars."""
    m = mats()
    mb = MB()
    # internal bars on the PCB + bolts
    mb.mi = 1
    for zc in (-1.1, 1.3):
        mb.box(0.62, 0.1, 0.9, (14.12, Y0 + 0.05, zc))
    # housing
    mb.mi = 0
    mb.box(1.0, 2.4, 6.2, (14.9, 0.2 + 1.2, 0))
    for zc in (-1.1, 1.3):
        for (bw, bh, bd, by, bz) in ((0.1, 0.1, 1.0, 2.5, 0), (0.1, 0.1, 1.0, 0.5, 0), (0.1, 2.1, 0.1, 1.5, -0.5), (0.1, 2.1, 0.1, 1.5, 0.5)):
            mb.box(bw, bh, bd, (15.42, by, zc + bz))
    for zz in (-3.25, 3.25):
        mb.box(0.8, 0.12, 0.5, (14.9, 0.26, zz))
    # signal block
    mb.box(0.7, 0.8, 1.1, (15.75, 1.4, -2.6))
    mb.mi = 4
    for i in range(6):
        mb.box(0.5, 0.06, 0.06, (16.3, 1.25 + (i % 2) * 0.3, -2.95 + (i // 2) * 0.35))
    # clips
    for zc in (-1.1, 1.3):
        for s in (-1, 1):
            mb.mi = 2
            poly = [(15.375, 0.65), (16.5, 0.65), (16.625, 0.78), (16.625, 2.22), (16.5, 2.35), (15.375, 2.35)]
            mb.prism(poly, 0.1, 'xy', c=(0, 0, zc + s * 0.24))
            f = mb.box(0.25, 1.6, 0.06, (0, 0, 0))
            mb.transform(f, rot=(0, -s * 0.45, 0))
            mb.transform(f, loc=(16.7, 1.5, zc + s * 0.27))
            for xx in (15.95, 16.2, 16.45):
                mb.cyl(0.05, 1.3, 12, 'y', (xx, 1.5, zc + s * 0.165))
            mb.mi = 3
            mb.box(0.95, 1.35, 0.03, (15.95, 1.5, zc + s * 0.305))
    me = mb.mesh('busbar_connector', [m['plastic'], m['copper'], m['copper'], m['steel'], m['gold']], bevel=0.012, seg=2, angle=40)
    add(me, name='connector')
    for zc in (-1.1, 1.3):
        for dz in (-0.25, 0.25):
            screw((14.12, Y0 + 0.1, zc + dz), 'y', 0.09)
    for zz in (-3.25, 3.25):
        screw((14.9, 0.32, zz), 'y', 0.12)
    decal('+52V', 0.7, 0.32, (14.9, 2.663, -1.1), normal='y', rot=(0, PI / 2, 0), color='#f2f2f2', name='print')
    decal('RTN', 0.7, 0.32, (14.9, 2.663, 1.3), normal='y', rot=(0, PI / 2, 0), color='#f2f2f2', name='print')
    decal('SIG', 0.5, 0.24, (15.75, 1.803, -2.6), normal='y', rot=(0, PI / 2, 0), color='#f2f2f2', name='print')


# ------------------------------------------------------------------ more packages / pieces
def round_poly(pts, r, n=6):
    """Polyline with every interior corner replaced by a smooth (quadratic) fillet of size r."""
    P = [Vector(p) for p in pts]
    out = [P[0]]
    for i in range(1, len(P) - 1):
        A, B, Cc = P[i - 1], P[i], P[i + 1]
        d1, d2 = (B - A), (Cc - B)
        t = min(r, d1.length * 0.45, d2.length * 0.45)
        p0, p2 = B - d1.normalized() * t, B + d2.normalized() * t
        for k in range(n + 1):
            s = k / n
            out.append(p0 * (1 - s) ** 2 + B * 2 * s * (1 - s) + p2 * s * s)
    out.append(P[-1])
    return out


def d2pak(x, z, text='MOS', y=Y0):
    """TO-263 (D2PAK): body, exposed tab toward +x, three gull leads toward -x."""
    m = mats()

    def build():
        mb = MB()
        mb.mi = 0
        mb.box(0.56, 0.15, 0.62, (0, 0.085, 0))
        mb.mi = 1
        mb.box(0.24, 0.02, 0.52, (0.33, 0.01, 0))
        mb.box(0.06, 0.12, 0.52, (0.27, 0.07, 0))
        for dz in (-0.2, 0, 0.2):
            path = round_poly([(-0.27, 0.06, dz), (-0.33, 0.06, dz), (-0.36, 0.012, dz), (-0.45, 0.012, dz)], 0.02, 3)
            mb.sweep(path, [(-0.008, -0.03), (0.008, -0.03), (0.008, 0.03), (-0.008, 0.03)], up=(0, 0, 1))
        return mb.mesh('d2pak', [m['epoxy'], m['tin']], bevel=0.012, seg=1, bake=True)
    add(cached(('d2pak',), build), loc=(x, y, z), name='mosfet')
    if text:
        decal(text, 0.42, 0.3, (x - 0.02, y + 0.163, z), normal='y', color='#bfc3c9', bold=False, name='marking')


def dome_led(name, x, z, yb, mat_name, color=0x2a3a2a):
    """3 mm dome LED standing on a board; own material so it can light up on its own."""
    mat = MAT(mat_name, color, rough=0.2, coat=0.6)
    mb = MB()
    prof = [(0, 0.0), (0.11, 0.0), (0.11, 0.035), (0.092, 0.045), (0.092, 0.2)] + \
           [(0.092 * math.cos(a), 0.2 + 0.092 * math.sin(a)) for a in [PI / 2 * k / 6 for k in range(1, 7)]]
    mb.lathe(prof, seg=24)
    return add(mb.mesh(name, [mat], angle=50), loc=(x, yb, z), name=name)


def aux_xfmr(x, z):
    """Small flyback transformer: bobbin with pins, winding, EE core."""
    m = mats()
    mb = MB()
    mb.mi = 0
    mb.box(1.0, 0.12, 0.7, (0, 0.06, 0))
    for s in (-1, 1):
        mb.box(0.12, 0.38, 0.7, (s * 0.44, 0.31, 0))
    mb.mi = 1
    for i in range(4):
        loop = [(px, 0.17 + i * 0.075, pz) for (px, pz) in rrect(0.7, 0.42, 0.12, 4)]
        mb.tube(loop, 0.034, seg=8, closed=True, smooth_path=False, up=(0, 1, 0))
    mb.mi = 2
    mb.box(0.75, 0.12, 0.55, (0, 0.89, 0))
    for s in (-1, 1):
        mb.box(0.75, 0.39, 0.1, (0, 0.635, s * 0.225))
    mb.box(0.3, 0.42, 0.18, (0, 0.62, 0))
    mb.mi = 3
    for s in (-1, 1):
        for dz in (-0.24, -0.08, 0.08, 0.24):
            mb.box(0.04, 0.22, 0.04, (s * 0.44, -0.07, dz))
    add(mb.mesh('aux_transformer', [m['plastic'], m['enamel'], m['ferrite'], m['tin']], angle=36), loc=(x, Y0, z), name='aux_transformer')


def inlet(z, w):
    """IEC C20 inlet: body behind the panel, front flange, recessed socket with three blades, rear tabs."""
    m = mats()
    mb = MB()
    mb.mi = 0
    mb.box(1.5, 1.8, w, (-14.15, 2.0, z))
    mb.box(0.05, 1.35, w - 0.3, (-14.92, 2.0, z))
    mb.mi = 1
    for (yy, dz, horiz) in ((2.38, 0.0, True), (1.72, -0.28, True), (1.72, 0.28, True)):
        mb.box(0.2, 0.075, 0.26, (-15.02, yy, z + dz * (w / 1.4)))
    for (yy, dz) in ((2.3, 0.3), (2.0, -0.3), (1.4, 0.0)):
        mb.box(0.12, 0.2, 0.03, (-13.36, yy, z + dz))
    add(mb.mesh('inlet_body', [m['plastic'], m['tin']], bevel=0.015, seg=2), name='inlet')
    fl = curve_panel('inlet_flange', rrect(w + 0.2, 2.0, 0.1, 4, cx=z, cz=2.0), [rrect(w - 0.3, 1.35, 0.12, 4, cx=z, cz=2.0)],
                     0.06, bevel=0.012, bres=1, plane='zy', c=(-15.15, 0, 0), mats=[m['plastic']])
    add(fl, name='inlet_flange')
    sl = curve_panel('inlet_socket', rrect(w - 0.22, 1.43, 0.14, 4, cx=z, cz=2.0), [rrect(w - 0.3, 1.35, 0.12, 4, cx=z, cz=2.0)],
                     0.28, plane='zy', c=(-15.04, 0, 0), mats=[m['plastic_matte']])
    add(sl, name='inlet_socket')
    decal('250V~ 16A', w * 0.62, 0.13, (-15.183, 2.86, z), normal='-x', color='#9aa0a8', bold=False, name='print')


def ac_wires(z, dx=0.0):
    """L (brown) / N (blue) to the ATS board, PE (green/yellow) to a chassis stud with a ring lug.
    dx moves the L/N board ends (the ATS board sits at a different x per model)."""
    m = mats()
    mb = MB()
    zl, zn = z + 0.3, z - 0.3
    wire(mb, [(-13.36, 2.3, zl), (-13.22, 2.78, zl), (-13.08, 2.62, zl), (-13.1 + dx, 1.4, zl), (-13.15 + dx, 0.6, zl)], 0.06, 0, samples=40)
    wire(mb, [(-13.36, 2.0, zn), (-13.25, 2.62, zn), (-13.12, 2.4, zn), (-13.13 + dx, 1.3, zn), (-13.18 + dx, 0.6, zn)], 0.06, 1, samples=40)
    wire(mb, [(-13.36, 1.4, z), (-13.3, 1.12, z), (-13.42, 0.8, z), (-13.58, 0.6, z)], 0.06, 2, 3, period=2, samples=30)
    mb.mi = 4
    for zz in (zl, zn):
        mb.cyl(0.075, 0.14, 12, 'y', ((-13.15 if zz == zl else -13.18) + dx, 0.62, zz))
    mb.cyl(0.075, 0.16, 12, 'x', (-13.62, 0.57, z), r2=0.065)
    mb.lathe([(0.06, 0.0), (0.14, 0.0), (0.14, 0.02), (0.06, 0.02)], seg=24, c=(-13.76, 0.5, z))
    add(mb.mesh('ac_wires', [m['w_brown'], m['w_blue'], m['w_green'], m['w_yellow'], m['tin']], angle=40), name='ac_wires')
    screw((-13.76, 0.52, z), 'y', 0.075)


def housing(inlets, led_z=(-0.8, -1.75, -2.7), led_text=('AC A', 'AC B', 'DC OK'), sticker_size=(9, 3.7), sticker_at=(2, 4.383, 0),
            soc_z=(), soc_y=3.15, fans=((1.7, 3.4),), led_y=3.65, handle_z=3.15, handle_mat='plastic'):
    """fans: (z, size) per front fan grille; led_y / handle_z / handle_mat move the LEDs and the handle (dc800 uses two fans)."""
    m = mats()
    # bottom tray with folded side flanges
    mb = MB()
    mb.box(29.4, 0.1, 7.5, (-0.3, -0.05, 0))
    for s in (-1, 1):
        mb.box(29.0, 0.36, 0.05, (-0.3, 0.17, s * 3.7))
    add(mb.mesh('chassis_tray', [m['steel']], bevel=0.02, seg=2), name='chassis_tray')
    # front panel: honeycomb fan grille, inlet and LED openings
    holes = []
    for (fz, fs) in fans:
        holes += honeycomb(fz, 2.15, 1.56 * fs / 3.4)
    holes += [rrect(w + 0.04, 1.8, 0.06, 3, cx=zz, cz=2.0) for (zz, w) in inlets]
    holes += [rrect(0.34, 0.18, 0.05, 2, cx=zz, cz=led_y) for zz in led_z]
    holes += [rrect(0.42, 0.16, 0.05, 2, cx=zz, cz=soc_y) for zz in soc_z]
    add(curve_panel('front_panel', rrect(7.5, 4.4, 0.08, 3, cx=0, cz=2.1), holes, 0.12, bevel=0.012, bres=1, plane='zy',
                    c=(-15.0, 0, 0), mats=[m['steel']]), name='front_panel')
    for i, zz in enumerate(led_z):
        mat = MAT('led_%d' % i, 0x223322, rough=0.2, coat=0.5)
        mb = MB()
        mb.box(0.2, 0.14, 0.3, (0, 0, 0))
        add(mb.mesh('led_%d' % i, [mat], bevel=0.035, seg=3, bake=True), loc=(-15.07, led_y, zz), name='led__%d' % i)
        if led_text[i]:
            decal(led_text[i], 0.62, 0.14, (-15.063, led_y - 0.29, zz), normal='-x', color='#dfe3e8', name='print')
    for i, zz in enumerate(soc_z):     # battery gauge LED bar (BBU)
        mat = MAT('socled_%d' % i, 0x223322, rough=0.2, coat=0.5)
        mb = MB()
        mb.box(0.2, 0.12, 0.38, (0, 0, 0))
        add(mb.mesh('socled_%d' % i, [mat], bevel=0.03, seg=3, bake=True), loc=(-15.07, soc_y, zz), name='socled__%d' % i)
    if soc_z:
        decal('BATTERY  LEVEL', abs(soc_z[-1] - soc_z[0]) + 0.3, 0.13, (-15.063, soc_y - 0.22, (soc_z[0] + soc_z[-1]) / 2),
              normal='-x', color='#dfe3e8', name='print')
    # handle
    mb = MB()
    mb.mi = 0
    hz = handle_z
    path = [(-15.06, 0.9, hz), (-15.62, 0.92, hz), (-15.97, 1.12, hz), (-16.05, 1.6, hz), (-16.05, 2.7, hz),
            (-15.97, 3.18, hz), (-15.62, 3.38, hz), (-15.06, 3.4, hz)]
    mb.tube(path, 0.13, seg=18, samples=90)
    for k in range(8):
        yy = 1.68 + k * 0.13
        prof = [(0.132 + 0.022 * math.cos(TAU * i / 10), 0.022 * math.sin(TAU * i / 10)) for i in range(10)]
        mb.loft_loop(prof, 24, axis='y', c=(-16.05, yy, hz))
    mb.mi = 1
    for yy in (0.9, 3.4):
        mb.lathe([(0, 0.0), (0.22, 0.0), (0.22, 0.1), (0.2, 0.13), (0, 0.13)], seg=28, axis="-x", c=(-15.06, yy, hz))
    add(mb.mesh('handle', [m[handle_mat], m['steel_dark']], angle=40), name='handle')
    # green release latch with grip ridges
    mb = MB()
    mb.box(0.5, 0.28, 0.9, (-15.35, 0.35, -3.1))
    for k in range(5):
        mb.box(0.045, 0.05, 0.66, (-15.53 + k * 0.09, 0.505, -3.1))
    add(mb.mesh('latch', [m['latch']], bevel=0.025, seg=2), name='latch')
    # cover (lifted / faded by the web app): perforated top, sides, rounded edges, screws, rating label
    cov = sub('cover')
    with under(cov):
        top = curve_panel('cover_top', [(-15.0, -3.75), (14.4, -3.75), (14.4, 3.75), (-15.0, 3.75)],
                          hex_field(9.4, 14.1, -3.3, 3.3, 0.085, 0.035), 0.08, bevel=0.006, bres=1, plane='xz', c=(0, 4.34, 0),
                          mats=[m['steel']])
        add(top, name='cover_top')
        mb = MB()
        for s in (-1, 1):
            mb.box(29.4, 4.35, 0.08, (-0.3, 2.125, s * 3.79))
            mb.cyl(0.08, 29.4, 24, 'x', (-0.3, 4.3, s * 3.75))
        add(mb.mesh('cover_sides', [m['steel']], bevel=0.01, seg=2), name='cover_sides')
        for s in (-1, 1):
            for xx in (-14.3, 13.7):
                screw((xx, 3.9, s * 3.83), '+z' if s > 0 else '-z', 0.1, 'flat')
        mb = MB()
        mb.quad_uv(sticker_size[0], sticker_size[1], normal='y')
        add(mb.mesh('sticker', [m['sticker']], flat=True), loc=sticker_at, name='sticker')


def pcb_board(x0=-14.8, length=29.2, width=7.3, slots=(), mounts=(-13.6, -0.2, 13.8)):
    """Main board: rounded outline with isolation slot(s), FR4 edges, silkscreen face (material pcb_silk,
    UV 0..1 over the board like the web app's canvas), hex standoffs and screws."""
    m = mats()
    outline = rrect(length, width, 0.12, 3, cx=x0 + length / 2, cz=0)
    holes = []
    for (sx, z0, z1) in slots:
        hw = 0.1
        loop = [(sx + hw * math.cos(a), z1 + hw * math.sin(a)) for a in [PI * k / 8 for k in range(9)]]
        loop += [(sx + hw * math.cos(a), z0 + hw * math.sin(a)) for a in [PI + PI * k / 8 for k in range(9)]]
        holes.append(loop)
    me = curve_panel('pcb_board', outline, holes, 0.16, plane='xz', c=(0, 0.42, 0), mats=[m['pcb'], m['fr4']])
    for p in me.polygons:
        p.material_index = 0 if abs(p.normal.y) > 0.5 else 1
    add(me, name='pcb_board')
    silk = curve_panel('pcb_silk', outline, holes, 0.0, plane='xz', c=(0, 0.5015, 0), mats=[m['silk']])
    bm = bmesh.new()
    bm.from_mesh(silk)
    for f in bm.faces:
        f.normal_update()
        if f.normal.y < 0:
            f.normal_flip()
    uv = bm.loops.layers.uv.verify()
    for f in bm.faces:
        for lp in f.loops:
            x, z = lp.vert.co.x, lp.vert.co.z
            lp[uv].uv = ((x - x0) / length, (width / 2 - z) / width)
    bm.to_mesh(silk)
    bm.free()
    silk.shade_flat()
    add(silk, name='pcb_silk')
    mb = MB()
    mb.mi = 0
    for x in mounts:
        for z in (-3.2, 3.2):
            mb.cyl(0.16, 0.34, 6, 'y', (x, 0.17, z))
            mb.mi = 1
            mb.cyl(0.22, 0.004, 24, 'y', (x, 0.502, z))
            mb.mi = 0
    add(mb.mesh('standoffs', [m['tin'], m['tin']], angle=40), name='standoffs')
    for x in mounts:
        for z in (-3.2, 3.2):
            screw((x, 0.504, z), 'y', 0.12)
