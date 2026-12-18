"""TE test bench for the 4.4 kW 52 V unit (index.html buildFixture()).

Run:  blender -b --factory-startup --python blender/build_bench.py -- [norender] [noexport] [only=hero,fixture]
Writes blender/bench.blend, models/bench.glb and blender/renders/bench_*.jpg.
Positions follow buildFixture() in index.html: the busbar blades slide into the PSU's clips and the cords
end in its AC inlets. Node names the web app looks for:
  part__fx_<id>        clickable fixture part / instrument (FIX ids)
  part__bench_base     base plate, standoffs, fixture board (not clickable)
  part__bench_hidden   hp__plugA, hp__plugB, hp__secbar: hi-pot shorting parts, shown per test setup
  hp__cord_<n>         line cords and plugs that come off for a hi-pot test
  hp__beacon           HV warning lamp (material hp_beacon, driven at runtime)
Materials painted at runtime (canvas textures): fx_silk and screen_* (scene property canvas_mats).
"""
import bpy, sys, os, time, math

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from lib import core as C          # noqa: E402
from lib import parts as P         # noqa: E402
from lib.parts import PI           # noqa: E402

PROJECT = os.path.dirname(HERE)
ARGS = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
T0 = time.time()
KEY = 'bench'
TAU = 2 * PI
TEX = os.path.join(HERE, 'textures')


def log(*a):
    print('[%s %5.1fs]' % (KEY, time.time() - T0), *a, flush=True)


C.reset(KEY)
m = P.mats()
X = dict(
    plate=C.MAT('alu_plate', 0x8d949c, metal=1, rough=0.34),
    fxpcb=C.MAT('fx_pcb', 0x163a6b, rough=0.32, coat=0.5),
    silk=C.MAT('fx_silk', 0xffffff, rough=0.4, coat=0.4),
    g10=C.MAT('g10_insulator', 0x3a3c30, rough=0.5),
    brass=C.MAT('brass', 0xc9a24a, metal=1, rough=0.25),
    light=C.MAT('inst_light', 0xd5d9de, metal=0.15, rough=0.45),
    dark=C.MAT('inst_dark', 0x2b3038, metal=0.3, rough=0.5),
    scope=C.MAT('inst_scope', 0x3b4048, metal=0.25, rough=0.48),
    hipot=C.MAT('inst_hipot', 0x3a3f47, metal=0.25, rough=0.48),
    slate=C.MAT('band_slate', 0x5b6470, metal=0.2, rough=0.45),
    teal=C.MAT('band_teal', 0x2fd4b5, rough=0.4),
    yellow=C.MAT('band_yellow', 0xe5c02b, rough=0.42),
    panel=C.MAT('inst_panel', 0x22262c, rough=0.55),
    bezel=C.MAT('inst_bezel', 0x141619, rough=0.4),
    sbez=C.MAT('screen_bezel', 0x0a0b0d, rough=0.18, coat=0.6),
    vent=C.MAT('inst_vent', 0x0c0d0f, rough=0.7),
    knob=C.MAT('knob', 0x2a2e35, rough=0.35),
    knobcap=C.MAT('knob_cap', 0xb9c0c8, metal=1, rough=0.3),
    key=C.MAT('key_gray', 0x3a4350, rough=0.45),
    green=C.MAT('key_green', 0x2bd66a, rough=0.4),
    red=C.MAT('key_red', 0xd23b3b, rough=0.4),
    jred=C.MAT('jack_red', 0xc62f36, rough=0.35),
    jblack=C.MAT('jack_black', 0x18191b, rough=0.35),
    cab=C.MAT('cable_black', 0x1a1b1e, rough=0.55),
    cabred=C.MAT('cable_red', 0xb3262d, rough=0.5),
    coax=C.MAT('coax', 0x30343a, rough=0.5),
    syel=C.MAT('sense_yellow', 0xffd166, rough=0.45),
    swht=C.MAT('sense_white', 0xe6edf3, rough=0.45),
    blue_mod=C.MAT('module_blue', 0x23395b, metal=0.3, rough=0.45),
    plug_red=C.MAT('plug_red', 0xc0392b, rough=0.42),
    beacon=C.MAT('hp_beacon', 0x5a1a1f, rough=0.3, coat=0.5),
    beacon_base=C.MAT('beacon_base', 0x15161a, rough=0.5),
)
SCREENS = ('acA', 'acB', 'pa', 'scope', 'hipot', 'eload')
for k in SCREENS:   # screens: the web app paints them live; the preview renders show a saved frame
    X['screen_' + k] = C.MAT('screen_' + k, 0x061210, rough=0.15, emit=0x000000)
    if C.set_image(X['screen_' + k], os.path.join(TEX, 'bench_screen_%s.png' % k)):
        nt = X['screen_' + k].node_tree
        b = nt.nodes['Principled BSDF']
        nt.links.new(nt.nodes['image'].outputs['Color'], b.inputs['Emission Color'])
        b.inputs['Emission Strength'].default_value = 1.4
C.set_image(X['silk'], os.path.join(TEX, 'bench_fx_silk.png'))
bpy.context.scene['canvas_mats'] = ['fx_silk'] + ['screen_' + k for k in SCREENS]


# ---------------------------------------------------------------- shared bench pieces
def tube(mb, pts, r, mi, seg=12, samples=None):
    mb.mi = mi
    mb.tube(pts, r, seg=seg, samples=samples)


