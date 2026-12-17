"""4.4 kW 52 V data-center PSU (index.html MODEL_B, key 'dc52').

Run:  blender -b --factory-startup --python blender/build_dc52.py -- [norender] [noexport]
Writes blender/dc52.blend, models/dc52.glb and blender/renders/dc52_*.png.
Part ids, positions and sizes follow MODEL_B.build() in index.html, so labels, flow paths,
explode vectors and the TE bench keep lining up.
"""
import bpy, sys, os, math, time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from lib import core as C          # noqa: E402
from lib import parts as P         # noqa: E402
from lib.parts import Y0, PI       # noqa: E402

PROJECT = os.path.dirname(HERE)
ARGS = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
T0 = time.time()


def log(*a):
    print('[dc52 %5.1fs]' % (time.time() - T0), *a, flush=True)


C.reset('dc52')
m = P.mats()
C.set_image(m['silk'], os.path.join(HERE, 'textures', 'pcb_dc52.png'))
C.set_image(m['sticker'], os.path.join(HERE, 'textures', 'sticker_dc52.png'))

# ---------------------------------------------------------------- chassis, board, fan
C.part('housing')
P.housing([(-0.9, 1.4), (-2.6, 1.4)])
C.part('pcb')
P.pcb_board(slots=[(4.4, -0.4, 0.3)])
C.part('fan')
P.fan(-14.5, 2.15, 1.7)
log('chassis')

# ---------------------------------------------------------------- AC input
C.part('ac_inlet')
for z in (-0.9, -2.6):
    P.inlet(z, 1.4)
    P.ac_wires(z)

C.part('ats')
mb = C.MB()
mb.prism(C.rrect(2.2, 3.6, 0.1, 3, cx=-12.2, cz=-1.75), 0.08, 'xz', c=(0, Y0 + 0.04, 0))
C.add(mb.mesh('ats_board', [m['pcb_blue']], bevel=0.01, seg=1), name='ats_board')
for z, k in ((-0.9, 'A'), (-2.6, 'B')):
    P.relay(-12.4, z, 1.1, 1.5, 1.3, 'K%s\n12VDC  30A' % ('1' if k == 'A' else '2'), yb=Y0 + 0.08)
    P.dome_led('relayled__' + k, -11.72, z + 0.42, Y0 + 0.08, 'relayled_' + k)
P.ic(-11.45, -1.75, 0.5, 0.5, 0.1, 'qfn', 6, 'MCU', y=Y0 + 0.08)
for z in (-0.9, -2.6):
    P.ic(-11.45, z, 0.26, 0.3, 0.08, 'sot', y=Y0 + 0.08)
    P.smd_rows(-11.45, z + (0.32 if z > -1.75 else -0.32), 2, 1, kinds='rc', y=Y0 + 0.08)
P.smd_rows(-11.5, -1.25, 3, 1, kinds='crr', y=Y0 + 0.08)
P.smd_rows(-11.5, -2.25, 3, 1, kinds='rcc', y=Y0 + 0.08)
C.decal('ATS', 0.36, 0.16, (-11.5, Y0 + 0.083, -3.3), normal='y', color='#e6ecf5', name='silk')

C.part('fuse')
P.fuse(-11.9, 0.9, Y0 + 0.45)

C.part('emi')
for x in (-10.6, -9.0):
    P.toroid(x, -1.4, Y0 + 1.1, 0.7, 0.3, 'core_emi', ((0.5 * PI, 0.74 * PI), (1.5 * PI, 0.74 * PI)), rw=0.034)
for x, z in ((-12.0, 2.6), (-9.8, 1.4)):
    P.xcap(x, z)
for x in (-10.2, -9.4):
    P.ycap(x, -3.15, Y0 + 0.7)

C.part('inrush')
P.ntc(-7.8, 0.6, Y0 + 0.85)
P.relay(-7.8, -1.6, 0.9, 1.1, 1.0, 'K3\n12VDC', color='relay_dark')
log('ac input')

