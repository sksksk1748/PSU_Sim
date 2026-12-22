"""3 kW 12 V CRPS with dual AC input + ATS (index.html MODEL_A, key 'crps12').

Run:  blender -b --factory-startup --python blender/build_crps12.py -- [norender] [noexport] [only=hero,open]
Writes blender/crps12.blend, models/crps12.glb and blender/renders/crps12_*.jpg.
Part ids, positions and sizes follow MODEL_A.build() in index.html, so labels, flow paths and
explode vectors keep lining up.
"""
import bpy, sys, os, time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from lib import core as C          # noqa: E402
from lib import parts as P         # noqa: E402
from lib.parts import Y0, PI       # noqa: E402

PROJECT = os.path.dirname(HERE)
ARGS = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
T0 = time.time()
KEY = 'crps12'


def log(*a):
    print('[%s %5.1fs]' % (KEY, time.time() - T0), *a, flush=True)


C.reset(KEY)
m = P.mats()
C.set_image(m['silk'], os.path.join(HERE, 'textures', 'pcb_%s.png' % KEY))
C.set_image(m['sticker'], os.path.join(HERE, 'textures', 'sticker_%s.png' % KEY))

# ---------------------------------------------------------------- chassis, board, fan
C.part('housing')
P.housing([(-0.9, 1.4), (-2.6, 1.4)])
C.part('pcb')
P.pcb_board(slots=[(6.0, -2.35, -1.65), (6.0, 1.25, 2.0)])
C.part('fan')
P.fan(-14.5, 2.15, 1.7)
log('chassis')

# ---------------------------------------------------------------- AC input
C.part('ac_inlet')
for z in (-0.9, -2.6):
    P.inlet(z, 1.4)
    P.ac_wires(z, dx=0.2)

C.part('ats')
mb = C.MB()
mb.prism(C.rrect(2.2, 3.6, 0.1, 3, cx=-12.0, cz=-1.75), 0.08, 'xz', c=(0, Y0 + 0.04, 0))
C.add(mb.mesh('ats_board', [m['pcb_blue']], bevel=0.01, seg=1), name='ats_board')
for z, k in ((-0.9, 'A'), (-2.6, 'B')):
    P.relay(-12.2, z, 1.1, 1.5, 1.3, 'K%s\n12VDC  30A' % ('1' if k == 'A' else '2'), yb=Y0 + 0.08)
    P.dome_led('relayled__' + k, -11.52, z + 0.42, Y0 + 0.08, 'relayled_' + k)
P.ic(-11.35, -1.75, 0.5, 0.5, 0.1, 'qfn', 6, 'MCU', y=Y0 + 0.08)
for z in (-0.9, -2.6):
    P.ic(-11.35, z, 0.26, 0.3, 0.08, 'sot', y=Y0 + 0.08)
    P.smd_rows(-11.35, z + (0.32 if z > -1.75 else -0.32), 2, 1, kinds='rc', y=Y0 + 0.08)
P.smd_rows(-11.4, -1.25, 3, 1, kinds='crr', y=Y0 + 0.08)
P.smd_rows(-11.4, -2.25, 3, 1, kinds='rcc', y=Y0 + 0.08)
C.decal('ATS', 0.36, 0.16, (-11.3, Y0 + 0.083, -3.3), normal='y', color='#e6ecf5', name='silk')

C.part('fuse')
P.fuse(-10.2, -3.0, Y0 + 0.45, text='T20A  300V')

C.part('emi')
for x in (-8.9, -7.5):
    P.toroid(x, -1.4, Y0 + 1.1, 0.7, 0.3, 'core_emi', ((0.5 * PI, 0.74 * PI), (1.5 * PI, 0.74 * PI)), rw=0.034)
for x, z in ((-10.0, 1.3), (-8.2, 1.5)):
    P.xcap(x, z)
for x in (-8.4, -7.5):
    P.ycap(x, -3.15, Y0 + 0.7)

C.part('inrush')
P.ntc(-6.6, 0.6, Y0 + 0.85)
P.relay(-6.6, -1.6, 0.9, 1.1, 1.0, 'K3\n12VDC', color='relay_dark')
log('ac input')

# ---------------------------------------------------------------- primary
C.part('bridge')
P.heatsink(-5.3, -1.8, 3.0, 2.8, 0.7, 7, name='heatsink_bridge')
P.gbj(-5.585, -1.8, Y0 + 0.55)

