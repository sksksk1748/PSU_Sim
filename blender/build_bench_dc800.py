"""TE test bench for the 30 kW 800 V DC unit (index.html bench800Proc()).

Run:  blender -b --factory-startup --python blender/build_bench_dc800.py -- [norender] [noexport] [only=hero,fixture]
Writes blender/bench_dc800.blend, models/bench_dc800.glb and blender/renders/bench_dc800_*.jpg.
Positions follow bench800Proc() in index.html: the blind-mate receptacle takes the PSU's rear blades, the
800 V comes from the DC source behind the board through the orange HV interface box. Node names the web app
looks for:
  part__fx_<id>        clickable fixture part / instrument (FIX ids)
  part__bench_base     base plate, standoffs, fixture board (not clickable)
  part__bench_hidden   hp__plugA (HV+/HV- shorting plug on the HV test port), hp__secbar (+50 V / RTN shorting bar)
  hp__cord_<n>         800 V input cables that come off for a hi-pot test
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
KEY = 'bench_dc800'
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
    kapton=C.MAT('laminate_film', 0x2b2b2b, rough=0.45, coat=0.3),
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
    orange=C.MAT('hv_orange', 0xe8731a, rough=0.42, coat=0.2),
    orange_dk=C.MAT('hv_orange_dark', 0xb35a14, rough=0.45, coat=0.2),
    cab_hvp=C.MAT('cable_hv_orange', 0xe8731a, rough=0.5, coat=0.3),
    cab_hvn=C.MAT('cable_hv_dark', 0xb35a14, rough=0.5, coat=0.3),
    rcpt=C.MAT('rcpt_black', 0x1b1c1f, rough=0.55),
    insert=C.MAT('rcpt_insert', 0x2a2d33, rough=0.5),
    lamp=C.MAT('hv_lamp', 0xff3344, rough=0.2, coat=0.6, emit=0xff3344, emit_str=2.5),
    estop_y=C.MAT('estop_yellow', 0xf2c230, rough=0.4),
)
SCREENS = {'dcs': 'bench800_screen_dcs.png', 'pa': 'bench800_screen_pa.png', 'scope': 'bench_screen_scope.png',
           'hipot': 'bench_screen_hipot.png', 'eload': 'bench800_screen_eload.png'}
for k, fn in SCREENS.items():   # screens: the web app paints them live; the preview renders show a saved frame
    X['screen_' + k] = C.MAT('screen_' + k, 0x061210, rough=0.15, emit=0x000000)
    if C.set_image(X['screen_' + k], os.path.join(TEX, fn)):
        nt = X['screen_' + k].node_tree
        b = nt.nodes['Principled BSDF']
        nt.links.new(nt.nodes['image'].outputs['Color'], b.inputs['Emission Color'])
        b.inputs['Emission Strength'].default_value = 1.4
C.set_image(X['silk'], os.path.join(TEX, 'bench800_fx_silk.png'))
bpy.context.scene['canvas_mats'] = ['fx_silk'] + ['screen_' + k for k in SCREENS]


# ---------------------------------------------------------------- shared bench pieces (as in build_bench.py)
def tube(mb, pts, r, mi, seg=12, samples=None):
    mb.mi = mi
    mb.tube(pts, r, seg=seg, samples=samples)


def ring_lug(mb, x, y, z, ang=0.0, r=0.16, mi=0):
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
    mb.mi = metal_mi
    mb.lathe([(0, 0.0), (r * 1.25, 0.0), (r * 1.25, 0.03), (0, 0.03)], seg=6, axis=axis, c=(x, y, z))
    mb.mi = col_mi
    mb.lathe([(0, 0.03), (r, 0.03), (r * 1.04, 0.05), (r * 1.04, L * 0.75), (r * 0.9, L * 0.85), (r * 0.5, L * 0.88), (0, L * 0.88)], seg=24,
             axis=axis, c=(x, y, z))
    mb.mi = metal_mi
    mb.lathe([(0, L * 0.86), (r * 0.42, L * 0.86), (r * 0.42, L * 1.12), (r * 0.32, L * 1.18), (0, L * 1.18)], seg=16, axis=axis, c=(x, y, z))


def shrouded_jack(mb, x, y, z, r, col_mi, metal_mi, axis='y'):
    """4 mm safety jack for 1000 V: tall insulating shroud, socket recessed inside."""
    mb.mi = col_mi
    mb.lathe([(r * 0.55, 0.0), (r * 1.35, 0.0), (r * 1.35, 0.03), (r, 0.05), (r, 0.16), (r * 0.62, 0.16), (r * 0.62, 0.06)], seg=24, axis=axis, c=(x, y, z))
    mb.mi = metal_mi
    mb.lathe([(0, 0.05), (r * 0.3, 0.05), (r * 0.3, 0.1), (0, 0.1)], seg=12, axis=axis, c=(x, y, z))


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
    mb.mi = 2
    fw = 0.09
    for (bw, bh, bx, by) in ((w, fw, cx, yb + fw / 2), (w, fw, cx, y0 + h - fw / 2), (fw, hs, cx - w / 2 + fw / 2, yb + hs / 2),
                             (fw, hs, cx + w / 2 - fw / 2, yb + hs / 2)):
        mb.box(bw, bh, 0.06, (bx, by, front_z - 0.0))
    mb.mi = 3
    mb.box(w - 2 * fw + 0.01, hs - 2 * fw + 0.01, 0.04, (cx, yb + hs / 2, front_z - 0.02))
    mb.mi = 4
    if side_vents:
        rows = max(2, int((hs - 0.3) / 0.11))
        for s in (-1, 1):
            for i in range(rows):
                mb.box(0.012, 0.045, d * 0.45, (cx + s * (w / 2 + 0.002), yb + 0.16 + i * 0.11, front_z - d * 0.6))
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


def led(name, col, x, y, z):
    mt = C.MAT(name, col, rough=0.2, coat=0.6, emit=col, emit_str=2.0)
    mb = C.MB()
    mb.lathe([(0, 0.0), (0.1, 0.0), (0.1, 0.03), (0.085, 0.04), (0.085, 0.1)] + [(0.085 * math.cos(a), 0.1 + 0.085 * math.sin(a)) for a in [PI / 2 * k / 6 for k in range(1, 7)]], seg=20)
    C.add(mb.mesh(name, [mt], angle=50), loc=(x, y, z), name=name)


# ---------------------------------------------------------------- base plate + fixture board (x 18-25.9, z -4..4)
C.part('bench_base')
mb = C.MB()
mb.box(10.0, 0.25, 8.8, (21.4, 0.125, 0))
C.add(mb.mesh('base_plate', [X['plate']], bevel=0.035, seg=3), name='base_plate')
SO = ((18.4, -3.7), (25.5, -3.7), (18.4, 3.7), (25.5, 3.7))
mb = C.MB()
for (x, z) in SO:
    mb.mi = 0
    mb.cyl(0.13, 0.7, 6, 'y', (x, 0.6, z))
    mb.mi = 1
    mb.lathe([(0, 0), (0.2, 0), (0.2, 0.02), (0, 0.02)], seg=6, c=(x, 1.05, z))
C.add(mb.mesh('standoffs', [m['alu'], m['tin']], bevel=0.01, seg=1, angle=40), name='standoffs')
for (x, z) in SO:
    P.screw((x, 1.07, z), 'y', 0.11)
mb = C.MB()
mb.mi = 0
mb.box(7.9, 0.1, 8.0, (21.95, 1.0, 0))
me = mb.mesh('fixture_pcb', [X['fxpcb'], m['fr4']], bevel=0.006, seg=1)
for p_ in me.polygons:
    p_.material_index = 0 if abs(p_.normal.y) > 0.5 else 1
C.add(me, name='fixture_pcb')
mb = C.MB()
mb.quad_uv(7.9, 8.0, c=(21.95, 1.0505, 0), normal='y')
C.add(mb.mesh('fx_silk', [X['silk']], flat=True), name='fx_silk')
log('base')

# ---------------------------------------------------------------- blind-mate receptacle (faces the PSU, -x)
C.part('fx_rcpt')
mb = C.MB()
mb.mi = 0
mb.box(1.45, 2.65, 2.4, (17.225, 1.575, -2.5))          # 800 V section, orange
mb.mi = 1
mb.box(1.45, 2.65, 3.5, (17.225, 1.575, 1.75))          # 50 V section, black
mb.mi = 2
mb.box(0.12, 2.65, 7.4, (18.0, 1.575, -0.1))            # steel mounting flange
for (x0, z0) in ((18.0, -3.55), (18.0, 3.35)):
    mb.box(0.14, 0.4, 0.3, (x0, 0.45, z0))
mb.mi = 3                                               # contact slots on the mating face
for z in (-3.05, -2.45):
    mb.box(0.05, 0.95, 0.14, (16.49, 1.5, z))
mb.box(0.05, 0.6, 0.14, (16.49, 1.5, -1.7))
for z in (3.15, 2.85, 2.55, 2.25, 1.6, 1.3, 1.0, 0.7):
    mb.box(0.05, 1.45, 0.1, (16.49, 1.5, z))
mb.mi = 4                                               # guide chamfers around the HV slots
for z in (-3.05, -2.45):
    mb.box(0.03, 1.05, 0.22, (16.48, 1.5, z))
mb.mi = 5                                               # PE measuring window on the top: brass ring
mb.lathe([(0.08, 2.9), (0.16, 2.9), (0.16, 2.95), (0.12, 2.96), (0.08, 2.96)], seg=28, c=(17.1, 0, -1.7))
mb.mi = 3
mb.lathe([(0, 2.92), (0.08, 2.92), (0.08, 2.95), (0, 2.95)], seg=20, c=(17.1, 0, -1.7))
C.add(mb.mesh('receptacle', [X['orange'], X['rcpt'], m['steel'], m['recess'], X['orange_dk'], X['brass']], bevel=0.02, seg=2, angle=40), name='receptacle')
for (y, z) in ((0.7, -3.3), (2.45, -3.3), (0.7, 3.0), (2.45, 3.0)):
    P.screw((18.07, y, z), '+x', 0.08)
C.decal('HV+  HV-', 0.95, 0.16, (17.25, 2.902, -2.75), normal='y', color='#1b1b16', bg='#e5c02b', name='print')
C.decal('PE', 0.25, 0.12, (17.55, 2.902, -1.7), normal='y', color='#e5c02b', name='print')
C.decal('+50V   RTN', 1.0, 0.16, (17.25, 2.902, 1.75), normal='y', rot=(0, 0, 0), color='#c6d1dc', name='print')

C.part('fx_sig')
mb = C.MB()
mb.mi = 0
mb.box(1.45, 2.65, 1.3, (17.225, 1.575, -0.65))
mb.mi = 1
for r_ in range(4):
    for k in range(6):
        mb.box(0.03, 0.07, 0.07, (16.49, 1.15 + r_ * 0.25, -1.05 + k * 0.168))
mb.mi = 2                                               # ribbon to the control panel
path = [(18.06, 1.4, -0.65), (18.6, 1.12, -1.38), (21.9, 1.12, -1.42), (22.55, 1.12, -2.3)]
tube(mb, path, 0.05, 2, seg=8, samples=40)
C.add(mb.mesh('sig_insert', [X['insert'], m['gold'], m['plastic']], bevel=0.015, seg=1, angle=40), name='sig_insert')
log('receptacle')

# ---------------------------------------------------------------- HV interface box
C.part('fx_hvbox')
mb = C.MB()
mb.mi = 0
mb.box(3.2, 1.25, 2.5, (19.9, 1.675, -2.85))
mb.mi = 1
mb.box(3.24, 0.07, 2.54, (19.9, 2.335, -2.85))          # interlocked lid
mb.mi = 2
for x in (18.4, 21.4):                                    # hinge / latch blocks
    mb.box(0.3, 0.12, 0.16, (x, 2.32, -1.56))
mb.mi = 3
mb.box(0.62, 0.03, 0.62, (20.9, 2.385, -2.4))           # HV test port, recessed
mb.mi = 4
for z in (-2.55, -2.25):
    mb.cyl(0.05, 0.02, 12, 'y', (20.9, 2.39, z))
mb.mi = 1
mb.box(0.3, 0.12, 0.2, (21.2, 2.43, -3.8))              # interlock switch
for x in (19.6, 20.1):                                    # cable glands on the back face
    mb.lathe([(0, 0.0), (0.15, 0.0), (0.15, 0.05), (0.12, 0.08), (0.12, 0.16), (0.1, 0.18), (0, 0.18)], seg=6, axis='-z', c=(x, 1.5, -4.1))
mb.mi = 5                                                 # short orange bars into the receptacle's HV contacts
for z in (-3.05, -2.45):
    mb.box(0.4, 0.2, 0.18, (18.12, 1.5, z))
C.add(mb.mesh('hv_box', [X['orange'], X['dark'], m['steel'], m['recess'], m['gold'], X['orange_dk']], bevel=0.03, seg=2, angle=40), name='hv_box')
mb = C.MB()
mb.mi = 0                                                 # "HV present" lamp
mb.lathe([(0, 2.37), (0.16, 2.37), (0.16, 2.42), (0.12, 2.44)] + [(0.12 * math.cos(a), 2.44 + 0.12 * math.sin(a)) for a in [PI / 2 * k / 6 for k in range(1, 7)]],
         seg=24, c=(18.7, 0, -1.9))
C.add(mb.mesh('hv_lamp', [X['lamp']], angle=50), name='hv_lamp')
mb = C.MB()
shrouded_jack(mb, 19.2, 2.37, -1.9, 0.11, 0, 2)
shrouded_jack(mb, 19.6, 2.37, -1.9, 0.11, 1, 2)
mb.mi = 3                                                 # HV+ loop in its sleeve for the DC current probe
loop = P.round_poly([(19.95, 2.37, -3.6), (19.98, 2.78, -3.6), (20.42, 2.78, -3.6), (20.45, 2.37, -3.6)], 0.1, 5)
mb.tube(loop, 0.07, seg=12)
mb.mi = 4                                                 # the clamp-on DC current probe
mb.box(0.5, 0.3, 0.26, (20.2, 2.8, -3.6))
mb.box(0.18, 0.12, 0.3, (20.55, 2.8, -3.6))
tube(mb, [(20.64, 2.8, -3.6), (20.9, 2.9, -4.3), (20.4, 2.6, -5.4), (19.9, 2.25, -6.25)], 0.03, 4, seg=8, samples=30)
C.add(mb.mesh('hv_box_jacks', [X['jred'], X['jblack'], m['gold'], X['plug_red'], X['bezel']], bevel=0.012, seg=1, angle=40), name='hv_box_jacks')
C.decal('HV INTERFACE  ·  1000 VDC 50 A', 2.4, 0.2, (19.9, 1.85, -1.598), normal='+z', color='#1b1b16', name='print')
C.decal('DANGER 800 VDC', 1.0, 0.24, (19.0, 2.372, -3.4), normal='y', color='#141414', bg='#e5c02b', name='print')
C.decal('HV TEST', 0.5, 0.1, (20.9, 2.372, -2.85), normal='y', color='#141414', name='print')
C.decal('V+   V-', 0.55, 0.09, (19.4, 2.372, -2.12), normal='y', color='#141414', name='print')
log('hv box')
# (under the HV box) 800 V input cables, DC source -> HV box: removed for a hi-pot test
for i, (x0, x1, mat) in enumerate(((20.1, 19.6, X['cab_hvp']), (20.45, 20.1, X['cab_hvn']))):
    mb = C.MB()
    tube(mb, [(x0, 0.45, -6.0), (x0 - 0.1, 0.4, -5.3), (x1, 1.0, -4.6), (x1, 1.5, -4.26)], 0.09, 0, seg=14, samples=50)
    mb.mi = 0                                     # plug boot on the source
    mb.lathe([(0.0, 0.0), (0.15, 0.0), (0.15, 0.14), (0.11, 0.22), (0.1, 0.26)], seg=20, axis='z', c=(x0, 0.45, -6.04))
    C.add(mb.mesh('hv_cord_%d' % i, [mat], angle=40), name='hp__cord_%d' % i)


# ---------------------------------------------------------------- 50 V laminated busbar, shunt, load studs
C.part('fx_bus')
mb = C.MB()
mb.mi = 0
mb.box(6.05, 0.12, 2.5, (20.975, 1.16, 1.8))           # RTN (lower)
mb.box(2.35, 0.12, 2.5, (19.125, 1.32, 1.8))           # +50 V (upper), cut for the shunt
mb.box(2.4, 0.12, 2.5, (22.7, 1.32, 1.8))
mb.box(0.3, 0.12, 0.3, (22.5, 1.32, 3.12))             # tab to the short-circuit switch
mb.mi = 1
mb.box(6.1, 0.04, 2.56, (20.975, 1.24, 1.8))            # insulating film between the layers
C.add(mb.mesh('laminated_bus', [m['copper'], X['kapton']], bevel=0.012, seg=2, angle=40), name='laminated_bus')
mb = C.MB()
for (x, z) in ((18.4, 0.8), (18.4, 2.8), (19.6, 0.8), (19.6, 2.8), (22.2, 0.8), (22.2, 2.8)):
    hex_nut(mb, x, 1.42, z, 0.1, 0.06)
C.add(mb.mesh('bus_bolts', [m['screw']], angle=40), name='bus_bolts')

C.part('fx_shunt')
mb = C.MB()
mb.mi = 0
for x in (20.45, 21.35):
    mb.box(0.3, 0.32, 2.5, (x, 1.42, 1.8))
mb.mi = 1
for z in (1.0, 1.6, 2.2, 2.8):
    path = P.round_poly([(20.6, 1.5, z), (20.7, 1.5, z), (20.75, 1.62, z), (21.05, 1.62, z), (21.1, 1.5, z), (21.2, 1.5, z)], 0.04, 4)
    mb.sweep(path, [(-0.025, -0.15), (0.025, -0.15), (0.025, 0.15), (-0.025, 0.15)], up=(0, 0, 1))
C.add(mb.mesh('shunt_600a', [m['copper'], m['manganin']], bevel=0.014, seg=2, angle=40), name='shunt_600a')
mb = C.MB()
for x in (20.45, 21.35):
    mb.mi = 0
    mb.cyl(0.06, 0.22, 12, 'y', (x, 1.68, 2.9))
    hex_nut(mb, x, 1.62, 2.9, 0.08, 0.05)
    for z in (0.9, 2.1):
        hex_nut(mb, x, 1.6, z, 0.11, 0.06)
C.add(mb.mesh('shunt_hw', [m['screw']], angle=40), name='shunt_hw')
C.decal('600A / 60mV', 0.8, 0.12, (20.9, 1.585, 0.72), normal='+z', color='#e8e8e8', name='print')

C.part('fx_load')
mb = C.MB()
for z in (1.2, 2.6):
    mb.mi = 0
    mb.cyl(0.2, 1.0, 20, 'y', (23.6, 1.9, z))
    hex_nut(mb, 23.6, 1.46, z, 0.32, 0.16, mi=1)
    hex_nut(mb, 23.6, 2.25, z, 0.32, 0.16, mi=1)
    ring_lug(mb, 23.6, 2.35, z, ang=-0.2 if z > 2 else 0.35, r=0.34, mi=0)
mb.mi = 4
mb.lathe([(0.2, 1.38), (0.28, 1.38), (0.28, 1.44), (0.2, 1.44)], seg=24, c=(23.6, 0, 1.2))   # insulating bushing for RTN
tube(mb, [(24.0, 2.36, 2.5), (24.6, 2.5, 2.4), (25.7, 1.6, 0.5), (25.8, 1.2, -4.0), (25.6, 0.6, -6.05)], 0.2, 2, seg=16, samples=60)
tube(mb, [(24.0, 2.36, 1.3), (24.8, 2.4, 0.8), (26.1, 1.5, -1.0), (26.2, 1.1, -4.5), (26.1, 0.6, -6.05)], 0.2, 3, seg=16, samples=60)
C.add(mb.mesh('load_studs', [m['gold'], m['screw'], X['cabred'], X['cab'], X['kapton']], angle=40), name='load_studs')
log('power path')

# ---------------------------------------------------------------- measurement points and switches
C.part('fx_kelvin')
mb = C.MB()
for (x, mi) in ((18.6, 0), (19.2, 1)):
    binding_post(mb, x, 1.05, 3.6, 0.17, mi, 2, L=0.42, axis='y')
tube(mb, [(18.06, 1.6, 2.85), (18.35, 1.75, 3.2), (18.6, 1.55, 3.6)], 0.035, 3, seg=8, samples=30)
tube(mb, [(18.06, 1.75, 1.0), (18.6, 1.85, 2.6), (19.2, 1.55, 3.6)], 0.035, 4, seg=8, samples=30)
C.add(mb.mesh('kelvin_jacks', [X['jred'], X['jblack'], m['gold'], X['syel'], X['swht']], angle=40), name='kelvin_jacks')

C.part('fx_ripple')
mb = C.MB()
mb.mi = 0
mb.lathe([(0, 3.48), (0.16, 3.48), (0.16, 3.9), (0.13, 3.92), (0.13, 4.03), (0, 4.03)], seg=28, axis='z', c=(20.3, 1.3, 0))
for s in (-1, 1):
    mb.cyl(0.03, 0.06, 8, 'x', (20.3 + s * 0.15, 1.3, 3.97))
hex_nut(mb, 20.3, 1.3, 3.87, 0.21, 0.08, mi=0, axis='z')
mb.mi = 1
mb.box(0.16, 0.1, 0.26, (20.0, 1.1, 3.35))               # the 0.1 µF at the measuring point
tube(mb, [(20.3, 1.3, 4.04), (20.45, 1.0, 4.9), (22.6, 0.22, 5.5), (26.0, 0.22, 4.7), (27.5, 0.3, 3.7), (27.5, 0.4, 3.22)], 0.07, 2, seg=12, samples=80)
mb.mi = 0
mb.lathe([(0, 3.03), (0.13, 3.03), (0.13, 3.25), (0.09, 3.3), (0, 3.3)], seg=24, axis='z', c=(27.5, 0.4, 0))
C.add(mb.mesh('ripple_port', [m['screw'], m['mlcc'], X['coax']], angle=40), name='ripple_port')

C.part('fx_short')
mb = C.MB()
mb.mi = 0
mb.box(1.0, 0.6, 0.8, (22.6, 1.35, 3.6))
for i in range(5):
    mb.box(0.06, 0.5, 0.8, (22.18 + i * 0.21, 1.9, 3.6))
C.add(mb.mesh('short_heatsink', [m['alu']], bevel=0.012, seg=2), name='short_heatsink')
mb = C.MB()
mb.mi = 0
mb.box(0.32, 0.22, 0.32, (21.95, 1.16, 3.75))
mb.mi = 1
mb.lathe([(0, 1.27), (0.13, 1.27), (0.13, 1.4), (0.11, 1.44), (0, 1.45)], seg=28, c=(21.95, 0, 3.75))
C.add(mb.mesh('short_button', [X['jblack'], X['red']], bevel=0.015, seg=2, angle=40), name='short_button')
C.decal('SHORT', 0.42, 0.12, (21.95, 1.272, 3.42), normal='y', color='#e8e8e8', name='print')

C.part('fx_ext')
mb = C.MB()
for (x, mi) in ((24.6, 0), (25.1, 1)):
    binding_post(mb, x, 1.05, 3.3, 0.2, mi, 2, L=0.65, axis='y')
C.add(mb.mesh('ext_posts', [X['jred'], X['jblack'], m['gold']], angle=40), name='ext_posts')
P.relay(24.85, 2.6, 0.6, 0.45, 0.42, 'K4', yb=1.05)

C.part('fx_caps')
for z in (-0.85, -0.2):
    for k in range(6):
        P.ecap(19.2 + k * 0.62, z, 0.24, 0.9, 'sleeve', '80V\n5000µF', snap_in=False, y=1.05, face=PI / 2 + 0.3)
for i, x in enumerate((23.1, 23.7)):
    P.relay(x, -0.5, 0.5, 0.4, 0.4, 'K%d' % (i + 1), yb=1.05)

C.part('fx_ctrl')
mb = C.MB()
mb.mi = 0
mb.box(0.4, 0.25, 0.3, (22.7, 1.175, -3.3))
mb.mi = 1
f = mb.cyl(0.035, 0.38, 12, 'y', (0, 0.19, 0))
mb.transform(f, rot=(0.35, 0, 0))
mb.transform(f, loc=(22.7, 1.3, -3.3))
mb.mi = 2
mb.lathe([(0, 1.05), (0.16, 1.05), (0.16, 1.15), (0.13, 1.17), (0.13, 1.28), (0, 1.3)], seg=24, c=(22.7, 0, -2.7))
mb.mi = 2
mb.box(0.95, 0.15, 0.36, (25.0, 1.125, -2.85))
mb.mi = 3
for i in range(4):
    mb.box(0.12, 0.06, 0.14, (24.66 + i * 0.22, 1.23, -2.9 + (0.06 if i % 2 else -0.04)))
C.add(mb.mesh('ctrl_switches', [m['plastic'], m['screw'], X['red'], m['white']], bevel=0.012, seg=1, angle=40), name='ctrl_switches')
for i, col in enumerate((0x2bd66a, 0xffb547, 0x3d8bff, 0x2bd66a)):
    led('fx_led_%d' % i, col, 23.3 + i * 0.4, 1.05, -3.6)

C.part('fx_usb')
mb = C.MB()
mb.mi = 0
mb.box(1.0, 0.36, 0.6, (24.7, 1.23, -1.2))
mb.mi = 1
mb.box(0.6, 0.25, 0.15, (24.7, 1.18, -0.85))
tube(mb, [(25.2, 1.23, -1.2), (25.9, 1.0, -2.0), (26.6, 0.3, -3.5)], 0.06, 2, seg=10, samples=40)
C.add(mb.mesh('usb_adapter', [X['blue_mod'], m['plastic'], X['coax']], bevel=0.03, seg=2, angle=40), name='usb_adapter')
C.decal('USB-RS485 / I2C', 0.8, 0.12, (24.7, 1.413, -1.25), normal='y', color='#dfe6ee', name='print')
log('fixture signal side')

# ---------------------------------------------------------------- instruments behind the board
C.part('fx_dcs')
case('dcs_case', 19.0, -6.2, 0.0, 3.6, 1.8, 2.8, X['light'], band=X['slate'])
screen('dcs', 18.3, 1.0, -6.2, 1.75, 1.0)
mb = C.MB()
knob(mb, 19.55, 1.15, -6.2, 0.16, 0.12, 0, 1)
keys(mb, [(19.4 + i * 0.3, 0.5) for i in range(3)], 0.22, 0.12, 2, front_z=-6.2)
for (x, mi) in ((20.1, 3), (20.45, 4)):
    shrouded_jack(mb, x, 0.45, -6.2, 0.11, mi, 5, axis='z')
mb.mi = 6                                                 # emergency stop on a yellow collar
mb.lathe([(0, 0.0), (0.2, 0.0), (0.2, 0.04), (0, 0.04)], seg=28, axis='z', c=(20.4, 1.45, -6.2))
mb.mi = 7
mb.lathe([(0, 0.04), (0.08, 0.04), (0.08, 0.1), (0.15, 0.12), (0.16, 0.16), (0.12, 0.2), (0, 0.21)], seg=28, axis='z', c=(20.4, 1.45, -6.2))
power_switch(mb, 17.45, 0.3, -6.2)
C.add(mb.mesh('dcs_controls', [X['knob'], X['knobcap'], X['key'], X['orange'], X['orange_dk'], m['gold'], X['estop_y'], X['red']], angle=40),
      name='dcs_controls')
C.decal('DC POWER SOURCE  0-1000V  40kW', 1.75, 0.13, (18.3, 1.66, -6.198), normal='+z', color='#c6d1dc', name='print')
C.decal('HV OUT', 0.5, 0.09, (20.27, 0.72, -6.198), normal='+z', color='#c6d1dc', name='print')

C.part('fx_pa')
case('pa_case', 19.0, -6.3, 1.8, 3.4, 1.2, 2.6, X['light'], band=X['slate'], feet=False)
screen('pa', 18.3, 2.45, -6.3, 1.75, 0.75)
mb = C.MB()
knob(mb, 19.35, 2.45, -6.3, 0.13, 0.1, 0, 1)
for i in range(4):
    binding_post(mb, 19.8 + (i % 2) * 0.22, 2.25 + (i // 2) * 0.32, -6.3, 0.07, 2 if i % 2 == 0 else 3, 4, L=0.12)
tube(mb, [(19.8, 2.25, -6.16), (19.6, 2.7, -5.0), (19.3, 2.75, -3.0), (19.2, 2.55, -1.95)], 0.035, 2, seg=8, samples=40)
tube(mb, [(20.02, 2.25, -6.16), (19.8, 2.65, -5.0), (19.6, 2.7, -3.0), (19.6, 2.55, -1.95)], 0.035, 3, seg=8, samples=40)
C.add(mb.mesh('pa_controls', [X['knob'], X['knobcap'], X['jred'], X['jblack'], m['tin']], angle=40), name='pa_controls')
C.decal('POWER ANALYZER', 1.3, 0.12, (18.3, 2.9, -6.298), normal='+z', color='#c6d1dc', name='print')

C.part('fx_eload')
for k in range(3):
    case('eload_case_%d' % k, 24.4, -6.2, k * 0.95, 4.4, 0.9, 2.8, X['dark'], feet=(k == 0), top_vents=(k == 2), side_vents=True)
screen('eload', 23.4, 2.35, -6.2, 1.6, 0.6)
mb = C.MB()
for k in range(2):
    mb.mi = 4
    mb.box(1.2, 0.4, 0.03, (23.4, 0.47 + k * 0.95, -6.185))
for k in range(3):
    for i in range(3):
        knob(mb, 25.0 + i * 0.4, 0.55 + k * 0.95, -6.2, 0.1, 0.07, 0, 1)
for (x, mi) in ((25.6, 2), (26.1, 3)):
    binding_post(mb, x, 0.5, -6.2, 0.14, mi, 1, L=0.22)
C.add(mb.mesh('eload_controls', [X['knob'], X['knobcap'], X['jred'], X['jblack'], X['sbez']], angle=40), name='eload_controls')
C.decal('ELECTRONIC LOAD 3 x 10kW', 1.6, 0.12, (24.9, 2.72, -6.198), normal='+z', color='#c6d1dc', name='print')
log('dc source, analyzer, load')

# ---------------------------------------------------------------- scope and hi-pot tester (as on the 52 V bench)
C.part('fx_scope')
OX, OZ = 28.8, 2.0
OF = OZ + 0.95
case('scope_case', OX, OF, 0.0, 3.4, 2.0, 1.9, X['scope'], band=X['teal'], band_h=0.1)
screen('scope', OX - 0.55, 1.15, OF, 2.05, 1.2)
mb = C.MB()
for i in range(6):
    knob(mb, OX + 0.8 + (i % 2) * 0.38, 1.6 - (i // 2) * 0.33, OF, 0.1, 0.08, 0, 1)
for i in range(4):
    mb.mi = 2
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
mb.mi = 6
mb.lathe([(0, 1.5), (0.16, 1.5), (0.16, 1.56), (0.08, 1.6), (0.08, 1.8), (0.14, 1.82), (0.14, 1.86), (0, 1.86)], seg=20, c=(HX + 0.9, 0, HZ - 0.6))
C.add(mb.mesh('hipot_controls', [X['knob'], X['knobcap'], X['green'], X['red'], X['jred'], X['jblack'], X['beacon_base']], angle=40),
      name='hipot_controls')
mb = C.MB()
mb.lathe([(0, 1.83), (0.17, 1.83), (0.2, 1.9), (0.2, 2.0)] + [(0.2 * math.cos(a), 2.0 + 0.16 * math.sin(a)) for a in [PI / 2 * k / 6 for k in range(1, 7)]],
         seg=28, c=(HX + 0.9, 0, HZ - 0.6))
C.add(mb.mesh('beacon', [X['beacon']], angle=50), name='hp__beacon')
C.decal('HIPOT  AC 5kV / DC 10kV', 1.4, 0.09, (HX - 0.6, 1.3, HF + 0.002), normal='+z', color='#c6d1dc', name='print')
C.decal('START', 0.36, 0.09, (HX + 0.65, 0.36, HF + 0.002), normal='+z', color='#c6d1dc', name='print')
C.decal('STOP', 0.36, 0.09, (HX + 1.2, 0.36, HF + 0.002), normal='+z', color='#c6d1dc', name='print')
C.decal('HV      RTN', 0.42, 0.08, (HX + 1.225, 1.27, HF + 0.002), normal='+z', color='#ff8f9a', name='print')
C.decal('DANGER  HIGH VOLTAGE', 1.0, 0.12, (HX + 0.95, 0.22, HF + 0.002), normal='+z', color='#141414', bg='#e5c02b', name='print')
log('scope, hipot')

# ---------------------------------------------------------------- hi-pot shorting parts (hidden until a setup needs them)
C.part('bench_hidden')
mb = C.MB()
mb.mi = 0                                         # HV+/HV- shorting plug in the HV test port
mb.box(0.5, 0.42, 0.5, (20.9, 2.61, -2.4))
mb.lathe([(0, 2.82), (0.12, 2.82), (0.12, 2.9), (0.08, 2.94), (0, 2.94)], seg=20, c=(20.9, 0, -2.4))
mb.mi = 1
mb.tube([(20.75, 2.83, -2.55), (20.75, 2.95, -2.48), (20.75, 2.95, -2.32), (20.75, 2.83, -2.25)], 0.03, seg=8)
C.add(mb.mesh('hv_short_plug', [X['plug_red'], m['copper']], bevel=0.03, seg=2, angle=40), name='hp__plugA')
mb = C.MB()
mb.mi = 0
mb.box(0.25, 0.4, 2.6, (18.3, 1.6, 1.8))
mb.mi = 1
for z in (0.9, 2.7):
    hex_nut(mb, 18.3, 1.82, z, 0.09, 0.05, mi=1)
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
    'hero': C.camera('cam_hero', (6, 22, 30), (8, 1.2, -1.0), 46, coll=rig),
    'fixture': C.camera('cam_fixture', (13.0, 9.0, 9.5), (21.0, 1.4, -0.8), 40, coll=rig),
    'rear': C.camera('cam_rear', (28.5, 7.5, 3.0), (21.0, 1.4, -5.5), 40, coll=rig),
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
