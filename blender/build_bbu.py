"""Battery Backup Unit on the 52 V bus (index.html MODEL_C, key 'bbu').

Run:  blender -b --factory-startup --python blender/build_bbu.py -- [norender] [noexport] [only=hero,open]
Writes blender/bbu.blend, models/bbu.glb and blender/renders/bbu_*.jpg.
Part ids, positions and sizes follow MODEL_C.build() in index.html. Runtime hooks: socled__0..4 (gauge
LEDs on the front panel) and the 'cellcap' material (the insulator rings the web app tints by state of charge).
"""
import bpy, sys, os, time, math

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from lib import core as C          # noqa: E402
from lib import parts as P         # noqa: E402
from lib.parts import Y0, PI       # noqa: E402

PROJECT = os.path.dirname(HERE)
ARGS = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
T0 = time.time()
KEY = 'bbu'
TAU = 2 * PI


def log(*a):
    print('[%s %5.1fs]' % (KEY, time.time() - T0), *a, flush=True)


def CX(i):
    return -13.1 + i * 1.05


def CZ(j):
    return -3.0 + j * 0.857


C.reset(KEY)
m = P.mats()
C.set_image(m['silk'], os.path.join(HERE, 'textures', 'pcb_%s.png' % KEY))
C.set_image(m['sticker'], os.path.join(HERE, 'textures', 'sticker_%s.png' % KEY))
mb_ = dict(
    wrap=C.MAT('cell_wrap', 0x2f6db5, rough=0.28, coat=0.6, coat_rough=0.06),
    can=C.MAT('cell_can', 0xc7ccd3, metal=1, rough=0.22),
    cap=C.MAT('cellcap', 0x8bd17c, rough=0.75),
    holder=C.MAT('cell_holder', 0x202226, rough=0.55),
    tray=C.MAT('pack_tray', 0x1a1b1e, rough=0.6),
    nickel=C.MAT('nickel_strip', 0xc9cdd2, metal=1, rough=0.3),
    weld=C.MAT('weld_spot', 0x8a8378, metal=1, rough=0.55),
    sil_red=C.MAT('silicone_red', 0xb3262d, rough=0.5),
    sil_black=C.MAT('silicone_black', 0x1c1c1c, rough=0.5),
    shrink=C.MAT('heatshrink', 0x101012, rough=0.4, coat=0.3),
    tie=C.MAT('cable_tie', 0xe9e7e0, rough=0.45),
    sense=C.MAT('sense_wire', 0xe6e6e2, rough=0.45),
)
X = mb_

# ---------------------------------------------------------------- chassis, board, fan
C.part('housing')
P.housing([], led_text=('PWR', 'CHG', 'DSG'), soc_z=tuple(-0.65 - i * 0.53 for i in range(5)))
C.part('pcb')
P.pcb_board(x0=2.0, length=12.4, mounts=(2.8, 8.2, 13.8))
C.part('fan')
P.fan(-14.5, 2.15, 1.7, cable=False)
log('chassis')

# ---------------------------------------------------------------- battery pack
C.part('cells')
# moulded tray: floor, end walls, top side rails
mb = C.MB()
mb.box(14.9, 0.3, 7.1, (-6.25, 0.15, 0))
for x in (-13.75, 1.25):
    mb.box(0.2, 2.9, 7.1, (x, 0.3 + 1.45, 0))
for s in (-1, 1):
    mb.box(14.9, 0.25, 0.22, (-6.25, 2.975, s * 3.52))
    mb.box(14.9, 0.25, 0.22, (-6.25, 0.425, s * 3.52))
    for x in (-10.5, -6.25, -2.0):           # side posts between the rails
        mb.box(0.3, 2.3, 0.22, (x, 1.7, s * 3.52))
C.add(mb.mesh('pack_tray', [X['tray']], bevel=0.04, seg=2), name='pack_tray')
for x in (-13.75, 1.25):
    for z in (-3.2, 3.2):
        P.screw((x, 3.2, z), 'y', 0.09)

holes = [C.circle(0.405, 28, CX(i), CZ(j)) for i in range(14) for j in range(8)]
outline = C.rrect(14.7, 6.9, 0.15, 3, cx=-6.25, cz=0)
for yc, nm in ((2.95, 'holder_top'), (0.5, 'holder_bottom')):
    C.add(C.curve_panel(nm, outline, holes, 0.2, bevel=0.015, bres=1, plane='xz', c=(0, yc, 0), mats=[X['holder']]), name=nm)