# ---------------------------------------------------------------- primary
C.part('pfc_l')
for z in (-2.25, 0.85):
    P.toroid(-5.9, z, Y0 + 1.4, 0.9, 0.42, 'core_pfc', ((PI, 1.72 * PI),), rw=0.058)

C.part('pfc_sw')
P.heatsink(-3.9, -0.1, 6.9, 3.0, 0.85, 13, name='heatsink_pfc')
for i, z in enumerate((-2.95, -1.8, -0.65, 0.5, 1.65, 2.8)):
    gan = i < 4
    P.to247(-4.235, z, 1.0, 'GaN\n650V' if gan else 'Si\n650V', dot='#3ddc84' if gan else '#ecece6')

C.part('bulk')
for z in (-2.6, -0.6, 1.4):
    P.ecap(-1.6, z, 0.95, 3.2, 'sleeve', '450V\n500µF\n105°C')

C.part('llc_sw')
P.heatsink(1.0, -0.1, 6.9, 3.0, 0.75, 13, name='heatsink_llc')
for i in range(8):
    P.to247(0.665, -3.07 + i * 0.85, 0.75, 'SJ\n650V')

C.part('resonant')
for z in (-2.9, 0.3):
    P.ecore(2.6, z, 0.7, 1.1, 0.8, 'round')
for z in (-1.75, 1.45):
    P.filmcap(2.6, z)
log('primary')

# ---------------------------------------------------------------- isolation
C.part('xfmr')
for z in (-1.65, 1.55):
    P.transformer(4.4, z, 1.9, 2.2, 2.6)

C.part('sb')
P.aux_xfmr(4.4, -3.3)
P.ic(3.45, -3.35, 0.4, 0.45, 0.2, 'soic', 4, 'FLY')
P.ecap(5.4, -3.35, 0.22, 0.6, 'sleeve', '', snap_in=False)

C.part('isolator')
P.ic(4.4, 3.25, 0.4, 0.7, 0.14, 'soic', 6, 'ISO\n5kV')
log('isolation')

# ---------------------------------------------------------------- secondary
C.part('sr')
P.sr_board(6.8, -1.65, 'SR-A')
P.sr_board(6.8, 1.55, 'SR-B')

C.part('outcap')
for z in (-2.0, 0.9):
    P.ecore(8.4, z, 0.9, 1.2, 1.0, 'edgewise', 6)
for x in (9.65, 10.5):
    for z in (-2.9, -2.0, -1.1, -0.2, 0.7, 1.6, 2.5):
        P.ecap(x, z, 0.4, 1.4, 'sleeve_gray', '80V\n470µF', snap_in=False, stripe='#c4c9d0')
for z in (-2.5, -1.5, -0.5, 0.9, 1.9, 2.9):
    P.polycap(11.25, z, 0.26, 0.75)

C.part('shunt')
mb = C.MB()
mb.mi = 0
for x in (11.65, 12.55):
    mb.box(0.36, 0.04, 0.72, (x, Y0 + 0.02, 0.3))
mb.mi = 1
path = P.round_poly([(11.5, Y0 + 0.075, 0.3), (11.7, Y0 + 0.075, 0.3), (11.7, Y0 + 0.38, 0.3), (12.5, Y0 + 0.38, 0.3),
                     (12.5, Y0 + 0.075, 0.3), (12.7, Y0 + 0.075, 0.3)], 0.07, 6)
mb.sweep(path, [(-0.035, -0.3), (0.035, -0.3), (0.035, 0.3), (-0.035, 0.3)], up=(0, 0, 1))
C.add(mb.mesh('shunt', [m['copper'], m['manganin']], bevel=0.008, seg=2, angle=40), name='shunt')
C.decal('R0.2m', 0.5, 0.2, (12.1, Y0 + 0.4155, 0.3), normal='y', color='#3a3a36', name='print')
P.ic(12.1, -0.75, 0.35, 0.3, 0.08, 'soic', 4, 'CSA')

C.part('oring')
for z in (-1.8, -0.6, 0.6, 1.8):
    P.d2pak(13.2, z, 'ORING')