def ring_lug(mb, x, y, z, ang=0.0, r=0.16, mi=0):
    """Flat ring terminal (hole r*0.45) lying in the x-z plane, tongue toward angle ang."""
    mb.mi = mi
    prof = [(r * 0.55, -0.015), (r, -0.015), (r, 0.015), (r * 0.55, 0.015)]
    mb.loft_loop(prof, 24, axis='y', c=(x, y, z))
    f = mb.box(r * 1.4, 0.03, r * 1.1, (0, 0, 0))
    mb.transform(f, loc=(r * 1.2, 0, 0))
    mb.transform(f, rot=(0, ang, 0))
    mb.transform(f, loc=(x, y, z))


def hex_nut(mb, x, y, z, r=0.27, h=0.16, mi=0, axis='y'):
    mb.mi = mi
    mb.lathe([(0, -h / 2), (r * 0.92, -h / 2), (r, -h / 2 + 0.02), (r, h / 2 - 0.02), (r * 0.92, h / 2), (0, h / 2)], seg=6, axis=axis, c=(x, y, z))


def binding_post(mb, x, y, z, r, col_mi, metal_mi, L=0.14, axis='z'):
    """Panel binding post facing +axis: hex base, coloured insulated cap, metal tip with cross hole."""
    mb.mi = metal_mi
    mb.lathe([(0, 0.0), (r * 1.25, 0.0), (r * 1.25, 0.03), (0, 0.03)], seg=6, axis=axis, c=(x, y, z))
    mb.mi = col_mi
    mb.lathe([(0, 0.03), (r, 0.03), (r * 1.04, 0.05), (r * 1.04, L * 0.75), (r * 0.9, L * 0.85), (r * 0.5, L * 0.88), (0, L * 0.88)], seg=24,
             axis=axis, c=(x, y, z))
    mb.mi = metal_mi
    mb.lathe([(0, L * 0.86), (r * 0.42, L * 0.86), (r * 0.42, L * 1.12), (r * 0.32, L * 1.18), (0, L * 1.18)], seg=16, axis=axis, c=(x, y, z))


def knob(mb, x, y, z, r, h, mi_body, mi_cap, axis='z'):
    mb.mi = mi_body
    prof = [(0, 0.0), (r * 1.08, 0.0), (r * 1.08, h * 0.18), (r, h * 0.26), (r, h * 0.85), (r * 0.94, h), (0, h)]
    mb.lathe(prof, seg=32, axis=axis, c=(x, y, z))
    mb.mi = mi_cap
    mb.lathe([(0, h + 0.002), (r * 0.7, h + 0.002), (r * 0.7, h + 0.006), (0, h + 0.006)], seg=24, axis=axis, c=(x, y, z))


def case(name, cx, front_z, y0, w, h, d, body, band=None, band_h=0.08, feet=True, side_vents=True, top_vents=False):
    """Bench instrument enclosure, front face at z = front_z (faces +z), bottom at y0."""
    mb = C.MB()
    yb = y0 + (0.05 if feet else 0.0)
    hs = y0 + h - yb
    mb.mi = 0
    mb.box(w, hs - (band_h if band else 0), d - 0.04, (cx, yb + (hs - (band_h if band else 0)) / 2, front_z - d / 2 - 0.02))
    if band:
        mb.mi = 1
        mb.box(w + 0.02, band_h, d - 0.02, (cx, y0 + h - band_h / 2, front_z - d / 2 - 0.01))
    mb.mi = 2                          # front frame
    fw = 0.09
    for (bw, bh, bx, by) in ((w, fw, cx, yb + fw / 2), (w, fw, cx, y0 + h - fw / 2), (fw, hs, cx - w / 2 + fw / 2, yb + hs / 2),
                             (fw, hs, cx + w / 2 - fw / 2, yb + hs / 2)):
        mb.box(bw, bh, 0.06, (bx, by, front_z - 0.0))
    mb.mi = 3                          # face plate
    mb.box(w - 2 * fw + 0.01, hs - 2 * fw + 0.01, 0.04, (cx, yb + hs / 2, front_z - 0.02))
    mb.mi = 4
    if side_vents:
        rows = max(2, int((hs - 0.4) / 0.11))
        for s in (-1, 1):
            for i in range(rows):
                mb.box(0.012, 0.045, d * 0.45, (cx + s * (w / 2 + 0.002), yb + 0.22 + i * 0.11, front_z - d * 0.6))
    if top_vents:
        for i in range(8):
            mb.box(w * 0.8, 0.012, 0.05, (cx, y0 + h + 0.002, front_z - d * 0.35 - i * 0.14))
    mats_ = [body, band or body, X['bezel'], X['panel'], X['vent']]
    C.add(mb.mesh(name, mats_, bevel=0.03, seg=2, angle=40), name=name)
    if feet:
        mb = C.MB()
        for fx in (cx - w / 2 + 0.3, cx + w / 2 - 0.3):
            for fz in (front_z - 0.3, front_z - d + 0.3):
                mb.lathe([(0, y0), (0.11, y0), (0.13, y0 + 0.02), (0.13, y0 + 0.05), (0, y0 + 0.05)], seg=20, c=(fx, 0, fz))
        C.add(mb.mesh(name + '_feet', [m['rubber']], angle=40), name=name + '_feet')


def screen(key, x, y, front_z, w, h):
    mb = C.MB()
    mb.mi = 0
    mb.box(w + 0.1, h + 0.1, 0.03, (x, y, front_z + 0.015))
    C.add(mb.mesh('screen_bezel', [X['sbez']], bevel=0.012, seg=1), name='screen_bezel')
    mb = C.MB()
    mb.quad_uv(w, h, c=(x, y, front_z + 0.032), normal='+z')
    C.add(mb.mesh('screen_' + key, [X['screen_' + key]], flat=True), name='screen_' + key)