def cell_mesh():
    """Cylindrical Li-ion cell (origin at the bottom, top at local 2.8): PVC wrap folded over the
    crimped shoulder, gasket, raised positive cap."""
    def build():
        mb = C.MB()
        r = 0.4
        mb.mi = 0
        mb.lathe([(0, 0.0), (r * 0.9, 0.0), (r * 0.985, 0.012), (r, 0.04), (r, 2.7), (r * 0.995, 2.745), (r * 0.97, 2.77),
                  (r * 0.92, 2.782), (r * 0.88, 2.784)], seg=40)
        mb.mi = 1
        mb.lathe([(r * 0.88, 2.784), (r * 0.6, 2.786), (r * 0.42, 2.79), (r * 0.4, 2.8), (r * 0.38, 2.822), (r * 0.33, 2.832),
                  (0, 2.835)], seg=40)
        return mb.mesh('cell', [X['wrap'], X['can']], angle=30)
    return C.cached(('cell',), build)


def cellcap_mesh():
    def build():
        mb = C.MB()
        mb.lathe([(0.165, 2.786), (0.36, 2.786), (0.37, 2.795), (0.36, 2.804), (0.165, 2.804)], seg=40)
        return mb.mesh('cellcap', [X['cap']], angle=40)
    return C.cached(('cellcap',), build)


for i in range(14):
    for j in range(8):
        C.add(cell_mesh(), loc=(CX(i), 0.3, CZ(j)), name='cell')
        C.add(cellcap_mesh(), loc=(CX(i), 0.3, CZ(j)), name='cellcap')
C.decal('Li-ion 14S8P   50.4V  20Ah  1.0kWh', 4.6, 0.18, (-6.25, 3.101, -3.52), normal='y', color='#e8e8e2', name='print')
C.decal('CAUTION: DO NOT SHORT  ·  DO NOT PUNCTURE', 4.6, 0.16, (-6.25, 3.101, 3.52), normal='y', color='#f0c060', name='print')
log('cells')

C.part('nickel')
mb = C.MB()
mb.mi = 0
for i in range(14):
    mb.box(0.22, 0.03, 6.8, (CX(i), 3.15, 0))
    for j in range(8):              # bent tab down onto each cap
        mb.box(0.3, 0.012, 0.26, (CX(i), 3.141, CZ(j)))
for i in range(13):
    zz = 3.28 if i % 2 == 0 else -3.28
    mb.box(1.05, 0.03, 0.24, (CX(i) + 0.525, 3.15, zz))
C.add(mb.mesh('nickel_strips', [X['nickel']], bevel=0.006, seg=1, angle=40), name='nickel_strips')
mb = C.MB()
for i in range(14):
    for j in range(8):
        for dz in (-0.06, 0.06):
            mb.cyl(0.028, 0.004, 8, 'y', (CX(i) - 0.05, 3.167, CZ(j) + dz))
            mb.cyl(0.028, 0.004, 8, 'y', (CX(i) + 0.05, 3.167, CZ(j) + dz))
C.add(mb.mesh('weld_spots', [X['weld']], angle=60), name='weld_spots')

C.part('tsense')
mb = C.MB()
for i in (3, 6, 9, 12):
    x = CX(i) + 0.525
    mb.mi = 0
    mb.lathe([(0, -0.1), (0.07, -0.085), (0.11, -0.03), (0.12, 0.02), (0.1, 0.07), (0.05, 0.1), (0, 0.105)], seg=16, c=(x, 3.24, 0))
    mb.mi = 1
    for dx in (-0.025, 0.025):
        P.wire(mb, [(x + dx, 3.25, 0.1), (x + dx, 3.26, 0.6), (x + dx, 3.22, 2.0), (x + dx * 2, 3.2, 3.1), (x + dx * 3, 3.22, 3.3)], 0.016, 1, seg=6)
    mb.mi = 2
    mb.box(0.36, 0.006, 0.4, (x, 3.33, 0.02))
C.add(mb.mesh('ntc_beads', [m['epoxy'], X['sense'], m['kapton']], angle=40), name='ntc_beads')
for i in (3, 6, 9, 12):
    C.decal('NTC', 0.22, 0.1, (CX(i) + 0.525, 3.336, -0.12), normal='y', color='#3b2408', name='print')