P.ic(13.2, -2.8, 0.45, 0.45, 0.1, 'qfn', 5, 'HSC')
P.ic(13.2, 2.8, 0.4, 0.6, 0.28, 'smc', text='TVS')
P.smd_rows(12.75, -2.8, 1, 3, kinds='rcr')

C.part('connector')
P.busbar_connector()
log('secondary')

# ---------------------------------------------------------------- control cards
C.part('dsp_pri')
C.add(P.card(-1.6, 2.95, 2.2, 1.8), loc=(-1.6, Y0, 2.95), name='ctrl_card')
P.ic(-2.0, 2.99, 0.7, 0.7, 0.08, 'qfp', 10, 'DSC\nPRI', y=Y0 + 1.1, facing='+z')
P.ic(-1.0, 2.99, 0.35, 0.5, 0.06, 'soic', 4, '', y=Y0 + 0.75, facing='+z')
for i in range(6):
    P.smd(-2.45 + i * 0.18, 2.99, 'rc'[i % 2], y=Y0 + 0.42, facing='+z')
for i in range(3):
    P.smd(-0.8 + i * 0.0, 2.99, 'cr'[i % 2], y=Y0 + 1.25 + i * 0.16, facing='+z')
C.decal('PRI CTRL', 0.7, 0.14, (-1.0, Y0 + 1.62, 2.9915), normal='+z', color='#e6efe8', name='silk')

C.part('dsp_sec')
C.add(P.card(8.4, 3.25, 2.2, 1.6), loc=(8.4, Y0, 3.25), name='ctrl_card')
P.ic(8.0, 3.21, 0.7, 0.7, 0.08, 'qfp', 10, 'DSC\nSEC', y=Y0 + 0.95, facing='-z')
P.ic(8.95, 3.21, 0.4, 0.3, 0.06, 'soic', 4, 'EEP', y=Y0 + 1.05, facing='-z')
P.ic(8.95, 3.21, 0.4, 0.3, 0.06, 'soic', 4, '', y=Y0 + 0.55, facing='-z')
for i in range(6):
    P.smd(7.55 + i * 0.18, 3.21, 'cr'[i % 2], y=Y0 + 0.42, facing='-z')
C.decal('SEC CTRL', 0.7, 0.14, (8.95, Y0 + 1.45, 3.2085), normal='-z', color='#e6efe8', name='silk')
P.ic(12.4, -2.1, 0.4, 0.5, 0.1, 'soic', 4, 'CAN')
P.smd_rows(12.4, -1.6, 2, 1, kinds='cr')
log('control')

# ---------------------------------------------------------------- prints, save, render, export
C.finish_decals('dc52')
log('decals')
rig = C.studio()
cams = {
    'hero': C.camera('cam_hero', (-7, 17, 25), (0, 1.4, 0), 38, coll=rig),
    'open': C.camera('cam_open', (-10, 15, 17), (-0.5, 1.4, 0), 38, coll=rig),
    'primary': C.camera('cam_primary', (-12.5, 8.5, 10.5), (-6.5, 1.6, -0.6), 34, coll=rig),
    'secondary': C.camera('cam_secondary', (13.5, 9.5, 11.5), (8.0, 1.4, 0.0), 34, coll=rig),
    'front': C.camera('cam_front', (-27, 6.5, 7.5), (-15, 2.1, 0), 26, coll=rig),
    'rear': C.camera('cam_rear', (25, 8, -9), (14.5, 1.5, 0), 30, coll=rig),
}
bpy.context.scene.camera = cams['hero']
os.makedirs(os.path.join(HERE, 'renders'), exist_ok=True)
os.makedirs(os.path.join(PROJECT, 'models'), exist_ok=True)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, 'dc52.blend'), compress=True)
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
        C.render(cam, os.path.join(HERE, 'renders', 'dc52_%s.jpg' % name), 1600, 900)
        log('render', name)
    for o in cover_objs:
        o.hide_render = False

if 'noexport' not in ARGS:
    size = C.export_clean(os.path.join(PROJECT, 'models', 'dc52.glb'))
    log('glb %.2f MB' % (size / 1e6))