def keys(mb, pts, w, h, mi, depth=0.05, front_z=0.0):
    mb.mi = mi
    for (x, y) in pts:
        mb.box(w, h, depth, (x, y, front_z + depth / 2))


def power_switch(mb, x, y, front_z):
    mb.mi = 0
    mb.box(0.3, 0.2, 0.04, (x, y, front_z + 0.02))
    mb.mi = 1
    mb.box(0.22, 0.12, 0.05, (x, y, front_z + 0.05))


# ---------------------------------------------------------------- base plate + fixture board
C.part('bench_base')
mb = C.MB()
mb.box(9.6, 0.25, 8.8, (21.7, 0.125, 0))
C.add(mb.mesh('base_plate', [X['plate']], bevel=0.035, seg=3), name='base_plate')
mb = C.MB()
for (x, z) in ((17.6, -3.7), (25.5, -3.7), (17.6, 3.7), (25.5, 3.7)):
    mb.mi = 0
    mb.cyl(0.13, 0.7, 6, 'y', (x, 0.6, z))
    mb.mi = 1
    mb.lathe([(0, 0), (0.2, 0), (0.2, 0.02), (0, 0.02)], seg=6, c=(x, 1.05, z))
C.add(mb.mesh('standoffs', [m['alu'], m['tin']], bevel=0.01, seg=1, angle=40), name='standoffs')
for (x, z) in ((17.6, -3.7), (25.5, -3.7), (17.6, 3.7), (25.5, 3.7)):
    P.screw((x, 1.07, z), 'y', 0.11)
mb = C.MB()
mb.mi = 0
mb.box(8.7, 0.1, 8.0, (21.55, 1.0, 0))
me = mb.mesh('fixture_pcb', [X['fxpcb'], m['fr4']], bevel=0.006, seg=1)
for p_ in me.polygons:
    p_.material_index = 0 if abs(p_.normal.y) > 0.5 else 1
C.add(me, name='fixture_pcb')
mb = C.MB()
mb.quad_uv(8.7, 8.0, c=(21.55, 1.0505, 0), normal='y')
C.add(mb.mesh('fx_silk', [X['silk']], flat=True), name='fx_silk')
log('base')

# ---------------------------------------------------------------- fixture parts on the board
C.part('fx_bus')
mb = C.MB()
mb.mi = 0
for zc in (-1.1, 1.3):
    # blade: thin plate with a chamfered, rounded nose that slides between the PSU's clip plates
    poly = [(15.6, 0.75), (18.2, 0.75), (18.2, 2.25), (15.75, 2.25), (15.6, 2.1)]
    mb.prism(poly, 0.22, 'xy', c=(0, 0, zc))
    mb.box(0.7, 1.25, 0.9, (18.55, 1.675, zc))
    if zc < 0:
        mb.box(2.4, 0.24, 0.9, (19.4, 1.17, zc))
        mb.box(2.6, 0.24, 0.9, (23.3, 1.17, zc))
    else:
        mb.box(6.4, 0.24, 0.9, (21.4, 1.17, zc))
mb.mi = 1
mb.box(0.35, 1.5, 1.4, (18.0, 1.8, 0.1))
C.add(mb.mesh('fx_busbars', [m['copper'], X['g10']], bevel=0.018, seg=2, angle=40), name='fx_busbars')
mb = C.MB()
for zc in (-1.1, 1.3):
    for yy in (1.4, 2.0):
        hex_nut(mb, 18.55, yy, zc + 0.46, 0.1, 0.06, axis='z')
    for x in (18.55, 19.9 if zc < 0 else 20.5, 23.9):
        hex_nut(mb, x, 1.32, zc, 0.12, 0.06)
C.add(mb.mesh('bus_bolts', [m['screw']], angle=40), name='bus_bolts')

C.part('fx_shunt')
mb = C.MB()
mb.mi = 0
for x in (20.78, 21.82):
    mb.box(0.36, 0.5, 0.9, (x, 1.3, -1.1))
mb.mi = 1
for k in (-1, 0, 1):
    path = P.round_poly([(20.96, 1.22, -1.1 + k * 0.3), (21.1, 1.22, -1.1 + k * 0.3), (21.15, 1.42, -1.1 + k * 0.3), (21.45, 1.42, -1.1 + k * 0.3),
                         (21.5, 1.22, -1.1 + k * 0.3), (21.64, 1.22, -1.1 + k * 0.3)], 0.05, 4)
    mb.sweep(path, [(-0.02, -0.04), (0.02, -0.04), (0.02, 0.04), (-0.02, 0.04)], up=(0, 0, 1))
C.add(mb.mesh('shunt_150a', [X['brass'], m['manganin']], bevel=0.014, seg=2, angle=40), name='shunt_150a')
mb = C.MB()
for x in (20.78, 21.82):
    hex_nut(mb, x, 1.58, -1.1, 0.15, 0.08)
    mb.mi = 0
    mb.cyl(0.06, 0.22, 12, 'y', (x, 1.64, -0.8))
    hex_nut(mb, x, 1.6, -0.8, 0.08, 0.05)
C.add(mb.mesh('shunt_hw', [m['screw']], angle=40), name='shunt_hw')