C.part('harness')
mb = C.MB()
mb.mi = 0
for k in range(6):                   # flat bundle of balance leads along the side rail
    dz = (k - 2.5) * 0.06
    P.wire(mb, [(-13.4, 3.22, 3.36 + dz), (-6.2, 3.22, 3.36 + dz), (0.6, 3.22, 3.36 + dz), (1.2, 3.2, 3.3 + dz * 0.6),
                (2.0, 2.6, 3.15 + dz * 0.4), (2.75, Y0 + 0.8, 2.95 + dz * 0.3), (2.85 + k * 0.05, Y0 + 0.47, 2.9)], 0.028, 0, seg=6, samples=60)
for i in range(14):                  # tap from each series node to the bundle
    zt = 3.4
    P.wire(mb, [(CX(i), 3.17, 3.2), (CX(i), 3.22, 3.32), (CX(i) + 0.2, 3.25, zt - 0.02), (CX(i) + 0.45, 3.24, 3.36)], 0.022, 0, seg=6)
mb.mi = 1
for x in (-12.5, -10.0, -7.5, -5.0, -2.5, 0.0):  # cable ties
    prof = [(0.012 * math.cos(TAU * k / 6), 0.03 * math.sin(TAU * k / 6)) for k in range(6)]
    loop = [(x, 3.22 + 0.075 * math.cos(TAU * k / 16), 3.36 + 0.2 * math.sin(TAU * k / 16)) for k in range(16)]
    mb.sweep(loop, prof, closed=True, up=(1, 0, 0))
    mb.box(0.08, 0.06, 0.07, (x, 3.31, 3.5))
C.add(mb.mesh('balance_harness', [X['sense'], X['tie']], angle=40), name='balance_harness')

C.part('cable')
mb = C.MB()
P.wire(mb, [(CX(13), 3.3, -2.03), (CX(13), 3.5, -2.05), (CX(13) + 0.25, 3.62, -2.25), (1.3, 3.58, -2.4), (1.8, 1.9, -2.4),
            (1.74, Y0 + 0.8, -2.4), (1.72, Y0 + 0.5, -2.4)], 0.13, 0, seg=18, samples=70)
P.wire(mb, [(CX(0), 3.3, -2.88), (CX(0), 3.5, -2.95), (-13.0, 3.62, -3.55), (-6.0, 3.62, -3.55), (0.5, 3.62, -3.55), (1.8, 2.0, -3.4),
            (2.08, Y0 + 0.8, -3.3), (2.1, Y0 + 0.45, -3.3)], 0.13, 1, seg=18, samples=100)
mb.mi = 2                            # heat-shrink sleeves over the crimps
for p in ((CX(13), 3.42, -2.03), (1.72, Y0 + 0.62, -2.4), (CX(0), 3.42, -2.88), (2.1, Y0 + 0.57, -3.3)):
    mb.cyl(0.15, 0.2, 18, 'y', p)
mb.mi = 3                            # tinned lugs: crimp barrel + flat tongue under the bolt
for (x, z) in ((CX(13), -2.15), (CX(0), -3.0)):
    mb.box(0.36, 0.05, 0.5, (x, 3.19, z))
    mb.cyl(0.11, 0.16, 14, 'y', (x, 3.3, z + 0.12))
for (x0, x1, yb, z) in ((1.72, 2.0, Y0 + 0.27, -2.4), (2.1, 2.4, Y0 + 0.2, -3.3)):
    mb.cyl(0.11, 0.2, 14, 'y', (x0, yb + 0.13, z))
    mb.box(x1 - x0 + 0.2, 0.03, 0.24, ((x0 + x1) / 2 + 0.05, yb + 0.015, z))
mb.cyl(0.13, 0.2, 20, 'y', (2.4, Y0 + 0.1, -3.3))   # B- post
C.add(mb.mesh('battery_cables', [X['sil_red'], X['sil_black'], X['shrink'], m['tin']], angle=40), name='battery_cables')
P.screw((CX(13), 3.215, -2.27), 'y', 0.08)
P.screw((CX(0), 3.215, -3.12), 'y', 0.08)
P.screw((2.0, Y0 + 0.3, -2.4), 'y', 0.1)
P.screw((2.4, Y0 + 0.23, -3.3), 'y', 0.1)
C.decal('B+', 0.22, 0.16, (2.25, Y0 + 0.003, -2.9), normal='y', color='#e6efe8', name='silk')
C.decal('B−', 0.22, 0.16, (2.75, Y0 + 0.003, -3.3), normal='y', color='#e6efe8', name='silk')
log('pack wiring')