C.part('pfc_l')
for z in (-2.25, 0.85):
    P.toroid(-3.5, z, Y0 + 1.4, 0.9, 0.42, 'core_pfc_y', ((PI, 1.72 * PI),), rw=0.058)

C.part('pfc_sw')
P.heatsink(-1.6, -0.6, 5.8, 3.0, 0.9, 12, name='heatsink_pfc')
for i, z in enumerate((-2.7, -1.3, 0.1, 1.5)):
    P.to247(-1.935, z, 1.2, 'MOS\n650V' if i < 2 else 'SiC\nSBD')

C.part('bulk')
for z in (-2.45, -0.25):
    P.ecap(0.9, z, 1.0, 3.25, 'sleeve', '450V\n680µF\n105°C')

C.part('llc_sw')
P.heatsink(3.2, -0.7, 5.4, 3.0, 0.8, 11, name='heatsink_llc')
for z in (-2.75, -1.45, -0.15, 1.15):
    P.to247(2.865, z, 1.1, 'SJ\n650V')

C.part('resonant')
P.ecore(4.6, -2.2, 0.8, 1.2, 1.0, 'round')
for z in (1.0, 1.8):
    P.filmcap(4.6, z)
log('primary')

# ---------------------------------------------------------------- isolation
C.part('xfmr')
P.transformer(6.0, -0.2, 2.2, 2.6, 2.75)

C.part('sb')
P.aux_xfmr(6.0, -3.0)
P.ic(5.0, -3.1, 0.55, 0.6, 0.2, 'soic', 4, 'FLY')
P.ecap(7.0, -3.1, 0.25, 0.7, 'sleeve', '', snap_in=False)

C.part('isolator')
P.ic(6.0, 2.5, 0.42, 0.95, 0.14, 'soic', 8, 'ISO\n5kV')
P.ic(6.0, 3.2, 0.38, 0.48, 0.2, 'soic', 4, 'DC/DC')
log('isolation')

# ---------------------------------------------------------------- secondary
C.part('sr')
for x in (8.0, 8.8):
    P.sr_board(x, -0.2, 'SR-%s' % ('A' if x < 8.4 else 'B'), h=2.4, d=3.2, zs=(-1.15, -0.35, 0.45, 1.25), ys=(0.75, 1.55))

C.part('outcap')
P.ecore(10.0, -2.3, 1.0, 1.3, 1.2, 'edgewise', 6)
for x in (9.9, 10.6, 11.3):
    for z in (-0.9, -0.2, 0.5, 1.2, 1.9, 2.6):
        P.polycap(x, z, 0.28, 0.8)

C.part('shunt')
P.shunt(12.3, 0.3, 'R0.1m')
P.ic(12.3, -0.75, 0.35, 0.3, 0.08, 'soic', 4, 'CSA')

C.part('oring')
for z in (-1.8, -0.6, 0.6, 1.8):
    P.d2pak(13.4, z, 'ORING')
P.ic(13.4, -2.8, 0.4, 0.4, 0.08, 'qfn', 5, 'HSC')
P.smd_rows(12.95, -2.8, 1, 3, kinds='rcr')

C.part('connector')
P.card_edge()
log('secondary')

# ---------------------------------------------------------------- control cards
C.part('dsp_pri')
C.add(P.card(0.9, 2.65, 2.4, 1.8), loc=(0.9, Y0, 2.65), name='ctrl_card')
P.ic(0.5, 2.69, 0.7, 0.7, 0.08, 'qfp', 10, 'DSC\nPRI', y=Y0 + 1.1, facing='+z')
P.ic(1.5, 2.69, 0.35, 0.5, 0.06, 'soic', 4, '', y=Y0 + 0.75, facing='+z')
for i in range(6):
    P.smd(0.05 + i * 0.18, 2.69, 'rc'[i % 2], y=Y0 + 0.42, facing='+z')
for i in range(3):
    P.smd(1.7, 2.69, 'cr'[i % 2], y=Y0 + 1.25 + i * 0.16, facing='+z')
C.decal('PRI CTRL', 0.7, 0.14, (1.5, Y0 + 1.62, 2.6915), normal='+z', color='#e6efe8', name='silk')