C.part('fx_caps')
for z in (-0.25, 0.45):
    for x in (19.2, 19.9, 20.6):
        P.ecap(x, z, 0.3, 1.1, 'sleeve', '100V\n1000µF', snap_in=False, y=1.05, face=PI / 2 + 0.3)
for i, x in enumerate((21.5, 22.2)):
    P.relay(x, 0.15, 0.6, 0.45, 0.42, 'K%d' % (i + 1), yb=1.05)

C.part('fx_load')
mb = C.MB()
for zc in (-1.1, 1.3):
    mb.mi = 0
    mb.cyl(0.16, 0.95, 20, 'y', (24.3, 1.7, zc))
    hex_nut(mb, 24.3, 1.38, zc, 0.27, 0.16, mi=1)
    hex_nut(mb, 24.3, 1.95, zc, 0.27, 0.16, mi=1)
    ring_lug(mb, 24.3, 2.05, zc, ang=0.35 if zc < 0 else -0.3, r=0.3, mi=0)
tube(mb, [(24.86, 2.06, -1.3), (25.3, 2.3, -1.6), (26.1, 1.6, -3.2), (25.9, 1.2, -5.2), (25.6, 1.0, -5.95)], 0.16, 2, seg=16, samples=60)
tube(mb, [(24.87, 2.06, 1.48), (25.5, 2.3, 1.0), (26.5, 1.7, -1.2), (26.4, 1.3, -4.6), (25.95, 1.0, -5.95)], 0.16, 3, seg=16, samples=60)
C.add(mb.mesh('load_studs', [m['gold'], m['screw'], X['cabred'], X['cab']], angle=40), name='load_studs')
log('fixture power path')

C.part('fx_kelvin')
mb = C.MB()
for (z, mi) in ((2.7, 0), (3.35, 1)):
    binding_post(mb, 19.3, 1.05, z, 0.17, mi, 2, L=0.42, axis='y')
tube(mb, [(18.45, 1.42, -1.1), (18.85, 1.75, -0.3), (19.05, 1.55, 1.9), (19.3, 1.55, 2.7)], 0.035, 3, seg=8, samples=40)
tube(mb, [(18.45, 1.42, 1.3), (18.95, 1.55, 2.2), (19.3, 1.55, 3.35)], 0.035, 4, seg=8, samples=30)
C.add(mb.mesh('kelvin_jacks', [X['jred'], X['jblack'], m['gold'], X['syel'], X['swht']], angle=40), name='kelvin_jacks')

C.part('fx_ripple')
mb = C.MB()
mb.mi = 0                                         # BNC jack: body, bayonet nubs, flange nut
mb.lathe([(0, 3.58), (0.16, 3.58), (0.16, 4.0), (0.13, 4.02), (0.13, 4.13), (0, 4.13)], seg=28, axis='z', c=(20.6, 1.3, 0))
for s in (-1, 1):
    mb.cyl(0.03, 0.06, 8, 'x', (20.6 + s * 0.15, 1.3, 4.07))
hex_nut(mb, 20.6, 1.3, 3.97, 0.21, 0.08, mi=0, axis='z')
mb.mi = 1                                         # tip spring + 0.1 µF / 10 µF on the probe point
mb.box(0.16, 0.1, 0.26, (20.25, 1.1, 3.35))
mb.mi = 2
mb.box(0.32, 0.26, 0.36, (20.95, 1.18, 3.35))
tube(mb, [(20.6, 1.3, 4.14), (20.75, 1.0, 4.9), (22.6, 0.22, 5.5), (26.0, 0.22, 4.7), (27.5, 0.3, 3.7), (27.5, 0.4, 3.22)], 0.07, 3, seg=12, samples=80)
mb.mi = 0                                         # BNC plug on the scope end
mb.lathe([(0, 3.03), (0.13, 3.03), (0.13, 3.25), (0.09, 3.3), (0, 3.3)], seg=24, axis='z', c=(27.5, 0.4, 0))
C.add(mb.mesh('ripple_bnc', [m['screw'], m['gold'], m['mlcc'], X['coax']], angle=40), name='ripple_bnc')
C.decal('RIPPLE', 0.4, 0.1, (20.6, 1.0505, 3.62), normal='y', color='#ffffff', name='silk')

C.part('fx_short')
mb = C.MB()
mb.mi = 0
mb.box(1.0, 0.6, 0.9, (23.2, 1.35, 2.85))
for i in range(5):
    mb.box(0.06, 0.5, 0.9, (22.78 + i * 0.21, 1.9, 2.85))
C.add(mb.mesh('short_heatsink', [m['alu']], bevel=0.012, seg=2), name='short_heatsink')
mb = C.MB()
mb.mi = 0
mb.box(0.45, 0.6, 0.1, (23.2, 1.55, 2.33))
mb.mi = 1
for dx in (-0.12, 0, 0.12):
    mb.box(0.05, 0.4, 0.04, (23.2 + dx, 1.08, 2.33))
C.add(mb.mesh('short_fet', [m['epoxy'], m['tin']], bevel=0.012, seg=1), name='short_fet')
P.screw((23.2, 1.7, 2.28), '-z', 0.08)
mb = C.MB()
mb.mi = 0
mb.box(0.5, 0.25, 0.5, (22.25, 1.175, 3.5))
mb.mi = 1
mb.lathe([(0, 1.3), (0.17, 1.3), (0.17, 1.46), (0.15, 1.5), (0, 1.51)], seg=28, c=(22.25, 0, 3.5))
C.add(mb.mesh('short_button', [X['jblack'], X['red']], bevel=0.02, seg=2, angle=40), name='short_button')
P.relay(22.3, 2.55, 0.6, 0.45, 0.42, 'K3', yb=1.05)
C.decal('SHORT', 0.5, 0.14, (22.25, 1.302, 3.5), normal='y', color='#e8e8e8', name='print')

