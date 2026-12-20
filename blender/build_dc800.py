"""30 kW 800 V DC -> 50 V DC/DC PSU (index.html MODEL_D, key 'dc800').

Run:  blender -b --factory-startup --python blender/build_dc800.py -- [norender] [noexport] [only=hero,rear]
Writes blender/dc800.blend, models/dc800.glb and blender/renders/dc800_*.jpg.
Part ids, positions and sizes follow MODEL_D.build() in index.html, so labels, flow paths and
explode vectors line up. Monopolar 800 V in, 50 V / 600 A out, laid out after the OCP 18 kW PSU spec:
one rear blind-mate connector carries HV+ / HV- / PE, the 50 V blades and the signal pins; the front has
only two fans, a blue and an amber LED and the handle. 800 V runs along the side wall to the front end
(fuses on both lines at the connector, EMI, inrush resistors + bypass relay, 1.7 mF electrolytic DC-link),
then three interleaved LLC stages on 1200 V SiC, three transformers and SR cards, and back out to the rear.
Teaching model: the layout and values are illustrative, not a real product.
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
hv_orange = C.MAT('hv_orange', 0xd9652b, rough=0.42, coat=0.2)
w_hv_pos = C.MAT('wire_hv_orange', 0xd9652b, rough=0.5, coat=0.3)
w_hv_neg = C.MAT('wire_hv_brown', 0x7a2e12, rough=0.5, coat=0.3)
alu_gold = C.MAT('alu_gold', 0xc9a03e, metal=1, rough=0.34)


# ---------------------------------------------------------------- local part builders
def module_body(name, zc, wz):
    """Black blind-mate connector body behind the board end (x 14.4..15.5), ribbed top, ears screwed to the board."""
    mb = C.MB()
    mb.mi = 0
    mb.box(1.1, 2.3, wz, (14.95, 0.35 + 1.15, zc))
    for k in range(1, 5):
        mb.box(0.9, 0.05, 0.06, (14.95, 2.675, zc - wz / 2 + k * wz / 5))
    for s in (-1, 1):
        mb.box(0.5, 0.08, 0.4, (14.2, Y0 + 0.04, zc + s * (wz / 2 - 0.3)))
    C.add(mb.mesh(name, [m['plastic']], bevel=0.02, seg=2, angle=40), name=name)
    for s in (-1, 1):
        P.screw((14.12, Y0 + 0.085, zc + s * (wz / 2 - 0.3)), 'y', 0.07)


def blade(mb, x0, x1, y0, y1, z, t, r=0.1):
    """Flat connector blade lying in the x-y plane (thickness t along z) with a rounded tip at x1."""
    poly = [(x0, y0), (x1 - r, y0)] + [(x1 - r + r * math.cos(a), y0 + r + r * math.sin(a)) for a in [-PI / 2 + PI / 2 * k / 4 for k in range(1, 5)]] + \
           [(x1 - r + r * math.cos(a), y1 - r + r * math.sin(a)) for a in [PI / 2 * k / 4 for k in range(5)]] + [(x0, y1)]
    mb.prism(poly, t, 'xy', c=(0, 0, z))


def precharge_res(x, z, L=1.8, w=0.68, h=0.5, text='13R5\n150W'):
    """Aluminium-housed (gold anodised) power resistor bolted to the board, length along z, terminals at both ends."""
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


def busbar(z, path, t=0.3, wz=0.7, r=0.22, name='busbar'):
    """Bent copper bar: rectangular section (t thick, wz wide along z) swept along a polyline in the x-y plane."""
    mb = C.MB()
    pts = P.round_poly([(px, py, z) for (px, py) in path], r, 6)
    mb.sweep(pts, [(-t / 2, -wz / 2), (t / 2, -wz / 2), (t / 2, wz / 2), (-t / 2, wz / 2)], up=(0, 0, 1))
    C.add(mb.mesh(name, [m['copper']], bevel=0.015, seg=2, angle=40), name=name)


# ---------------------------------------------------------------- chassis, board, fans
C.part('housing')
P.housing([], led_z=(-0.3, 0.3), led_text=('', ''), fans=((-1.85, 2.9), (1.35, 2.9)), led_y=3.95, handle_z=3.3, handle_mat='latch')
C.part('pcb')
P.pcb_board(slots=[(3.0, -1.3, -1.0), (3.0, 1.0, 1.3)], mounts=(-13.6, -3.4, 13.8))
C.part('fan')
for fz, rotor in ((-1.85, 'fanblades'), (1.35, 'fanblades_2')):
    P.fan(-14.5, 2.15, fz, hub_text='12V DC\n2.5A', cable=False, scale=2.9 / 3.4, rotor=rotor)
log('chassis')

# ---------------------------------------------------------------- rear connector, 800 V side
C.part('dc_inlet')
module_body('hv_module', -2.45, 2.2)
C.add(C.curve_panel('hv_shroud', C.rrect(1.5, 1.6, 0.14, 4, cx=-2.75, cz=1.5), [C.rrect(1.3, 1.4, 0.08, 4, cx=-2.75, cz=1.5)],
                    0.9, bevel=0.015, bres=1, plane='zy', c=(15.95, 0, 0), mats=[hv_orange]), name='hv_shroud')
mb = C.MB()
mb.mi = 0
mb.box(0.06, 1.36, 1.26, (15.53, 1.5, -2.75))            # moulded insert at the bottom of the shroud
mb.box(0.36, 0.8, 0.4, (15.68, 1.5, -1.7))               # guide around the PE blade
mb.mi = 1
for z in (-3.05, -2.45):                                 # HV+ / HV- blades, set back from the shroud lip (touch-safe)
    blade(mb, 15.45, 16.2, 1.05, 1.95, z, 0.1)
mb.mi = 2
blade(mb, 15.4, 16.9, 1.2, 1.8, -1.7, 0.12, r=0.12)      # PE: the longest blade, first to make, last to break
C.add(mb.mesh('hv_blades', [m['plastic_matte'], m['copper'], m['tin']], bevel=0.01, seg=1, angle=40), name='hv_blades')
C.decal('800V DC', 0.7, 0.16, (15.95, 2.303, -2.75), normal='y', color='#2a1a10', bold=True, name='print')
C.decal('HV+  HV-  PE', 1.4, 0.13, (14.95, 2.653, -2.45), normal='y', color='#d0d4da', bold=False, name='print')
# HV+ (orange) and HV- (brown) from the connector tails to the fuse clips, PE (green/yellow) to a chassis stud
mb = C.MB()
for z0, z1, mi in ((-2.85, -3.05, 0), (-2.5, -2.3, 1)):
    P.wire(mb, [(14.4, 1.5, z0), (13.95, 1.42, (z0 + z1) / 2), (13.5, 1.15, z1), (13.15, 0.95, z1), (13.05, 0.82, z1)], 0.075, mi, samples=40)
P.wire(mb, [(14.4, 1.4, -1.7), (14.1, 1.1, -1.7), (13.95, 0.8, -1.75), (13.9, 0.7, -1.75)], 0.06, 2, 3, period=2, samples=30)
mb.mi = 4
for z in (-3.05, -2.3):                                  # crimp lugs on the fuse clips
    mb.box(0.22, 0.1, 0.24, (12.98, 0.82, z))
mb.cyl(0.075, 0.18, 12, 'y', (13.9, 0.6, -1.75), r2=0.065)
mb.lathe([(0.06, 0.0), (0.15, 0.0), (0.15, 0.02), (0.06, 0.02)], seg=24, c=(13.9, Y0 + 0.01, -1.75))
C.add(mb.mesh('hv_tails', [w_hv_pos, w_hv_neg, m['w_green'], m['w_yellow'], m['tin']], angle=40), name='hv_tails')
P.screw((13.9, Y0 + 0.03, -1.75), 'y', 0.08)

C.part('dc_fuse')
for z in (-3.05, -2.3):
    P.fuse(12.4, z, Y0 + 0.45, L=1.15, r=0.22, text='50A  1000V DC')

# ---------------------------------------------------------------- 800 V cable along the side wall to the front
C.part('hv_cable')
mb = C.MB()
mb.mi = 0
mb.tube([(11.8, 0.95, -3.05), (11.2, 1.7, -3.3), (10.6, 3.6, -3.42), (9.6, 3.9, -3.42), (-11.3, 3.9, -3.42), (-12.4, 3.55, -3.42),
         (-13.05, 2.3, -3.3), (-13.4, 1.15, -2.55), (-13.45, 0.9, -2.55)], 0.1, seg=14, samples=220)
mb.mi = 1
mb.tube([(11.8, 0.95, -2.3), (11.0, 1.8, -2.9), (10.4, 3.6, -3.16), (9.4, 3.9, -3.16), (-11.1, 3.9, -3.16), (-12.2, 3.5, -3.16),
         (-12.8, 2.3, -2.9), (-13.4, 1.15, -1.95), (-13.45, 0.9, -1.95)], 0.1, seg=14, samples=220)
C.add(mb.mesh('hv_cable', [w_hv_pos, w_hv_neg], angle=50), name='hv_cable')
for x in (7.5, 3.5, -0.5, -4.5, -8.5):                   # cable saddles on wall brackets
    C.add(C.curve_panel('cable_saddle', C.rrect(0.72, 0.42, 0.08, 3, cx=-3.28, cz=3.9),
                        [C.circle(0.104, 20, -3.42, 3.9), C.circle(0.104, 20, -3.16, 3.9)], 0.3, bevel=0.012, bres=1,
                        plane='zy', c=(x, 0, 0), mats=[m['plastic']]), name='cable_saddle')
    mb = C.MB()
    mb.box(0.28, 3.75, 0.05, (x, 0.3 + 3.75 / 2, -3.665))
    mb.box(0.28, 0.05, 0.12, (x, 4.1, -3.62))
    C.add(mb.mesh('cable_bracket', [m['steel']], bevel=0.008, seg=1), name='cable_bracket')
mb = C.MB()                                              # screw terminal block at the front end
mb.mi = 0
mb.box(0.42, 0.42, 1.0, (-13.45, Y0 + 0.21, -2.25))
mb.box(0.06, 0.3, 0.06, (-13.45, Y0 + 0.57, -2.25))
mb.mi = 1
for z in (-2.55, -1.95):
    mb.cyl(0.09, 0.03, 16, 'y', (-13.45, Y0 + 0.43, z))
C.add(mb.mesh('hv_terminal', [hv_orange, m['screw']], bevel=0.02, seg=1, angle=40), name='hv_terminal')
log('800 V input')

# ---------------------------------------------------------------- front end: EMI, inrush, bias
C.part('emi')
for x in (-12.7, -11.2):
    P.toroid(x, -2.2, Y0 + 1.0, 0.62, 0.27, 'core_emi', ((0.5 * PI, 0.74 * PI), (1.5 * PI, 0.74 * PI)), rw=0.034)
    P.xcap(x, -0.4, text='X  2µF\n1000V DC  MKP')
for x in (-10.3, -9.6):
    P.ycap(x, -3.35, Y0 + 0.62, text='Y1\n1nF')

C.part('precharge')
for x in (-10.05, -9.15):
    precharge_res(x, -1.9)
P.relay(-8.2, -0.4, 1.1, 1.3, 1.4, 'HV RELAY\n1000VDC  50A')
P.dome_led('relayled__A', -8.2, 0.55, Y0, 'relayled_A')
P.smd_rows(-8.2, 0.95, 3, 1, kinds='rcr')

C.part('sb')
P.aux_xfmr(-12.6, 2.3)
P.to247(-11.6, 2.9, 0.6, 'SiC\n1700V', dot='#5aa9ff')
P.ecap(-11.4, 1.5, 0.22, 0.6, 'sleeve', '', snap_in=False)
P.smd_rows(-12.0, 1.45, 2, 2, kinds='rc')

C.part('dsp_pri')
C.add(P.card(-9.2, 3.05, 2.4, 1.8), loc=(-9.2, Y0, 3.05), name='ctrl_card')
P.ic(-9.6, 3.01, 0.7, 0.7, 0.08, 'qfp', 10, 'MCU\nPRI', y=Y0 + 1.1, facing='-z')
P.ic(-8.6, 3.01, 0.35, 0.5, 0.06, 'soic', 4, '', y=Y0 + 0.75, facing='-z')
for i in range(6):
    P.smd(-10.2 + i * 0.18, 3.01, 'rc'[i % 2], y=Y0 + 0.42, facing='-z')
for i in range(3):
    P.smd(-8.3, 3.01, 'cr'[i % 2], y=Y0 + 1.25 + i * 0.16, facing='-z')
C.decal('PRI CTRL', 0.7, 0.14, (-8.55, Y0 + 1.62, 3.0085), normal='-z', color='#e6efe8', name='silk')
log('front end')

# ---------------------------------------------------------------- DC-link and LLC
C.part('dclink')
for x in (-6.3, -4.5):
    for z in (-2.8, -1.4, 0.0, 1.4, 2.8):
        P.ecap(x, z, 0.66, 2.75, 'sleeve', '500V\n680µF', snap_in=True)
for z in (-2.1, -0.7, 0.7, 2.1):                         # balancing resistors between the two series halves
    P.ic(-5.4, z, 0.3, 0.4, 0.1, 'smc', text='')
P.dome_led('relayled__B', -7.55, 3.35, Y0, 'relayled_B')

C.part('llc_sw')
for xs in (-2.4, -0.75):
    P.heatsink(xs, 0.0, 6.9, 2.6, 0.85, 14, name='heatsink_llc')
    for z in (-2.75, -1.85, -0.45, 0.45, 1.85, 2.75):
        P.to247(xs - 0.335, z, 0.75, 'SiC\n1200V', dot='#5aa9ff')

C.part('resonant')
for zc in (-2.3, 0.0, 2.3):
    P.ecore(1.0, zc - 0.45, 0.8, 1.1, 0.85, 'round')
    P.filmcap(1.0, zc + 0.55, w=0.55, h=0.9, d=0.7, text='MKP\n100nF\n1.2kV')
log('primary')

# ---------------------------------------------------------------- isolation
C.part('xfmr')
for zc in (-2.3, 0.0, 2.3):
    P.transformer(3.0, zc, 1.7, 1.95, 2.5)

C.part('isolator')
P.ic(3.0, 3.48, 0.6, 0.26, 0.12, 'soic', 5, 'ISO 5kV', lead_axis='z')
log('isolation')

# ---------------------------------------------------------------- secondary
C.part('sr')
for zc, lbl in ((-2.3, 'SR-A'), (0.0, 'SR-B'), (2.3, 'SR-C')):
    P.sr_board(5.3, zc, lbl, h=2.2, d=2.0, zs=(-0.6, 0.0, 0.6))
mb = C.MB()                                              # laminated output bus collecting the three SR cards
mb.mi = 0
for x in (5.86, 6.0):
    mb.box(0.08, 1.0, 6.8, (x, Y0 + 1.9, 0))
for zc in (-2.3, 0.0, 2.3):
    mb.box(0.45, 0.06, 0.5, (5.6, Y0 + 2.29, zc))
mb.mi = 1
mb.box(0.04, 1.06, 6.86, (5.93, Y0 + 1.9, 0))
C.add(mb.mesh('laminated_bus', [m['copper'], m['kapton']], bevel=0.008, seg=1, angle=40), name='laminated_bus')
for zc in (-2.3, 0.0, 2.3):
    P.screw((6.045, Y0 + 2.1, zc), '+x', 0.08)

C.part('outcap')
for x in (6.8, 7.6):
    for i in range(8):
        P.ecap(x, -3.0 + i * 0.857, 0.36, 1.3, 'sleeve_gray', '63V\n470µF', snap_in=False, stripe='#c4c9d0')
for i in range(8):
    P.polycap(8.4, -3.0 + i * 0.857, 0.26, 0.75)
for z, nm in ((2.55, 'busbar_v1'), (1.25, 'busbar_rtn')):  # 600 A busbars over the output caps to the rear
    busbar(z, [(6.2, 1.45), (6.2, 2.675), (10.45, 2.675), (10.45, 0.85)], name=nm)
    mb = C.MB()
    mb.box(0.6, 0.06, 0.7, (10.62, Y0 + 0.03, z))
    C.add(mb.mesh('busbar_foot', [m['copper']], bevel=0.01, seg=1), name='busbar_foot')
    P.screw((10.75, Y0 + 0.07, z), 'y', 0.1)
C.decal('+50V', 0.5, 0.16, (8.35, 2.828, 2.55), normal='y', color='#3a2412', bold=True, name='print')
C.decal('RTN', 0.4, 0.16, (8.35, 2.828, 1.25), normal='y', color='#3a2412', bold=True, name='print')

C.part('shunt')
mb = C.MB()
mb.mi = 0
for x in (10.95, 11.85):
    mb.box(0.32, 0.04, 0.7, (x, Y0 + 0.02, 1.25))
mb.box(2.3, 0.12, 0.7, (13.2, Y0 + 0.06, 1.25))          # RTN plate to the rear connector
mb.mi = 1
path = P.round_poly([(10.8, Y0 + 0.075, 1.25), (11.0, Y0 + 0.075, 1.25), (11.0, Y0 + 0.38, 1.25), (11.8, Y0 + 0.38, 1.25),
                     (11.8, Y0 + 0.075, 1.25), (12.0, Y0 + 0.075, 1.25)], 0.07, 6)
mb.sweep(path, [(-0.035, -0.3), (0.035, -0.3), (0.035, 0.3), (-0.035, 0.3)], up=(0, 0, 1))
C.add(mb.mesh('shunt', [m['copper'], m['manganin']], bevel=0.008, seg=2, angle=40), name='shunt')
C.decal('R0.025m', 0.6, 0.2, (11.4, Y0 + 0.4155, 1.25), normal='y', color='#3a3a36', name='print')
P.ic(11.4, 0.45, 0.35, 0.3, 0.08, 'soic', 4, 'CSA')

C.part('oring')
for x in (11.2, 11.75, 12.3, 12.85):
    for z in (2.0, 2.5, 3.0, 3.45):
        P.ic(x, z, 0.45, 0.38, 0.12, 'qfn', 4, 'OR')
mb = C.MB()
mb.box(0.9, 0.12, 1.6, (13.75, Y0 + 0.06, 2.7))          # +50 V plate to the rear connector
C.add(mb.mesh('oring_plate', [m['copper']], bevel=0.01, seg=1), name='oring_plate')
P.ic(12.1, 0.25, 0.4, 0.4, 0.1, 'qfn', 5, 'HSC')
P.ic(13.0, 0.25, 0.4, 0.5, 0.3, 'smc', text='TVS')
P.smd_rows(12.55, 0.7, 3, 1, kinds='rcr')

# ---------------------------------------------------------------- rear connector, 50 V and signal side
C.part('connector')
module_body('lv_module', 1.05, 4.6)
mb = C.MB()
mb.mi = 0
for z in (3.15, 2.85, 2.55, 2.25, 1.6, 1.3, 1.0, 0.7):   # 4 blades +50 V, 4 blades RTN
    blade(mb, 15.45, 16.45, 0.8, 2.2, z, 0.1)
mb.mi = 1
for c in range(4):                                       # 24 signal pins; one short pin (PSKILL) breaks first
    for r in range(6):
        short = c == 3 and r == 5
        x1 = 15.8 if short else 16.1
        mb.box(x1 - 15.5, 0.05, 0.05, ((15.5 + x1) / 2, 0.95 + r * 0.24, -1.05 + c * 0.28))
mb.mi = 2
mb.box(0.9, 1.5, 0.12, (15.95, 1.5, 1.925))             # rib between +50 V and RTN
C.add(mb.mesh('lv_contacts', [m['copper'], m['gold'], m['plastic']], bevel=0.008, seg=1, angle=40), name='lv_contacts')
C.add(C.curve_panel('pin_shroud', C.rrect(1.2, 1.55, 0.08, 3, cx=-0.63, cz=1.55), [C.rrect(1.06, 1.41, 0.05, 3, cx=-0.63, cz=1.55)],
                    0.5, bevel=0.01, bres=1, plane='zy', c=(15.75, 0, 0), mats=[m['plastic']]), name='pin_shroud')
C.decal('+50V', 0.6, 0.14, (14.95, 2.653, 2.7), normal='y', color='#d0d4da', bold=True, name='print')
C.decal('RTN', 0.5, 0.14, (14.95, 2.653, 1.15), normal='y', color='#d0d4da', bold=True, name='print')
C.decal('SIGNAL', 0.6, 0.14, (14.95, 2.653, -0.63), normal='y', color='#d0d4da', bold=False, name='print')
log('secondary')

C.part('dsp_sec')
C.add(P.card(10.2, -0.9, 2.6, 1.6), loc=(10.2, Y0, -0.9), name='ctrl_card')
P.ic(10.2, -0.94, 0.7, 0.7, 0.08, 'qfp', 10, 'DSC\nSEC', y=Y0 + 0.95, facing='-z')
P.ic(11.1, -0.94, 0.4, 0.3, 0.06, 'soic', 4, 'EEP', y=Y0 + 1.05, facing='-z')
P.ic(11.1, -0.94, 0.4, 0.3, 0.06, 'soic', 4, '', y=Y0 + 0.55, facing='-z')
for i in range(6):
    P.smd(9.2 + i * 0.18, -0.94, 'cr'[i % 2], y=Y0 + 0.42, facing='-z')
C.decal('SEC CTRL', 0.7, 0.14, (9.45, Y0 + 1.42, -0.9415), normal='-z', color='#e6efe8', name='silk')
P.ic(13.6, -0.75, 0.4, 0.5, 0.1, 'soic', 4, 'XCVR')
P.smd_rows(13.1, -0.75, 1, 3, kinds='cr')
log('control')

# ---------------------------------------------------------------- prints, save, render, export
C.finish_decals('dc800')
log('decals')
rig = C.studio()
cams = {
    'hero': C.camera('cam_hero', (-7, 17, 25), (0, 1.4, 0), 38, coll=rig),
    'open': C.camera('cam_open', (-10, 15, 17), (-0.5, 1.4, 0), 38, coll=rig),
    'front_end': C.camera('cam_front_end', (-16.5, 9.0, 9.5), (-10.0, 1.6, -0.8), 34, coll=rig),
    'power': C.camera('cam_power', (-2.5, 10.5, 12.5), (1.5, 1.6, 0), 34, coll=rig),
    'output': C.camera('cam_output', (6.0, 9.5, 11.0), (10.0, 1.5, 0.8), 34, coll=rig),
    'front': C.camera('cam_front', (-27, 6.5, 7.5), (-15, 2.1, 0), 26, coll=rig),
    'rear': C.camera('cam_rear', (26, 8, -9), (15.2, 1.5, -0.6), 30, coll=rig),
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