# ---------------------------------------------------------------- BMS board (battery side)
C.part('packfuse')
mb = C.MB()
mb.mi = 0
mb.box(1.0, 0.46, 0.55, (2.7, Y0 + 0.25, -2.4))
mb.mi = 1
for x in (2.0, 3.4):
    mb.box(0.3, 0.22, 0.5, (x, Y0 + 0.11, -2.4))
mb.mi = 2
mb.box(1.62, 0.05, 0.42, (2.7, Y0 + 0.245, -2.4))
C.add(mb.mesh('fuse_body', [m['ceramic'], m['tin'], m['copper']], bevel=0.03, seg=2), name='fuse_body')
P.screw((3.4, Y0 + 0.27, -2.4), 'y', 0.1)
C.decal('MIDI  100A\n58V DC', 0.8, 0.3, (2.7, Y0 + 0.483, -2.4), normal='y', color='#2a2a2a', name='print')

C.part('bms_fet')
for z in (-2.9, -2.1, -1.3, -0.5):
    P.d2pak(4.4, z, 'BMS')
P.ic(3.7, -1.3, 0.35, 0.35, 0.08, 'qfn', 4, 'DRV')
P.smd_rows(3.7, -0.85, 2, 1, kinds='rc')

C.part('afe')
P.ic(3.4, 1.6, 0.7, 0.7, 0.1, 'qfp', 10, 'AFE\n14S')


def res2512():
    def build():
        mb = C.MB()
        mb.mi = 0
        mb.box(0.16, 0.07, 0.1, (0, 0.035, 0))
        mb.mi = 1
        for s in (-1, 1):
            mb.box(0.035, 0.074, 0.104, (s * 0.095, 0.037, 0))
        return mb.mesh('res2512', [m['res'], m['tin']], bevel=0.008, seg=1, bake=True)
    return C.cached(('res2512',), build)