C.part('fx_ext')
mb = C.MB()
for (z, mi) in ((2.6, 0), (3.4, 1)):
    binding_post(mb, 25.25, 1.05, z, 0.2, mi, 2, L=0.65, axis='y')
mb.mi = 3
mb.box(0.8, 0.3, 0.32, (24.45, 1.2, 3.05))
C.add(mb.mesh('ext_posts', [X['jred'], X['jblack'], m['gold'], m['epoxy']], bevel=0.0, angle=40), name='ext_posts')
P.relay(24.45, 2.4, 0.6, 0.45, 0.42, 'K4', yb=1.05)
C.decal('ORING', 0.5, 0.14, (24.45, 1.352, 3.05), normal='y', color='#bfc3c9', name='print')

C.part('fx_sig')
mb = C.MB()
mb.mi = 0
mb.box(0.7, 0.9, 1.2, (16.95, 1.45, -2.6))
mb.mi = 1
for i in range(6):
    mb.box(0.03, 0.1, 0.1, (16.585, 1.25 + (i % 2) * 0.3, -2.95 + (i // 2) * 0.35))
mb.mi = 2
mb.box(1.6, 0.03, 0.6, (18.1, 1.065, -2.6))
for k in range(10):
    mb.mi = 3
    mb.box(1.6, 0.012, 0.025, (18.1, 1.083, -2.86 + k * 0.058))
C.add(mb.mesh('sig_connector', [m['plastic'], m['recess'], m['white'], X['coax']], bevel=0.015, seg=1), name='sig_connector')

C.part('fx_ctrl')
mb = C.MB()
mb.mi = 0
mb.box(0.4, 0.25, 0.3, (19.6, 1.175, -3.3))
mb.mi = 1
mb.lathe([(0, 1.3), (0.08, 1.3), (0.08, 1.34), (0, 1.34)], seg=6, c=(19.6, 0, -3.3))
f = mb.cyl(0.035, 0.38, 12, 'y', (0, 0.19, 0))
mb.transform(f, rot=(0.35, 0, 0))
mb.transform(f, loc=(19.6, 1.3, -3.3))
mb.mi = 2
mb.box(0.85, 0.15, 0.36, (23.6, 1.125, -2.85))
mb.mi = 3
for i in range(3):
    mb.box(0.12, 0.06, 0.14, (23.35 + i * 0.25, 1.23, -2.9 + (0.06 if i == 1 else -0.04)))
C.add(mb.mesh('ctrl_switches', [m['plastic'], m['screw'], X['red'], m['white']], bevel=0.012, seg=1, angle=40), name='ctrl_switches')
for i, col in enumerate((0x2bd66a, 0x2bd66a, 0xffb547, 0x3d8bff)):
    mt = C.MAT('fx_led_%d' % i, col, rough=0.2, coat=0.6, emit=col, emit_str=2.0)
    mb = C.MB()
    mb.lathe([(0, 0.0), (0.1, 0.0), (0.1, 0.03), (0.085, 0.04), (0.085, 0.1)] + [(0.085 * math.cos(a), 0.1 + 0.085 * math.sin(a)) for a in [PI / 2 * k / 6 for k in range(1, 7)]], seg=20)
    C.add(mb.mesh('fx_led_%d' % i, [mt], angle=50), loc=(20.4 + i * 0.42, 1.05, -3.6), name='fx_led_%d' % i)
C.decal('ON / OFF', 0.4, 0.1, (19.6, 1.0505, -3.62), normal='y', color='#ffffff', name='silk')

C.part('fx_usb')
mb = C.MB()
mb.mi = 0
mb.box(1.0, 0.36, 0.6, (22.4, 1.23, -3.2))
mb.mi = 1
mb.box(0.6, 0.25, 0.15, (22.4, 1.18, -2.75))
tube(mb, [(22.9, 1.23, -3.2), (23.1, 1.15, -3.6), (22.4, 1.0, -4.6), (21.2, 0.3, -5.9)], 0.06, 3, seg=10, samples=40)
mb.mi = 2
mb.box(0.9, 0.36, 0.3, (24.6, 1.23, -3.85))
mb.mi = 1
mb.box(0.6, 0.2, 0.05, (24.6, 1.23, -4.01))
C.add(mb.mesh('usb_adapters', [X['blue_mod'], m['plastic'], m['steel'], X['coax']], bevel=0.03, seg=2, angle=40), name='usb_adapters')
C.decal('USB-PMBus', 0.7, 0.14, (22.4, 1.413, -3.2), normal='y', color='#dfe6ee', name='print')
C.decal('CAN', 0.4, 0.14, (24.6, 1.413, -3.85), normal='y', color='#2a2a2a', name='print')
log('fixture signal side')

# ---------------------------------------------------------------- instruments
C.part('fx_eload')
case('eload_case', 24.0, -6.1, 0.0, 4.4, 2.6, 2.6, X['dark'], top_vents=True)
screen('eload', 23.1, 1.85, -6.1, 1.7, 0.66)
mb = C.MB()
for i in range(4):
    knob(mb, 24.4 + (i % 2) * 0.42, 1.65 + (i // 2) * 0.42, -6.1, 0.11, 0.08, 0, 1)
for (x, mi) in ((25.6, 2), (25.95, 3)):
    binding_post(mb, x, 1.0, -6.1, 0.11, mi, 1, L=0.2)
keys(mb, [(22.5 + i * 0.32, 1.25) for i in range(5)], 0.22, 0.12, 4, front_z=-6.1)
power_switch(mb, 22.2, 0.35, -6.1)
C.add(mb.mesh('eload_controls', [X['knob'], X['knobcap'], X['jred'], X['jblack'], X['key']], angle=40), name='eload_controls')
C.decal('DC ELECTRONIC LOAD', 1.7, 0.16, (23.1, 2.36, -6.079), normal='+z', color='#c6d1dc', name='print')
C.decal('600V  240A  6kW', 1.2, 0.12, (24.6, 2.36, -6.079), normal='+z', color='#7f93a8', name='print')
C.decal('INPUT', 0.5, 0.1, (25.78, 1.3, -6.079), normal='+z', color='#c6d1dc', name='print')

SX, SZ, FZ = -19.6, -3.6, -2.1


def ac_source(pid, y0, label):
    C.part(pid)
    h = 1.5
    case(pid + '_case', SX, FZ, y0, 3.4, h, 3.0, X['light'], band=X['slate'])
    screen(pid[3:], SX - 0.7, y0 + h * 0.55, FZ, 1.75, h * 0.62)
    mb = C.MB()
    knob(mb, SX + 0.55, y0 + h * 0.55, FZ, 0.16, 0.12, 0, 1)
    keys(mb, [(SX + 0.4 + i * 0.3, y0 + h * 0.22) for i in range(3)], 0.22, 0.12, 2, front_z=FZ)
    mb.mi = 3                                  # output socket plate with L / N / PE terminals
    mb.box(0.62, 0.5, 0.03, (SX + 1.27, y0 + 0.5, FZ + 0.015))
    for (dx, dy, mi) in ((-0.12, 0.08, 4), (0.13, 0.08, 5), (0.0, -0.11, 6)):
        binding_post(mb, SX + 1.27 + dx, y0 + 0.5 + dy, FZ + 0.03, 0.07, mi, 7, L=0.1)
    power_switch(mb, SX - 1.35, y0 + 0.25, FZ)
    C.add(mb.mesh(pid + '_controls', [X['knob'], X['knobcap'], X['key'], X['bezel'], m['w_brown'], m['w_blue'], m['w_green'], m['tin']],
                  angle=40), name=pid + '_controls')
    C.decal(label, 1.4, 0.13, (SX - 0.95, y0 + h - 0.2, FZ + 0.002), normal='+z', color='#c6d1dc', name='print')
    C.decal('OUTPUT', 0.5, 0.09, (SX + 1.27, y0 + 0.82, FZ + 0.002), normal='+z', color='#c6d1dc', name='print')


ac_source('fx_acA', 0.0, 'AC POWER SOURCE  ·  A')
ac_source('fx_acB', 1.55, 'AC POWER SOURCE  ·  B')

C.part('fx_pa')
case('pa_case', SX, FZ, 3.1, 3.4, 1.25, 3.0, X['light'], band=X['slate'])
screen('pa', SX - 0.7, 3.1 + 1.25 * 0.55, FZ, 1.75, 1.25 * 0.62)
mb = C.MB()
knob(mb, SX + 0.55, 3.1 + 1.25 * 0.55, FZ, 0.14, 0.1, 0, 1)
keys(mb, [(SX + 0.4 + i * 0.3, 3.1 + 1.25 * 0.22) for i in range(3)], 0.22, 0.12, 2, front_z=FZ)
for i in range(4):
    binding_post(mb, SX + 1.0 + (i % 2) * 0.22, 3.45 + (i // 2) * 0.32, FZ, 0.07, 3 if i % 2 == 0 else 4, 5, L=0.12)
C.add(mb.mesh('pa_controls', [X['knob'], X['knobcap'], X['key'], X['jred'], X['jblack'], m['tin']], angle=40), name='pa_controls')
C.decal('POWER ANALYZER', 1.4, 0.13, (SX - 0.95, 3.1 + 1.25 - 0.17, FZ + 0.002), normal='+z', color='#c6d1dc', name='print')
C.decal('V     A', 0.4, 0.09, (SX + 1.11, 4.0, FZ + 0.002), normal='+z', color='#c6d1dc', name='print')

C.part('fx_acbox')
mb = C.MB()
mb.mi = 0
mb.box(1.5, 0.6, 2.4, (-17.0, 0.3, 0.9))
mb.mi = 1
mb.box(0.5, 0.02, 1.6, (-17.0, 0.61, 0.9))
mb.mi = 2                                          # L-wire loops brought out for the clamp-on current probe
for z in (0.4, 1.4):
    loop = [(-17.0 + 0.0, 0.62 + 0.22 * (1 - math.cos(TAU * k / 24)) * 0.5 + 0.02, z + 0.16 * math.sin(TAU * k / 24)) for k in range(24)]
    mb.tube(loop, 0.035, seg=8, closed=True)
    mb.lathe([(0, 0.6), (0.07, 0.6), (0.07, 0.66), (0, 0.66)], seg=12, c=(-17.0, 0, z - 0.16))
    mb.lathe([(0, 0.6), (0.07, 0.6), (0.07, 0.66), (0, 0.66)], seg=12, c=(-17.0, 0, z + 0.16))
C.add(mb.mesh('ac_breakout', [X['dark'], X['yellow'], m['w_brown']], bevel=0.03, seg=2, angle=40), name='ac_breakout')
C.decal('AC BREAKOUT', 1.2, 0.14, (-17.0, 0.632, 0.9), normal='y', rot=(0, PI / 2, 0), color='#1b1b16', name='print')
# PA voltage leads (stay on during hi-pot)
mb = C.MB()
tube(mb, [(SX + 1.0, 3.45, FZ + 0.16), (-18.0, 1.8, -0.6), (-17.2, 0.62, 0.6)], 0.035, 0, seg=8, samples=40)
tube(mb, [(SX + 1.22, 3.45, FZ + 0.16), (-17.8, 1.7, -0.5), (-16.8, 0.62, 0.6)], 0.035, 1, seg=8, samples=40)
C.add(mb.mesh('pa_leads', [X['cabred'], X['cab']], angle=40), name='pa_leads')


def c19_plug(mb, z, mi_body, mi_cable=None, x_face=-15.23):
    """IEC C19 plug body pushed into the PSU's C20 inlet, strain relief toward -x."""
    mb.mi = mi_body
    mb.box(0.25, 1.3, 1.25, (x_face - 0.125, 2.0, z))
    mb.box(0.5, 1.15, 1.1, (x_face - 0.5, 2.0, z))
    mb.lathe([(0.3, 0.0), (0.26, 0.25), (0.16, 0.45), (0.14, 0.55)], seg=20, axis='-x', c=(x_face - 0.75, 2.0, z))
    for k in range(4):
        mb.box(0.03, 0.9, 0.04, (x_face - 0.45 + k * 0.1, 2.0, z + 0.57))


for i, z in enumerate((-0.9, -2.6)):
    mb = C.MB()
    c19_plug(mb, z, 0)
    C.add(mb.mesh('cord_plug_%d' % i, [X['cab']], bevel=0.04, seg=2, angle=40), name='hp__cord_%d' % i)
for i, pts in enumerate(([(SX + 1.27, 0.5, FZ + 0.15), (-18.2, 0.35, -0.9), (-17.75, 0.32, 0.6)],
                         [(SX + 1.27, 2.05, FZ + 0.15), (-18.4, 1.0, -0.8), (-17.75, 0.32, 1.3)],
                         [(-16.6, 0.32, -0.3), (-16.4, 1.2, -0.6), (-16.25, 2.0, -0.9), (-16.13, 2.0, -0.9)],
                         [(-17.2, 0.32, -0.3), (-16.8, 1.3, -1.8), (-16.25, 2.0, -2.6), (-16.13, 2.0, -2.6)])):
    mb = C.MB()
    tube(mb, pts, 0.09, 0, seg=12, samples=50)
    if i < 2:                                      # plug boot on the source's output socket
        mb.mi = 0
        mb.lathe([(0.0, 0.0), (0.2, 0.0), (0.2, 0.12), (0.12, 0.2), (0.1, 0.26)], seg=20, axis='z', c=(SX + 1.27, pts[0][1], FZ + 0.03))
    C.add(mb.mesh('cord_%d' % i, [X['cab']], angle=40), name='hp__cord_%d' % (i + 2))
log('ac side')

C.part('fx_scope')
OX, OZ = 28.8, 2.0
OF = OZ + 0.95
case('scope_case', OX, OF, 0.0, 3.4, 2.0, 1.9, X['scope'], band=X['teal'], band_h=0.1)
screen('scope', OX - 0.55, 1.15, OF, 2.05, 1.2)
mb = C.MB()
for i in range(6):
    knob(mb, OX + 0.8 + (i % 2) * 0.38, 1.6 - (i // 2) * 0.33, OF, 0.1, 0.08, 0, 1)
for i in range(4):
    mb.mi = 2                                      # BNC inputs with bayonet nubs
    mb.lathe([(0, 0.0), (0.12, 0.0), (0.12, 0.03), (0.09, 0.03), (0.09, 0.14), (0.0, 0.14)], seg=20, axis='z', c=(OX - 1.3 + i * 0.5, 0.4, OF))
    for s in (-1, 1):
        mb.cyl(0.02, 0.04, 6, 'x', (OX - 1.3 + i * 0.5 + s * 0.09, 0.4, OF + 0.11))
keys(mb, [(OX + 0.8 + (i % 2) * 0.38, 0.75 - (i // 2) * 0.2) for i in range(4)], 0.26, 0.12, 3, front_z=OF)
power_switch(mb, OX + 1.3, 0.25, OF)
C.add(mb.mesh('scope_controls', [X['knob'], X['knobcap'], m['screw'], X['key']], angle=40), name='scope_controls')
for i, col in enumerate(('#ffd166', '#2fd4b5', '#5ad1ff', '#ff6bd6')):
    C.decal('CH%d' % (i + 1), 0.28, 0.1, (OX - 1.3 + i * 0.5, 0.2, OF + 0.002), normal='+z', color='#101214', bg=col, name='print')
C.decal('DIGITAL OSCILLOSCOPE  4CH', 1.8, 0.13, (OX - 0.55, 1.86, OF + 0.002), normal='+z', color='#c6d1dc', name='print')

C.part('fx_hipot')
HX, HZ = -19.6, 3.4
HF = HZ + 1.2
case('hipot_case', HX, HF, 0.0, 3.0, 1.5, 2.4, X['hipot'], band=X['yellow'], band_h=0.12)
screen('hipot', HX - 0.55, 0.82, HF, 1.55, 0.78)
mb = C.MB()
knob(mb, HX + 0.65, 1.05, HF, 0.13, 0.12, 0, 1)
keys(mb, [(HX + 0.65, 0.55)], 0.5, 0.22, 2, front_z=HF)
keys(mb, [(HX + 1.2, 0.55)], 0.5, 0.22, 3, front_z=HF)
binding_post(mb, HX + 1.1, 1.05, HF, 0.1, 4, 1, L=0.18)
binding_post(mb, HX + 1.35, 1.05, HF, 0.1, 5, 1, L=0.18)
power_switch(mb, HX - 1.15, 0.22, HF)
mb.mi = 6                                          # beacon pole and base on the top
mb.lathe([(0, 1.5), (0.16, 1.5), (0.16, 1.56), (0.08, 1.6), (0.08, 1.8), (0.14, 1.82), (0.14, 1.86), (0, 1.86)], seg=20, c=(HX + 0.9, 0, HZ - 0.6))
C.add(mb.mesh('hipot_controls', [X['knob'], X['knobcap'], X['green'], X['red'], X['jred'], X['jblack'], X['beacon_base']], angle=40),
      name='hipot_controls')
mb = C.MB()
mb.lathe([(0, 1.83), (0.17, 1.83), (0.2, 1.9), (0.2, 2.0)] + [(0.2 * math.cos(a), 2.0 + 0.16 * math.sin(a)) for a in [PI / 2 * k / 6 for k in range(1, 7)]],
         seg=28, c=(HX + 0.9, 0, HZ - 0.6))
C.add(mb.mesh('beacon', [X['beacon']], angle=50), name='hp__beacon')
C.decal('HIPOT / GROUND BOND TESTER', 1.4, 0.09, (HX - 0.6, 1.3, HF + 0.002), normal='+z', color='#c6d1dc', name='print')
C.decal('START', 0.36, 0.09, (HX + 0.65, 0.36, HF + 0.002), normal='+z', color='#c6d1dc', name='print')
C.decal('STOP', 0.36, 0.09, (HX + 1.2, 0.36, HF + 0.002), normal='+z', color='#c6d1dc', name='print')
C.decal('HV      RTN', 0.42, 0.08, (HX + 1.225, 1.27, HF + 0.002), normal='+z', color='#ff8f9a', name='print')
C.decal('DANGER  HIGH VOLTAGE', 1.0, 0.12, (HX + 0.95, 0.22, HF + 0.002), normal='+z', color='#141414', bg='#e5c02b', name='print')
log('instruments')

# ---------------------------------------------------------------- hi-pot shorting parts (hidden until a setup needs them)
C.part('bench_hidden')
for i, z in enumerate((-0.9, -2.6)):
    mb = C.MB()
    c19_plug(mb, z, 0)
    mb.mi = 1                                      # L-N shorting loop out of the back
    mb.tube([(-16.1, 2.25, z - 0.25), (-16.35, 2.35, z - 0.2), (-16.42, 2.0, z), (-16.35, 1.65, z + 0.2), (-16.1, 1.75, z + 0.25)], 0.05, seg=10)
    C.add(mb.mesh('short_plug_%d' % i, [X['plug_red'], m['copper']], bevel=0.04, seg=2, angle=40), name='hp__plug' + 'AB'[i])
mb = C.MB()
mb.mi = 0
mb.box(0.25, 0.22, 2.7, (17.6, 2.32, 0.1))
mb.mi = 1
for zc in (-1.1, 1.3):
    mb.box(0.4, 0.08, 0.5, (17.6, 2.2, zc))
C.add(mb.mesh('sec_short_bar', [m['copper'], m['screw']], bevel=0.02, seg=2), name='hp__secbar')
for o in bpy.data.objects:
    if o.name.startswith(('hp__plug', 'hp__secbar')):
        o.hide_render = True
log('hidden parts')

# ---------------------------------------------------------------- prints, save, render, export
C.finish_decals(KEY)
log('decals')
rig = C.studio()
cams = {
    'hero': C.camera('cam_hero', (2, 26, 34), (4, 1.2, 0), 46, coll=rig),
    'fixture': C.camera('cam_fixture', (13.5, 9.5, 10.5), (21.5, 1.2, 0.0), 40, coll=rig),
    'ac': C.camera('cam_ac', (-11.5, 6.5, 9.5), (-18.5, 1.8, -1.0), 40, coll=rig),
    'scope': C.camera('cam_scope', (24.5, 5.0, 12.0), (27.0, 1.1, 2.0), 36, coll=rig),
}
bpy.context.scene.camera = cams['hero']
os.makedirs(os.path.join(HERE, 'renders'), exist_ok=True)
os.makedirs(os.path.join(PROJECT, 'models'), exist_ok=True)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, KEY + '.blend'), compress=True)
log('saved .blend')

st = C.stats()
log('triangles: total %d' % sum(st.values()))
for k in sorted(st, key=lambda k: -st[k]):
    print('   %-12s %7d' % (k, st[k]))

if 'norender' not in ARGS:
    which = [a.split('=')[1] for a in ARGS if a.startswith('only=')]
    for name, cam in cams.items():
        if which and name not in which[0].split(','):
            continue
        C.render(cam, os.path.join(HERE, 'renders', '%s_%s.jpg' % (KEY, name)), 1600, 900)
        log('render', name)

if 'noexport' not in ARGS:
    for o in bpy.data.objects:                     # hidden only in the renders; the web app shows them per setup
        if o.name.startswith(('hp__plug', 'hp__secbar')):
            o.hide_render = False
    size = C.export_clean(os.path.join(PROJECT, 'models', KEY + '.glb'))
    log('glb %.2f MB' % (size / 1e6))
