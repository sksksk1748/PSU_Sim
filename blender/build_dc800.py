"""6 kW 800 V DC -> 52 V DC/DC PSU (index.html MODEL_D, key 'dc800').

Run:  blender -b --factory-startup --python blender/build_dc800.py -- [norender] [noexport] [only=hero,front]
Writes blender/dc800.blend, models/dc800.glb and blender/renders/dc800_*.jpg.
Part ids, positions and sizes follow MODEL_D.build() in index.html, so labels, flow paths and
explode vectors line up. Same chassis as the 4.4 kW unit; the AC front end is replaced by an HV DC inlet
with HVIL pins, fuses on both poles, an insulation monitor, a pre-charge circuit and a split film DC-link.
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
    print('[dc800 %5.1fs]' % (time.time() - T0), *a, flush=True)


C.reset('dc800')
m = P.mats()
C.set_image(m['silk'], os.path.join(HERE, 'textures', 'pcb_dc800.png'))
C.set_image(m['sticker'], os.path.join(HERE, 'textures', 'sticker_dc800.png'))
hv_orange = C.MAT('hv_orange', 0xd8622a, rough=0.42, coat=0.2)
film_case = C.MAT('film_case', 0x2d3948, rough=0.4, coat=0.25)
film_top = C.MAT('film_epoxy', 0xd9dde2, rough=0.6)
alu_gold = C.MAT('alu_gold', 0xc9a03e, metal=1, rough=0.34)
res_blue = C.MAT('res_blue', 0x3b6fb3, rough=0.4, coat=0.3)
res_band = C.MAT('res_band', 0x2a1d14, rough=0.5)


# ---------------------------------------------------------------- local part builders
def hv_inlet(z=-1.75, w=2.6):
    """800 V DC inlet: orange body, flange and keyed socket; +/- power pins, a longer PE pin, two short HVIL pins."""
    mb = C.MB()
    mb.mi = 0
    mb.box(1.5, 1.8, w, (-14.15, 2.0, z))
    for dz in (-0.7, 0.0, 0.7):                       # moulded ribs on the body
        mb.box(1.2, 0.06, 0.08, (-14.1, 2.93, z + dz))
    mb.mi = 1
    mb.box(0.05, 1.35, w - 0.3, (-14.92, 2.0, z))     # socket floor
    mb.box(0.24, 0.18, 0.3, (-15.0, 2.55, z + 1.0))   # keying block
    mb.mi = 2
    for (yy, dz) in ((2.3, 0.7), (2.3, -0.7), (1.6, 0.0)):   # rear tabs
        mb.box(0.14, 0.24, 0.05, (-13.34, yy, z + dz))
    C.add(mb.mesh('hv_inlet_body', [hv_orange, m['plastic_matte'], m['tin']], bevel=0.015, seg=2), name='hv_inlet')
    fl = C.curve_panel('hv_inlet_flange', C.rrect(w + 0.2, 2.0, 0.12, 4, cx=z, cz=2.0), [C.rrect(w - 0.3, 1.35, 0.14, 4, cx=z, cz=2.0)],
                       0.06, bevel=0.012, bres=1, plane='zy', c=(-15.15, 0, 0), mats=[hv_orange])
    C.add(fl, name='hv_inlet_flange')
    sl = C.curve_panel('hv_inlet_socket', C.rrect(w - 0.22, 1.43, 0.16, 4, cx=z, cz=2.0), [C.rrect(w - 0.3, 1.35, 0.14, 4, cx=z, cz=2.0)],
                       0.28, plane='zy', c=(-15.04, 0, 0), mats=[m['plastic_matte']])
    C.add(sl, name='hv_inlet_socket')
    # pins point out of the PSU (-x). Insert order: PE first (longest), then power, HVIL last (shortest)
    mb = C.MB()
    mb.mi = 0
    for dz in (0.7, -0.7):                             # + / - power pins with an insulating collar
        mb.lathe([(0, -0.2), (0.14, -0.2), (0.14, 0.12), (0.12, 0.15), (0, 0.16)], seg=28, axis='-x', c=(-14.9, 2.05, z + dz))
    mb.lathe([(0, -0.26), (0.1, -0.26), (0.1, 0.18), (0.085, 0.21), (0, 0.22)], seg=24, axis='-x', c=(-14.88, 2.5, z))   # PE
    mb.mi = 1
    for dz in (0.7, -0.7):
        mb.lathe([(0.15, 0.0), (0.24, 0.0), (0.24, 0.08), (0.15, 0.08)], seg=28, axis='-x', c=(-14.9, 2.05, z + dz))
    mb.mi = 2
    for dz in (0.25, -0.25):                           # HVIL: short gold pins
        mb.lathe([(0, -0.1), (0.055, -0.1), (0.055, 0.07), (0.04, 0.095), (0, 0.1)], seg=16, axis='-x', c=(-14.9, 1.5, z + dz))
    C.add(mb.mesh('hv_pins', [m['tin'], m['plastic'], m['gold']], angle=40), name='hv_pins')
    C.decal('800V DC  20A', w * 0.6, 0.14, (-15.183, 2.86, z), normal='-x', color='#2a1a10', bold=True, name='print')
    C.decal('+', 0.12, 0.12, (-14.947, 2.36, z + 0.7), normal='-x', color='#c9ced6', name='print')
    C.decal('-', 0.12, 0.12, (-14.947, 2.36, z - 0.7), normal='-x', color='#c9ced6', name='print')
    C.decal('HVIL', 0.3, 0.09, (-14.947, 1.38, z), normal='-x', color='#c9ced6', bold=False, name='print')
    # wires: + (red) and - (black) to the fuse clips, PE (green/yellow) to a chassis stud, HVIL pair to the monitor board
    mb = C.MB()
    P.wire(mb, [(-13.32, 2.3, z + 0.7), (-13.1, 2.55, z + 0.75), (-12.85, 2.2, -0.95), (-12.78, 1.2, -0.95), (-12.74, 0.72, -0.95)], 0.07, 0, samples=40)
    P.wire(mb, [(-13.32, 2.3, z - 0.7), (-13.1, 2.5, z - 0.75), (-12.85, 2.1, -2.55), (-12.78, 1.2, -2.55), (-12.74, 0.72, -2.55)], 0.07, 1, samples=40)
    P.wire(mb, [(-13.32, 1.6, z), (-13.3, 1.2, z), (-13.45, 0.8, z - 0.2), (-13.6, 0.6, z - 0.2)], 0.06, 2, 3, period=2, samples=30)
    for k, dz in enumerate((0.25, -0.25)):
        P.wire(mb, [(-13.32, 1.5, z + dz), (-13.15, 1.45, z + dz), (-13.05, 1.6, -0.3), (-13.0, 1.3, 0.55), (-12.95, Y0 + 0.4, 0.92 + 0.08 * k)],
               0.03, 4 + k, samples=40)
    mb.mi = 6
    mb.cyl(0.075, 0.16, 12, 'x', (-13.62, 0.57, z - 0.2), r2=0.065)
    mb.lathe([(0.06, 0.0), (0.14, 0.0), (0.14, 0.02), (0.06, 0.02)], seg=24, c=(-13.76, 0.5, z - 0.2))
    C.add(mb.mesh('hv_wires', [m['w_red'], m['w_black'], m['w_green'], m['w_yellow'], m['w_blue'], m['white'], m['tin']], angle=40),
          name='hv_wires')
    P.screw((-13.76, 0.52, z - 0.2), 'y', 0.075)


def axial_res(x, z, y, L=0.2, r=0.06):
    """Axial high-voltage resistor lying along x with colour bands and bent leads into the board."""
    def build():
        mb = C.MB()
        mb.mi = 0
        mb.lathe([(0, -L / 2), (r * 0.9, -L / 2), (r, -L / 2 + 0.03), (r, L / 2 - 0.03), (r * 0.9, L / 2), (0, L / 2)], seg=18, axis='x')
        mb.mi = 1
        for k, u in enumerate((-0.3, -0.15, 0.0, 0.3)):
            mb.lathe([(r * 1.01, u * L - 0.012), (r * 1.01, u * L + 0.012)], seg=18, axis='x')
        mb.mi = 2
        for s in (-1, 1):
            mb.tube([(s * L / 2, 0, 0), (s * (L / 2 + 0.06), 0, 0), (s * (L / 2 + 0.08), -0.04, 0), (s * (L / 2 + 0.08), -(y - Y0 - 0.32), 0)],
                    0.012, seg=6, samples=12)
        return mb.mesh('axial_res', [res_blue, res_band, m['tin']], angle=40)
    C.add(C.cached(('axres', L, r, round(y, 3)), build), loc=(x, y, z), name='hv_res')


def film_link(x, z, w=1.3, h=2.5, d=2.4, text='MKP  DC-LINK\n120µF  500V DC'):
    """Box film capacitor for the DC-link: plastic case, epoxy-filled top, four pins."""
    def build():
        mb = C.MB()
        mb.mi = 0
        mb.box(w, h - 0.06, d, (0, (h - 0.06) / 2 + 0.02, 0))
        mb.mi = 1
        mb.box(w - 0.12, 0.05, d - 0.12, (0, h - 0.035, 0))
        mb.mi = 2
        for dx in (-w / 4, w / 4):
            for dz in (-d / 3, d / 3):
                mb.cyl(0.05, 0.12, 10, 'y', (dx, -0.02, dz))
        return mb.mesh('film_link', [film_case, film_top, m['tin']], bevel=0.05, seg=3, angle=40)
    C.add(C.cached(('film_link', w, h, d), build), loc=(x, Y0, z), name='film_link')
    C.decal(text, w * 0.8, 0.42, (x, Y0 + h - 0.006, z), normal='y', color='#2d3948', name='print')


def precharge_res(x, z, L=2.0, w=0.85, h=0.5, text='200 OHM\n100W'):
    """Aluminium-housed (gold anodised) power resistor bolted to the board, terminals at both ends."""
    mb = C.MB()
    mb.mi = 0
    mb.box(w * 0.62, h, L * 0.78, (x, Y0 + h / 2 + 0.04, z))
    for k in range(5):                                  # side fins
        for s in (-1, 1):
            mb.box(w * 0.19, h * 0.86, 0.09, (x + s * w * 0.4, Y0 + h * 0.43 + 0.04, z - L * 0.36 + k * L * 0.18))
    for s in (-1, 1):                                   # mounting feet
        mb.box(w, 0.06, L * 0.1, (x, Y0 + 0.07, z + s * L * 0.44))
    mb.mi = 1
    for s in (-1, 1):
        mb.cyl(0.11, 0.24, 14, 'z', (x, Y0 + 0.3, z + s * (L * 0.39 + 0.1)))
    mb.mi = 2
    for s in (-1, 1):
        mb.box(0.16, 0.34, 0.05, (x, Y0 + 0.17, z + s * (L * 0.39 + 0.24)))
    C.add(mb.mesh('precharge_res', [alu_gold, m['ceramic'], m['tin']], bevel=0.02, seg=2, angle=40), name='precharge_res')
    for s in (-1, 1):
        P.screw((x, Y0 + 0.1, z + s * L * 0.44), 'y', 0.06)
    C.decal(text, w * 0.56, 0.26, (x, Y0 + h + 0.043, z), normal='y', color='#3a2a08', name='print')


# ---------------------------------------------------------------- chassis, board, fan
C.part('housing')
P.housing([(-1.75, 2.6)], led_text=('DC IN', 'ISO', 'DC OK'))
C.part('pcb')
P.pcb_board(slots=[(4.4, -0.45, 0.35)])
C.part('fan')
P.fan(-14.5, 2.15, 1.7)
log('chassis')

# ---------------------------------------------------------------- 800 V DC input
C.part('dc_inlet')
hv_inlet()

C.part('dc_fuse')
for z in (-0.95, -2.55):
    P.fuse(-12.1, z, Y0 + 0.45, L=1.15, r=0.22, text='20A  1000V DC')

C.part('gfd')
mb = C.MB()
mb.prism(C.rrect(2.0, 1.4, 0.1, 3, cx=-12.2, cz=1.55), 0.07, 'xz', c=(0, Y0 + 0.335, 0))
C.add(mb.mesh('gfd_board', [m['pcb_blue']], bevel=0.01, seg=1), name='gfd_board')
mb = C.MB()
for x in (-13.0, -11.4):
    for z in (0.95, 2.15):
        mb.cyl(0.07, 0.3, 12, 'y', (x, Y0 + 0.15, z))
C.add(mb.mesh('gfd_standoffs', [m['tin']], angle=40), name='gfd_standoffs')
for i in range(6):
    axial_res(-12.95 + i * 0.3, 1.05, Y0 + 0.44)
P.ic(-11.65, 1.85, 0.4, 0.4, 0.08, 'soic', 4, 'ADC', y=Y0 + 0.37)
P.ic(-12.3, 1.85, 0.3, 0.25, 0.08, 'soic', 3, 'ISO', y=Y0 + 0.37)
P.smd_rows(-11.9, 1.45, 3, 1, kinds='rcr', y=Y0 + 0.37)
P.dome_led('relayled__B', -12.9, 1.95, Y0 + 0.37, 'relayled_B')
C.decal('IMD', 0.3, 0.13, (-11.6, Y0 + 0.373, 2.1), normal='y', color='#e6ecf5', name='silk')

C.part('emi')
for x in (-10.4, -8.9):
    P.toroid(x, -1.4, Y0 + 1.1, 0.7, 0.3, 'core_emi', ((0.5 * PI, 0.74 * PI), (1.5 * PI, 0.74 * PI)), rw=0.034)
for x in (-10.0, -8.9):
    P.xcap(x, 1.6, text='X  1µF\n1000V DC  MKP')
for x in (-10.2, -9.4):
    P.ycap(x, -3.15, Y0 + 0.7, text='Y1\n1nF')

C.part('precharge')
precharge_res(-7.45, 1.3)
P.heatsink(-7.3, -1.6, 1.8, 2.0, 0.6, 6, name='heatsink_pre')
for z in (-2.0, -1.2):
    P.to247(-7.635, z, 0.7, 'SiC\n1200V', dot='#5aa9ff')
P.dome_led('relayled__A', -7.45, 0.0, Y0, 'relayled_A')
log('dc input')

# ---------------------------------------------------------------- primary
C.part('dclink')
for x in (-5.5, -4.0):
    for z in (-1.9, 0.75):
        film_link(x, z)
mb = C.MB()
mb.mi = 0
mb.box(2.9, 0.06, 0.5, (-4.75, Y0 + 2.55, -0.6))       # laminated busbar between the halves (mid-point)
for x in (-5.5, -4.0):
    for z in (-1.15, -0.05):
        mb.cyl(0.07, 0.08, 12, 'y', (x, Y0 + 2.62, z * 0.0 - 0.6 + (0.18 if z > -0.6 else -0.18)))
mb.mi = 1
mb.box(2.94, 0.012, 0.54, (-4.75, Y0 + 2.52, -0.6))     # insulation sheet
C.add(mb.mesh('link_busbar', [m['copper'], m['kapton']], bevel=0.01, seg=1, angle=40), name='link_busbar')
for dz in (-0.14, 0.14):
    P.ic(-2.95, 2.35 + dz, 0.5, 0.18, 0.1, 'smc', text='R')
log('dc-link')

C.part('llc_sw')
P.heatsink(-1.0, -0.1, 6.9, 3.0, 0.75, 13, name='heatsink_llc')
for i in range(8):
    P.to247(-1.335, -3.07 + i * 0.85, 0.75, 'GaN\n650V', dot='#3ddc84')

C.part('resonant')
for z in (-2.9, 0.3):
    P.ecore(1.8, z, 0.7, 1.1, 0.8, 'round')
for z in (-1.75, 1.45):
    P.filmcap(1.8, z)
log('primary')

# ---------------------------------------------------------------- isolation
C.part('xfmr')
for z in (-1.65, 1.55):
    P.transformer(4.4, z, 1.9, 2.2, 2.6)

C.part('sb')
P.aux_xfmr(4.4, -3.3)
P.to247(3.3, -3.3, 0.6, 'SiC\n1700V', dot='#5aa9ff')
P.ecap(5.4, -3.35, 0.22, 0.6, 'sleeve', '', snap_in=False)

C.part('isolator')
P.ic(4.4, 3.25, 0.4, 0.7, 0.14, 'soic', 6, 'ISO\n5kV')
log('isolation')

# ---------------------------------------------------------------- secondary (same as the 4.4 kW unit)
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
C.decal('R0.15m', 0.5, 0.2, (12.1, Y0 + 0.4155, 0.3), normal='y', color='#3a3a36', name='print')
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
C.add(P.card(-4.75, 3.0, 2.4, 1.8), loc=(-4.75, Y0, 3.0), name='ctrl_card')
P.ic(-5.15, 3.04, 0.7, 0.7, 0.08, 'qfp', 10, 'MCU\nPRI', y=Y0 + 1.1, facing='+z')
P.ic(-4.15, 3.04, 0.35, 0.5, 0.06, 'soic', 4, '', y=Y0 + 0.75, facing='+z')
for i in range(6):
    P.smd(-5.75 + i * 0.18, 3.04, 'rc'[i % 2], y=Y0 + 0.42, facing='+z')
for i in range(3):
    P.smd(-3.85, 3.04, 'cr'[i % 2], y=Y0 + 1.25 + i * 0.16, facing='+z')
C.decal('PRI CTRL', 0.7, 0.14, (-4.1, Y0 + 1.62, 3.0415), normal='+z', color='#e6efe8', name='silk')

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
C.finish_decals('dc800')
log('decals')
rig = C.studio()
cams = {
    'hero': C.camera('cam_hero', (-7, 17, 25), (0, 1.4, 0), 38, coll=rig),
    'open': C.camera('cam_open', (-10, 15, 17), (-0.5, 1.4, 0), 38, coll=rig),
    'primary': C.camera('cam_primary', (-15.5, 8.5, 10.5), (-8.8, 1.6, -0.4), 34, coll=rig),
    'link': C.camera('cam_link', (-5.5, 9.5, 12.5), (-3.0, 1.6, -0.4), 34, coll=rig),
    'front': C.camera('cam_front', (-27, 6.5, 7.5), (-15, 2.1, 0), 26, coll=rig),
    'rear': C.camera('cam_rear', (25, 8, -9), (14.5, 1.5, 0), 30, coll=rig),
}
bpy.context.scene.camera = cams['hero']
os.makedirs(os.path.join(HERE, 'renders'), exist_ok=True)
os.makedirs(os.path.join(PROJECT, 'models'), exist_ok=True)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, 'dc800.blend'), compress=True)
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
        C.render(cam, os.path.join(HERE, 'renders', 'dc800_%s.jpg' % name), 1600, 900)
        log('render', name)
    for o in cover_objs:
        o.hide_render = False

if 'noexport' not in ARGS:
    size = C.export_clean(os.path.join(PROJECT, 'models', 'dc800.glb'))
    log('glb %.2f MB' % (size / 1e6))