C.part('dsp_sec')
C.add(P.card(11.0, -3.25, 2.2, 1.6), loc=(11.0, Y0, -3.25), name='ctrl_card')
P.ic(10.6, -3.21, 0.7, 0.7, 0.08, 'qfp', 10, 'DSC\nSEC', y=Y0 + 0.95, facing='+z')
P.ic(11.55, -3.21, 0.4, 0.3, 0.06, 'soic', 4, 'EEP', y=Y0 + 1.05, facing='+z')
P.ic(11.55, -3.21, 0.4, 0.3, 0.06, 'soic', 4, '', y=Y0 + 0.55, facing='+z')
for i in range(6):
    P.smd(10.15 + i * 0.18, -3.21, 'cr'[i % 2], y=Y0 + 0.42, facing='+z')
C.decal('SEC CTRL', 0.7, 0.14, (11.55, Y0 + 1.45, -3.2085), normal='+z', color='#e6efe8', name='silk')
log('control')

# Communication interface between the gold fingers and the secondary DSP. The same board is sold as a
# PMBus model and a CAN bus model; both builds sit here under var__pmbus / var__can and the page shows one.
C.part('comm')
with C.under(C.sub('var__can')):
    P.ic(12.6, -2.2, 0.4, 0.5, 0.1, 'soic', 4, 'CAN')                       # transceiver: TXD / RXD <-> CANH / CANL
    P.smd(12.6, -2.52, 'c')                                                  # its decoupling cap
    P.ic(12.6, -1.65, 0.32, 0.26, 0.2, 'soic', 2, 'CMC', key='can_cmc')      # common-mode choke on CANH / CANL
    P.ic(12.6, -1.33, 0.16, 0.2, 0.07, 'sot', 1, '', key='can_tvs')          # TVS diode pair on CANH / CANL
    for x, k in ((12.4, 'r'), (12.6, 'r'), (12.8, 'c')):                    # split termination: 2 x 60 ohm + cap
        P.smd(x, -1.1, k)
    C.decal('CAN I/F   RT 120Ω', 0.66, 0.09, (12.6, Y0 + 0.002, -2.78), normal='y', color='#e6efe8', name='silk')
with C.under(C.sub('var__pmbus')):
    P.ic(12.6, -2.2, 0.22, 0.28, 0.07, 'sot', 1, '', key='pm_esd')           # ESD TVS array on SDA / SCL / SMBAlert#
    for z, k in ((-1.75, 'r'), (-1.45, 'r'), (-1.15, 'c')):                 # SDA / SCL series R, A0 / A1 filter R + C
        for x in (12.5, 12.7):
            P.smd(x, z, k)
    C.decal('PMBus I/F', 0.46, 0.09, (12.6, Y0 + 0.002, -2.78), normal='y', color='#e6efe8', name='silk')
log('comm')

# ---------------------------------------------------------------- prints, save, render, export
C.finish_decals(KEY)
log('decals')
rig = C.studio()
cams = {
    'hero': C.camera('cam_hero', (-7, 17, 25), (0, 1.4, 0), 38, coll=rig),
    'open': C.camera('cam_open', (-10, 15, 17), (-0.5, 1.4, 0), 38, coll=rig),
    'primary': C.camera('cam_primary', (-11.5, 8.5, 10.5), (-4.5, 1.6, -0.6), 34, coll=rig),
    'secondary': C.camera('cam_secondary', (15.0, 9.5, 11.5), (9.5, 1.4, 0.0), 34, coll=rig),
    'front': C.camera('cam_front', (-27, 6.5, 7.5), (-15, 2.1, 0), 26, coll=rig),
    'rear': C.camera('cam_rear', (25, 8, -9), (14.5, 1.0, 0), 30, coll=rig),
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
    pm_objs = [o for o in bpy.data.objects['var__pmbus'].children_recursive]   # renders show the CAN build
    for o in pm_objs:
        o.hide_render = True
    which = [a.split('=')[1] for a in ARGS if a.startswith('only=')]
    for name, cam in cams.items():
        if which and name not in which[0].split(','):
            continue
        hide = name not in ('hero', 'front')
        for o in cover_objs:
            o.hide_render = hide
        C.render(cam, os.path.join(HERE, 'renders', '%s_%s.jpg' % (KEY, name)), 1600, 900)
        log('render', name)
    for o in cover_objs + pm_objs:
        o.hide_render = False

if 'noexport' not in ARGS:
    size = C.export_clean(os.path.join(PROJECT, 'models', KEY + '.glb'))
    log('glb %.2f MB' % (size / 1e6))