for i in range(14):
    C.add(res2512(), loc=(4.2 + (i % 2) * 0.32, Y0, 1.0 + (i // 2) * 0.24), name='balance_res')
mb = C.MB()                           # J1: wire-to-board header for the balance leads
mb.mi = 0
mb.box(1.2, 0.45, 0.5, (3.0, Y0 + 0.225, 2.9))
mb.box(0.5, 0.08, 0.12, (3.0, Y0 + 0.49, 2.66))
mb.mi = 1
for k in range(8):
    for r in (-1, 1):
        mb.box(0.1, 0.02, 0.1, (2.58 + k * 0.12, Y0 + 0.455, 2.9 + r * 0.1))
C.add(mb.mesh('j1_header', [m['white'], m['recess']], bevel=0.015, seg=1), name='j1_header')
C.decal('J1  BALANCE', 0.7, 0.12, (3.0, Y0 + 0.003, 3.3), normal='y', color='#e6efe8', name='silk')

C.part('shunt_b')
P.shunt(4.9, 0.3, 'R0.5m')
P.ic(5.65, 0.95, 0.3, 0.3, 0.08, 'qfn', 4, 'CSA')
log('bms')

# ---------------------------------------------------------------- bidirectional DC-DC + bus side
C.part('cap_batt')
for z in (-2.8, -1.9, 1.9, 2.8):
    P.ecap(5.5, z, 0.4, 1.4, 'sleeve_gray', '80V\n470µF', snap_in=False, stripe='#c4c9d0')

C.part('dcdc_sw')
P.heatsink(6.9, -0.1, 6.8, 3.0, 0.8, 13, name='heatsink_dcdc')
for i in range(8):
    P.to247(6.565, -3.07 + i * 0.85, 0.75, 'MOS\n100V')

C.part('dcdc_l')
for z in (-1.8, 1.6):
    P.ecore(8.9, z, 1.2, 1.7, 1.5, 'edgewise', 7)

C.part('cap_bus')
for x in (10.3, 11.1):
    for z in (-2.8, -1.9, -1.0, -0.1, 0.8, 1.7):
        P.ecap(x, z, 0.4, 1.4, 'sleeve_gray', '80V\n470µF', snap_in=False, stripe='#c4c9d0')

C.part('oring')
for z in (-1.8, -0.6, 0.6, 1.8):
    P.d2pak(12.8, z, 'ORING')
P.ic(12.8, -2.8, 0.45, 0.45, 0.1, 'qfn', 5, 'HSC')
P.ic(12.8, 2.8, 0.4, 0.6, 0.28, 'smc', text='TVS')
mb = C.MB()                           # R30 pre-charge resistor: ceramic body on bent leads
mb.mi = 0
mb.box(0.8, 0.36, 0.38, (12.0, Y0 + 0.22, -3.0))
mb.mi = 1
for s in (-1, 1):
    mb.tube([(12.0 + s * 0.38, Y0 + 0.2, -3.0), (12.0 + s * 0.5, Y0 + 0.2, -3.0), (12.0 + s * 0.52, Y0 + 0.1, -3.0),
             (12.0 + s * 0.52, Y0 - 0.06, -3.0)], 0.025, seg=8)
C.add(mb.mesh('precharge_res', [m['ceramic'], m['tin']], bevel=0.03, seg=2), name='precharge_res')
C.decal('10W  10Ω J', 0.6, 0.14, (12.0, Y0 + 0.403, -3.0), normal='y', color='#3a3a36', name='print')

C.part('connector')
P.busbar_connector()

C.part('mcu')
C.add(P.card(12.0, 3.25, 2.2, 1.6), loc=(12.0, Y0, 3.25), name='ctrl_card')
P.ic(11.6, 3.21, 0.7, 0.7, 0.08, 'qfp', 10, 'MCU\nBBU', y=Y0 + 0.95, facing='-z')
P.ic(12.55, 3.21, 0.4, 0.3, 0.06, 'soic', 4, 'EEP', y=Y0 + 1.05, facing='-z')
P.ic(12.55, 3.21, 0.4, 0.3, 0.06, 'soic', 4, 'CAN', y=Y0 + 0.55, facing='-z')
for i in range(6):
    P.smd(11.15 + i * 0.18, 3.21, 'cr'[i % 2], y=Y0 + 0.42, facing='-z')
C.decal('BBU CTRL', 0.7, 0.14, (12.55, Y0 + 1.45, 3.2085), normal='-z', color='#e6efe8', name='silk')
log('dc-dc + bus')

# ---------------------------------------------------------------- prints, save, render, export
C.finish_decals(KEY)
log('decals')
rig = C.studio()
cams = {
    'hero': C.camera('cam_hero', (-7, 17, 25), (0, 1.4, 0), 38, coll=rig),
    'open': C.camera('cam_open', (-10, 15, 17), (-0.5, 1.4, 0), 38, coll=rig),
    'pack': C.camera('cam_pack', (-13.5, 9.5, 9.5), (-7.0, 2.6, -0.5), 34, coll=rig),
    'board': C.camera('cam_board', (14.5, 9.0, 10.5), (7.5, 1.2, 0.0), 34, coll=rig),
    'front': C.camera('cam_front', (-27, 6.5, 7.5), (-15, 2.1, 0), 26, coll=rig),
    'rear': C.camera('cam_rear', (25, 8, -9), (14.5, 1.5, 0), 30, coll=rig),
}
bpy.context.scene.camera = cams['hero']
os.makedirs(os.path.join(HERE, 'renders'), exist_ok=True)
os.makedirs(os.path.join(PROJECT, 'models'), exist_ok=True)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, KEY + '.blend'), compress=True)
log('saved .blend')

st = C.stats()
log('triangles: total %d' % sum(st.values()))
for k in sorted(st, key=lambda k: -st[k]):
    print('   %-10s %7d' % (k, st[k]))

if 'norender' not in ARGS:
    cover = bpy.data.objects['cover']
    cover_objs = [o for o in bpy.data.objects if o.parent == cover]
    which = [a.split('=')[1] for a in ARGS if a.startswith('only=')]
    for name, cam in cams.items():
        if which and name not in which[0].split(','):
            continue
        hide = name not in ('hero', 'front')
        for o in cover_objs:
            o.hide_render = hide
        C.render(cam, os.path.join(HERE, 'renders', '%s_%s.jpg' % (KEY, name)), 1600, 900)
        log('render', name)
    for o in cover_objs:
        o.hide_render = False

if 'noexport' not in ARGS:
    size = C.export_clean(os.path.join(PROJECT, 'models', KEY + '.glb'))
    log('glb %.2f MB' % (size / 1e6))
