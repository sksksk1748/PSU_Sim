"""52 V rack (index.html MODEL_R): power shelf, BBU shelf, rear vertical busbar, 14 compute trays.

Run:  blender -b --factory-startup --python blender/build_rack.py -- [norender] [noexport] [only=hero,rear]
Writes blender/rack.blend, models/rack.glb and blender/renders/rack_*.jpg.
Positions follow MODEL_R in index.html: 1 unit is about 8 cm, the front of the rack faces +z and the
busbar runs up the rear centre (z about -6.65). Node names the web app looks for:
  part__<id>                     clickable parts: frame srv ibc clips busbar acin psu psc bbu feeds tor rmc blank pe
  cover                          side panels, top and rear door (inside part__frame), faded out when opened
  grp__psu_<i>, grp__bbu_<i>     slide-out modules, pulled out by the rack power simulation
  rled__psu_<i>, rled__bbu_<i>, rled__srv_<i>   status LEDs, coloured at runtime
Everything inside a slide-out module and every LED has its own mesh data: shared data is exported as one
GPU-instanced mesh, which could not slide or light up on its own.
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
KEY = 'rack'
TAU = 2 * PI


def log(*a):
    print('[%s %5.1fs]' % (KEY, time.time() - T0), *a, flush=True)


def SX(i):            # PSU / BBU slot centre
    return -2.86 + 0.98 * i


def TY(i):            # bottom of compute tray i
    return 1.3 + i * 1.2 if i < 7 else 12.1 + (i - 7) * 1.2


BBU_Y, PSU_Y = 9.7, 10.9

C.reset(KEY)
m = P.mats()
X = dict(
    frame=C.MAT('rack_paint', 0x23262b, metal=0.35, rough=0.48),
    panel=C.MAT('rack_panel', 0x2c3038, metal=0.35, rough=0.42, coat=0.15),
    rail=C.MAT('rail_zinc', 0xaab1b9, metal=1, rough=0.36),
    sheet=C.MAT('sheet_galv', 0x9aa1aa, metal=1, rough=0.33),
    sheet_dark=C.MAT('sheet_dark', 0x3a3f46, metal=0.6, rough=0.42),
    bezel=C.MAT('bezel_black', 0x1b1e23, metal=0.2, rough=0.45),
    face=C.MAT('module_face', 0x2a2e35, metal=0.45, rough=0.42),
    psu=C.MAT('psu_body', 0xa4abb3, metal=1, rough=0.32),
    bbu=C.MAT('bbu_body', 0x30343b, metal=0.6, rough=0.4),
    hole=C.MAT('hole_dark', 0x08090a, rough=0.8),
    insul=C.MAT('busbar_insulator', 0xd8d3bd, rough=0.55),
    plug_red=C.MAT('plug_red', 0xc0392b, rough=0.42),
    plug_blue=C.MAT('plug_blue', 0x2758b5, rough=0.42),
    jacket=C.MAT('cable_jacket', 0x1a1b1e, rough=0.6),
    net_blue=C.MAT('net_blue', 0x2f6db5, rough=0.45),
    net_black=C.MAT('net_black', 0x15161a, rough=0.5),
    mgmt=C.MAT('mgmt_yellow', 0xe5c02b, rough=0.45),
    lcd=C.MAT('lcd_teal', 0x0b2b22, rough=0.15, coat=0.6, emit=0x0e5a40, emit_str=1.2),
    led_on=C.MAT('led_static_green', 0x1f6b3a, rough=0.25, emit=0x2bd66a, emit_str=1.5),
    rled=C.MAT('rack_led', 0x223322, rough=0.25, coat=0.5),
    tread=C.MAT('caster_tread', 0x2a2c30, rough=0.7),
    basket=C.MAT('basket_wire', 0xc9ced4, metal=1, rough=0.3),
)


# ---------------------------------------------------------------- helpers
def fan_rotor(mb, cx, cy, cz, R, r0, n, depth, mi_hub, mi_blade, sweep=0.8):
    """Axial fan rotor facing +z: hub and n twisted blades (solid, thin)."""
    mb.mi = mi_hub
    mb.cyl(r0, depth * 1.3, 24, 'z', (cx, cy, cz))
    mb.lathe([(0, 0), (r0 * 0.9, 0), (r0, -0.01)], seg=24, axis='z', c=(cx, cy, cz + depth * 0.65))
    import bmesh
    for k in range(n):
        before = mb._snap()
        a0 = TAU * k / n
        nr, na, th = 3, 5, 0.007
        top, bot = [], []
        for i in range(nr + 1):
            r = r0 * 0.92 + (R - r0 * 0.92) * i / nr
            rt, rb = [], []
            for j in range(na + 1):
                t = j / na
                a = a0 + sweep * t * (0.85 + 0.3 * i / nr)
                z = cz + depth * 0.45 - depth * 0.9 * t * (1.0 - 0.25 * i / nr)
                x, y = cx + r * math.cos(a), cy + r * math.sin(a)
                rt.append(mb.bm.verts.new((x, y, z + th)))
                rb.append(mb.bm.verts.new((x, y, z - th)))
            top.append(rt)
            bot.append(rb)
        for i in range(nr):
            for j in range(na):
                mb.bm.faces.new((top[i][j], top[i + 1][j], top[i + 1][j + 1], top[i][j + 1]))
                mb.bm.faces.new((bot[i][j + 1], bot[i + 1][j + 1], bot[i + 1][j], bot[i][j]))
        for j in range(na):
            mb.bm.faces.new((top[0][j], top[0][j + 1], bot[0][j + 1], bot[0][j]))
            mb.bm.faces.new((top[nr][j + 1], top[nr][j], bot[nr][j], bot[nr][j + 1]))
        for i in range(nr):
            mb.bm.faces.new((top[i + 1][0], top[i][0], bot[i][0], bot[i + 1][0]))
            mb.bm.faces.new((top[i][na], top[i + 1][na], bot[i + 1][na], bot[i][na]))
        mb.mi = mi_blade
        new = mb._new(before)
        bmesh.ops.recalc_face_normals(mb.bm, faces=new)


def fan_frame(mb, fx, fy, fz, S, D, mi):
    """Square fan housing with a round shroud and rear struts, axis +z."""
    mb.mi = mi
    h = S / 2
    mb.box(S, 0.05, D, (fx, fy + h - 0.025, fz))
    mb.box(S, 0.05, D, (fx, fy - h + 0.025, fz))
    mb.box(0.05, S - 0.1, D, (fx - h + 0.025, fy, fz))
    mb.box(0.05, S - 0.1, D, (fx + h - 0.025, fy, fz))
    for sx in (-1, 1):
        for sy in (-1, 1):
            mb.box(S * 0.13, S * 0.13, D, (fx + sx * (h - S * 0.08), fy + sy * (h - S * 0.08), fz))
    ri = h * 0.92
    mb.loft_loop([(ri, -D / 2), (h * 0.97, -D / 2), (h * 0.97, D / 2), (ri, D / 2)], 40, axis='z', c=(fx, fy, fz))
    for a in (PI / 4, 3 * PI / 4, 5 * PI / 4, 7 * PI / 4):
        mb.box(ri * 0.75, 0.025, 0.03, (fx + ri * 0.55 * math.cos(a), fy + ri * 0.55 * math.sin(a), fz - D / 2 + 0.02), rot=(0, 0, a))


def port(mb, x, y, zf, w, h, d, mi_shell, mi_hole):
    """Connector cage/jack facing +z with its front at zf."""
    mb.mi = mi_shell
    mb.box(w, h, d, (x, y, zf - d / 2))
    mb.mi = mi_hole
    mb.box(w * 0.8, h * 0.68, 0.01, (x, y, zf + 0.004))


def rect(x0, y0, x1, y1):
    return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]


def objs_under(name):
    o = bpy.data.objects.get(name)
    return [o] + list(o.children_recursive) if o else []


# ---------------------------------------------------------------- frame, casters, cover
C.part('frame')
mb = C.MB()
mb.mi = 0
for x in (-3.75, 3.75):
    for z in (-7.0, 7.0):
        mb.box(0.3, 26.3, 0.3, (x, 13.75, z))
for y in (0.75, 26.75):
    for z in (-7.0, 7.0):
        mb.box(7.2, 0.3, 0.3, (0, y, z))
    for x in (-3.75, 3.75):
        mb.box(0.3, 0.3, 13.7, (x, y, 0))
for x in (-3.55, 3.55):                       # corner gussets the casters bolt to
    for z in (-6.75, 6.75):
        mb.box(0.7, 0.05, 0.7, (x, 0.575, z))
C.add(mb.mesh('rack_frame', [X['frame']], bevel=0.035, seg=2), name='rack_frame')

for side in (-1, 1):                          # mounting rails with square holes, front and rear
    for zr, zd in ((6.75, 1), (-6.25, -1)):
        mb = C.MB()
        mb.mi = 0
        mb.box(0.36, 25.4, 0.04, (side * 3.5, 13.7, zr))
        mb.box(0.04, 25.4, 0.3, (side * 3.66, 13.7, zr - zd * 0.15))
        mb.mi = 1
        for k in range(83):
            mb.box(0.1, 0.1, 0.012, (side * 3.45, 1.35 + k * 0.3, zr + zd * 0.02))
        C.add(mb.mesh('rail_%s%s' % ('LR'[side > 0], 'F' if zd > 0 else 'B'), [X['rail'], X['hole']], bevel=0.008, seg=1), name='rail')


def caster_mesh():
    mb = C.MB()
    mb.mi = 0
    mb.box(0.5, 0.035, 0.5, (0, 0.535, 0))
    mb.lathe([(0, 0.44), (0.17, 0.44), (0.17, 0.52), (0, 0.52)], seg=24)
    for s in (-1, 1):
        mb.box(0.03, 0.3, 0.26, (s * 0.115, 0.3, 0.07))
    mb.box(0.26, 0.035, 0.28, (0, 0.44, 0.06))
    mb.cyl(0.03, 0.3, 12, 'x', (0, 0.2, 0.1))
    mb.lathe([(0, -0.07), (0.11, -0.07), (0.11, 0.07), (0, 0.07)], seg=24, axis='x', c=(-0.0, 0.2, 0.1))
    mb.mi = 1
    mb.loft_loop([(0.11, -0.075), (0.185, -0.075), (0.2, -0.05), (0.2, 0.05), (0.185, 0.075), (0.11, 0.075)], 32, axis='x', c=(0, 0.2, 0.1))
    return mb.mesh('caster', [m['steel'], X['tread']], bevel=0.008, seg=1, bake=True)


def foot_mesh():
    mb = C.MB()
    mb.mi = 0
    mb.lathe([(0, 0.0), (0.2, 0.0), (0.22, 0.02), (0.22, 0.06), (0.12, 0.09), (0, 0.09)], seg=28)
    mb.cyl(0.05, 0.5, 12, 'y', (0, 0.34, 0))
    mb.lathe([(0, 0.28), (0.12, 0.28), (0.12, 0.38), (0, 0.38)], seg=6)
    mb.mi = 1
    mb.lathe([(0, -0.002), (0.19, -0.002), (0.19, 0.012), (0, 0.012)], seg=28)
    return mb.mesh('level_foot', [m['steel'], m['rubber']], bake=True, angle=40)


cm, fm = caster_mesh(), foot_mesh()
for x in (-3.55, 3.55):
    for z in (-6.75, 6.75):
        C.add(cm, loc=(x, 0, z), name='caster')
    for z in (-5.7, 5.7):
        C.add(fm, loc=(x * 1.056, 0, z), name='level_foot')
C.decal('OPEN RACK  52 V DC', 2.4, 0.16, (0, 26.75, 7.152), normal='+z', color='#c6d1dc', name='print')
C.decal('CAUTION  52 V DC BUSBAR  HIGH CURRENT', 3.6, 0.2, (0, 26.75, -7.152), normal='-z', color='#141414', bg='#e5c02b', name='print')

cov = C.sub('cover')
with C.under(cov):
    for s in (-1, 1):
        mb = C.MB()
        mb.mi = 0
        mb.box(0.05, 25.6, 14.2, (s * 3.94, 13.75, 0))
        mb.mi = 1
        for k in range(8):
            for zc in (-3.8, 3.8):
                mb.box(0.012, 0.05, 2.6, (s * 3.968, 24.9 - k * 0.18, zc))
                mb.box(0.012, 0.05, 2.6, (s * 3.968, 1.9 + k * 0.18, zc))
        mb.box(0.02, 1.2, 0.34, (s * 3.97, 13.6, 6.25))
        mb.mi = 2
        mb.cyl(0.07, 0.05, 20, 'x', (s * 3.985, 14.6, 6.25))
        C.add(mb.mesh('side_panel_' + 'LR'[s > 0], [X['panel'], X['hole'], m['screw']], bevel=0.02, seg=2), name='side_panel')
    top = C.curve_panel('top_panel', C.rrect(8.0, 14.4, 0.12, 4), [C.circle(0.34, 32, -3.2, -6.75), C.circle(0.34, 32, 3.2, -6.75)],
                        0.06, plane='xz', c=(0, 27.0, 0), mats=(X['panel'],))
    C.add(top, name='top_panel')
    mb = C.MB()
    for s in (-1, 1):
        mb.loft_loop([(0.2, -0.05), (0.38, -0.05), (0.38, 0.05), (0.2, 0.05)], 32, axis='y', c=(s * 3.2, 27.05, -6.75))
    C.add(mb.mesh('cable_grommets', [m['rubber']], angle=40), name='cable_grommet')
    holes = P.hex_field(-3.2, 3.2, 1.75, 25.65, hr=0.16, web=0.07)
    door = C.curve_panel('rear_door', C.rrect(7.1, 25.4, 0.1, 4, 0, 13.7), holes, 0.05, plane='xy', c=(0, 0, -7.26), mats=(X['panel'],))
    C.add(door, name='rear_door')
    mb = C.MB()
    mb.mi = 0
    for y in (1.2, 26.2):
        mb.box(7.0, 0.22, 0.07, (0, y, -7.27))
    for x in (-3.42, 3.42):
        mb.box(0.18, 25.2, 0.07, (x, 13.7, -7.27))
    mb.mi = 1
    for y in (3.5, 13.7, 23.9):
        mb.cyl(0.06, 0.7, 16, 'y', (-3.62, y, -7.3))
    mb.tube([(3.05, 12.7, -7.3), (3.05, 12.7, -7.48), (3.05, 14.7, -7.48), (3.05, 14.7, -7.3)], 0.035, seg=10, smooth_path=False)
    C.add(mb.mesh('rear_door_frame', [X['panel'], m['steel']], bevel=0.015, seg=1), name='rear_door_frame')
log('frame')

# ---------------------------------------------------------------- compute trays (shared data -> instanced)
C.part('srv')


def tray_struct():
    mb = C.MB()
    mb.mi = 0
    mb.box(6.86, 0.04, 12.4, (0, 0.02, 0.2))
    for s in (-1, 1):
        mb.box(0.04, 0.95, 12.4, (s * 3.41, 0.5, 0.2))
        mb.box(0.14, 0.03, 12.4, (s * 3.35, 0.96, 0.2))
    mb.box(6.78, 0.3, 0.04, (0, 0.17, -5.98))
    mb.box(6.78, 0.06, 0.45, (0, 1.02, -2.6))
    mb.mi = 1
    for s in (-1, 1):
        mb.box(0.03, 0.16, 12.0, (s * 3.445, 0.55, 0.2))
    return mb.mesh('tray_struct', [X['sheet'], X['rail']], bevel=0.012, seg=1, bake=True)


DIMM_X = [-3.1, -2.93, -2.76, -2.59, -0.9, -0.73, -0.56, -0.39, -0.05, 0.12, 0.29, 0.46, 2.12, 2.29, 2.46, 2.63]


def tray_detail():
    # 0 pcb, 1 alu, 2 copper, 3 dimm pcb, 4 epoxy, 5 plastic, 6 fan, 7 hole, 8 tin, 9 white, 10 ferrite, 11 poly can,
    # 12 face, 13 latch
    mb = C.MB()
    mb.mi = 0
    mb.box(6.6, 0.05, 9.2, (0, 0.085, 0.3))
    for c in (-1.7, 1.3):
        mb.mi = 5
        mb.box(1.25, 0.06, 1.45, (c, 0.14, 1.0))
        mb.mi = 2
        mb.box(1.2, 0.08, 1.5, (c, 0.21, 1.0))
        mb.mi = 1
        n = 24
        for k in range(n):
            mb.box(0.016, 0.56, 1.5, (c - 0.59 + k * 1.18 / (n - 1), 0.53, 1.0))
        mb.box(1.22, 0.02, 1.5, (c, 0.82, 1.0))
        mb.mi = 2
        for zk in (0.55, 1.0, 1.45):
            mb.tube([(c - 0.5, 0.79, zk), (c - 0.48, 0.36, zk), (c - 0.3, 0.255, zk), (c + 0.3, 0.255, zk), (c + 0.48, 0.36, zk), (c + 0.5, 0.79, zk)],
                    0.03, seg=8, samples=24)
        mb.mi = 8
        for dx in (-0.66, 0.66):
            for dz in (-0.68, 0.68):
                mb.cyl(0.04, 0.12, 12, 'y', (c + dx, 0.2, 1.0 + dz))
        mb.mi = 10
        for k in range(8):
            mb.box(0.12, 0.11, 0.12, (c - 0.52 + k * 0.148, 0.165, 2.05))
        mb.mi = 11
        for k in range(6):
            mb.cyl(0.04, 0.13, 12, 'y', (c - 0.45 + k * 0.18, 0.175, 2.38))
        mb.mi = 4
        mb.box(0.22, 0.03, 0.22, (c + 0.82, 0.125, 2.2))
    for x in DIMM_X:
        mb.mi = 5
        mb.box(0.07, 0.07, 2.3, (x, 0.145, 1.0))
        mb.mi = 9
        for dz in (-1.17, 1.17):
            mb.box(0.075, 0.14, 0.05, (x, 0.2, 1.0 + dz))
        mb.mi = 3
        mb.box(0.022, 0.5, 2.2, (x, 0.43, 1.0))
        mb.mi = 4
        for k in range(8):
            for s in (-1, 1):
                mb.box(0.012, 0.13, 0.2, (x + s * 0.017, 0.47, 0.13 + k * 0.25))
    for k in range(6):                                   # fan wall
        fx = -2.75 + 1.1 * k
        fan_frame(mb, fx, 0.56, -2.6, 0.92, 0.36, 6)
        fan_rotor(mb, fx, 0.56, -2.6, 0.4, 0.15, 7, 0.22, 5, 6)
    # OCP NIC behind the bezel opening, power button, pull handle
    mb.mi = 12
    mb.box(1.9, 0.7, 0.03, (2.2, 0.55, 6.43))
    for qx in (1.65, 2.2):
        port(mb, qx, 0.55, 6.478, 0.36, 0.22, 0.55, 8, 7)
    mb.mi = 3
    mb.box(1.8, 0.03, 2.2, (2.2, 0.3, 5.3))
    mb.mi = 1
    for k in range(9):
        mb.box(0.03, 0.14, 0.7, (2.4 + k * 0.07, 0.39, 5.0))
    mb.mi = 13
    mb.box(0.12, 0.2, 0.06, (2.85, 0.55, 6.49))
    mb.mi = 5
    mb.cyl(0.055, 0.05, 16, 'z', (3.3, 0.45, 6.51))
    mb.tube([(-3.27, 0.2, 6.5), (-3.27, 0.2, 6.68), (-3.27, 0.9, 6.68), (-3.27, 0.9, 6.5)], 0.03, seg=10, smooth_path=False)
    mb.mi = 0                                            # BMC and a few chips
    mb.mi = 4
    for (x, z, w) in ((0.0, 3.4, 0.35), (-1.2, 3.6, 0.25), (1.0, 3.7, 0.3), (2.6, 3.2, 0.25)):
        mb.box(w, 0.03, w, (x, 0.125, z))
    mb.mi = 9
    mb.box(0.5, 0.12, 0.2, (0.9, 0.17, -3.9))           # 12 V power input connector
    mats_ = [m['pcb'], m['alu'], m['copper'], m['pcb_card'], m['epoxy'], m['plastic'], m['fanplastic'], X['hole'], m['tin'],
             m['white'], m['ferrite'], m['poly_can'], X['face'], m['latch']]
    return mb.mesh('tray_detail', mats_, angle=40)


def tray_bezel():
    holes = P.hex_field(-3.1, 0.72, 0.14, 0.96, hr=0.05, web=0.025) + [rect(1.25, 0.2, 3.15, 0.9)]
    return C.curve_panel('tray_bezel', rect(-3.45, 0.03, 3.45, 1.07), holes, 0.06, plane='xy', c=(0, 0, 6.47), mats=(X['bezel'],))


ts, td, tb = tray_struct(), tray_detail(), tray_bezel()
for i in range(14):
    y = TY(i)
    C.add(ts, loc=(0, y, 0), name='tray_struct')
    C.add(td, loc=(0, y, 0), name='tray_detail')
    C.add(tb, loc=(0, y, 0), name='tray_bezel')
    mb = C.MB()
    mb.box(0.1, 0.06, 0.03, (0, 0, 0))
    C.add(mb.mesh('rled_srv_%d' % i, [X['rled']], bevel=0.008, seg=1), loc=(3.3, y + 0.85, 6.51), name='rled__srv_%d' % i)
    C.decal('N%02d' % (i + 1), 0.34, 0.13, (0.98, y + 0.55, 6.502), normal='+z', color='#c6d1dc', name='print')
log('trays')

# ---------------------------------------------------------------- IBC (52 V -> 12 V) per tray
C.part('ibc')


def ibc_mesh():
    mb = C.MB()
    mb.mi = 0
    mb.box(1.6, 0.05, 1.15, (0, 0.135, -4.9))
    mb.mi = 1
    mb.box(1.0, 0.18, 0.8, (0, 0.25, -4.9))
    for k in range(12):
        mb.box(0.022, 0.3, 0.8, (-0.45 + k * 0.082, 0.49, -4.9))
    mb.mi = 2
    mb.tube([(-0.15, 0.3, -5.98), (-0.15, 0.32, -5.6), (-0.2, 0.3, -5.32)], 0.05, seg=10)
    mb.mi = 3
    mb.tube([(0.15, 0.3, -5.98), (0.15, 0.32, -5.6), (0.2, 0.3, -5.32)], 0.05, seg=10)
    for k in range(4):
        mb.mi = 4 if k % 2 else 3
        dx = -0.12 + k * 0.08
        mb.tube([(0.55, 0.22, -4.7 + dx), (0.8, 0.24, -4.45 + dx * 0.5), (0.85 + dx * 0.4, 0.22, -4.05)], 0.028, seg=8)
    mb.mi = 5
    mb.box(0.5, 0.12, 0.2, (0.9, 0.17, -3.95))
    return mb.mesh('ibc', [m['pcb'], m['alu'], m['w_red'], m['w_black'], m['w_yellow'], m['white']], angle=40)


im = ibc_mesh()
for i in range(14):
    C.add(im, loc=(0, TY(i), 0), name='ibc')
    C.decal('IBC 52V > 12V', 0.7, 0.09, (0, TY(i) + 0.26, -4.495), normal='+z', color='#c6d1dc', name='print')
log('ibc')

# ---------------------------------------------------------------- busbar clips (trays, BBU shelf, power shelf)
C.part('clips')


def clip_mesh():
    mb = C.MB()
    mb.mi = 0
    mb.box(1.3, 0.6, 0.34, (0, 0, 0))
    mb.box(1.5, 0.66, 0.04, (0, 0, 0.17))
    mb.mi = 1
    for bx in (-0.3, 0.3):
        for s in (-1, 1):
            for k in range(4):
                mb.box(0.025, 0.1, 0.42, (bx + s * 0.0925, -0.18 + k * 0.12, -0.37))
                mb.box(0.03, 0.1, 0.06, (bx + s * 0.085, -0.18 + k * 0.12, -0.56))
    mb.mi = 2
    for sx in (-0.68, 0.68):
        mb.cyl(0.05, 0.03, 12, 'z', (sx, 0, 0.2))
    return mb.mesh('busbar_clip', [m['plastic'], m['copper'], m['screw']], bevel=0.01, seg=1, bake=True, angle=40)


clm = clip_mesh()
for y in [TY(i) + 0.55 for i in range(14)] + [BBU_Y + 0.55, PSU_Y + 0.55]:
    C.add(clm, loc=(0, y, -6.16), name='busbar_clip')
log('clips')

# ---------------------------------------------------------------- vertical 52 V busbar
C.part('busbar')
mb = C.MB()
mb.mi = 0
for s in (-1, 1):
    mb.box(0.16, 20.1, 0.62, (s * 0.3, 11.25, -6.65))
mb.mi = 1
mb.box(0.4, 20.1, 0.34, (0, 11.25, -6.79))
mb.mi = 2
mb.box(1.0, 0.3, 0.8, (0, 21.45, -6.7))
mb.box(1.0, 0.3, 0.8, (0, 1.05, -6.7))
mb.mi = 3
mb.box(0.9, 25.7, 0.06, (0, 13.75, -7.03))
for yb in (2.45, 6.05, 9.65, 13.25, 16.85, 20.45):
    mb.mi = 1
    mb.box(0.8, 0.25, 0.14, (0, yb, -7.07))
    mb.mi = 3
    mb.box(1.3, 0.06, 0.4, (0, yb + 0.155, -6.9))
    mb.mi = 4
    for sx in (-0.5, 0.5):
        mb.cyl(0.045, 0.05, 12, 'y', (sx, yb + 0.2, -6.85))
C.add(mb.mesh('busbar', [m['copper'], X['insul'], m['plastic'], X['frame'], m['screw']], bevel=0.02, seg=2), name='busbar')
C.decal('+52V      RTN', 0.9, 0.12, (0, 21.45, -6.297), normal='+z', color='#ff8f9a', name='print')
C.decal('CAUTION\n52 V DC', 1.0, 0.42, (0, 22.6, -7.137), normal='+z', color='#141414', bg='#e5c02b', name='print')
log('busbar')


# ---------------------------------------------------------------- shelves (power shelf, BBU shelf)
def shelf_chassis(name, y0, mats_):
    mb = C.MB()
    mb.mi = 0
    mb.box(6.9, 0.04, 12.55, (0, y0 + 0.02, 0.275))
    mb.box(6.9, 0.04, 12.55, (0, y0 + 1.12, 0.275))
    for s in (-1, 1):
        mb.box(0.04, 1.14, 12.55, (s * 3.43, y0 + 0.57, 0.275))
    mb.box(6.86, 1.1, 0.04, (0, y0 + 0.57, -5.98))
    for i in range(7):
        mb.box(0.03, 0.06, 8.8, (SX(0) - 0.49 + 0.98 * i, y0 + 0.07, 2.0))
    mb.mi = 1
    mb.box(6.8, 1.0, 0.06, (0, y0 + 0.57, -2.62))
    mb.mi = 2
    for i in range(6):
        mb.box(0.6, 0.55, 0.22, (SX(i), y0 + 0.55, -2.48))
    mb.box(0.5, 0.55, 0.22, (3.0, y0 + 0.55, -2.48))
    mb.mi = 3
    for i in range(6):
        for r in range(2):
            for k in range(5):
                mb.box(0.04, 0.04, 0.03, (SX(i) - 0.16 + k * 0.08, y0 + 0.45 + r * 0.2, -2.36))
    mb.mi = 4                                   # 52 V out: horizontal bars behind the backplane, straps to the clip
    mb.box(6.0, 0.1, 0.2, (0, y0 + 0.3, -2.85))
    mb.box(6.0, 0.1, 0.2, (0, y0 + 0.82, -2.85))
    mb.box(0.12, 0.1, 3.1, (-0.3, y0 + 0.3, -4.4))
    mb.box(0.12, 0.1, 3.1, (0.3, y0 + 0.82, -4.4))
    mb.box(0.12, 0.36, 0.1, (0.3, y0 + 0.69, -5.9))
    mb.box(0.12, 0.36, 0.1, (-0.3, y0 + 0.43, -5.9))
    return mb.mesh(name, mats_, bevel=0.01, seg=1)


C.part('acin')
C.add(shelf_chassis('power_shelf', PSU_Y, [X['sheet_dark'], m['pcb'], m['plastic'], m['gold'], m['copper']]), name='power_shelf')
mb = C.MB()
for s, mi in ((-1, 3), (1, 4)):
    x = s * 2.6
    mb.mi = 0
    mb.box(0.95, 0.9, 0.3, (x, PSU_Y + 0.55, -6.12))
    mb.box(1.05, 1.0, 0.04, (x, PSU_Y + 0.55, -5.96))
    mb.mi = mi
    mb.cyl(0.38, 0.06, 32, 'z', (x, PSU_Y + 0.55, -6.3))
    mb.mi = 1
    for k in range(5):
        a = PI / 2 + TAU * k / 5
        mb.cyl(0.045, 0.02, 10, 'z', (x + 0.21 * math.cos(a), PSU_Y + 0.55 + 0.21 * math.sin(a), -6.335))
    mb.mi = 2
    for k in range(4):
        mb.cyl(0.035, 0.05, 10, 'z', (x + (0.42 if k % 2 else -0.42), PSU_Y + 0.55 + (0.4 if k > 1 else -0.4), -6.3))
    # L1 L2 L3 N PE into the backplane
    for k, w in enumerate(('w_brown', 'w_black', 'w_blue', 'w_green', 'w_yellow')):
        dy = -0.24 + k * 0.12
        P.wire(mb, [(x - s * 0.1, PSU_Y + 0.55 + dy, -5.95), (x - s * 0.5, PSU_Y + 0.55 + dy, -5.0), (s * 1.6, PSU_Y + 0.55 + dy * 0.6, -3.6),
                    (s * 1.25, PSU_Y + 0.55 + dy * 0.5, -2.72)], 0.035, 5 + k, None if w != 'w_green' else 9, seg=8)
C.add(mb.mesh('ac_inputs', [m['plastic'], X['hole'], m['screw'], X['plug_red'], X['plug_blue'], m['w_brown'], m['w_black'], m['w_blue'],
                            m['w_green'], m['w_yellow']], bevel=0.01, seg=1, angle=40), name='ac_inputs')
C.decal('FEED A', 0.62, 0.14, (-1.55, PSU_Y + 0.9, -6.002), normal='-z', color='#ff8f9a', name='print')
C.decal('FEED B', 0.62, 0.14, (1.55, PSU_Y + 0.9, -6.002), normal='-z', color='#8fb5ff', name='print')
C.decal('L1 L2 L3 N PE', 0.9, 0.1, (0, PSU_Y + 0.25, -6.002), normal='-z', color='#c6d1dc', name='print')
log('power shelf')


def module_face(name, outline, holes, mat):
    return C.curve_panel(name, outline, holes, 0.05, plane='xy', c=(0, 0, 6.48), mats=(mat,))


C.part('psu')
for i in range(6):
    g = C.sub('grp__psu_%d' % i, loc=(SX(i), PSU_Y, 0))
    with C.under(g):
        mb = C.MB()
        mb.mi = 0
        mb.box(0.92, 0.98, 8.9, (0, 0.55, 2.0))
        mb.mi = 1
        for k in range(12):
            mb.box(0.6, 0.006, 0.05, (0, 1.042, -1.9 + k * 0.12))
            mb.box(0.006, 0.4, 0.05, (0.462, 0.55, -1.9 + k * 0.12))
        mb.mi = 2
        mb.box(0.6, 0.55, 0.12, (0, 0.55, -2.51))
        mb.mi = 3
        for r in range(2):
            for k in range(5):
                mb.box(0.04, 0.04, 0.04, (-0.16 + k * 0.08, 0.45 + r * 0.2, -2.58))
        mb.mi = 2
        mb.tube([(-0.3, 0.13, 6.5), (-0.3, 0.13, 6.72), (0.3, 0.13, 6.72), (0.3, 0.13, 6.5)], 0.03, seg=10, smooth_path=False)
        mb.box(0.45, 0.08, 0.08, (0, 0.13, 6.72))
        mb.mi = 4
        mb.box(0.1, 0.2, 0.07, (0.36, 0.3, 6.54))
        fan_rotor(mb, 0.0, 0.6, 6.3, 0.27, 0.09, 7, 0.12, 2, 5)
        fan_frame(mb, 0.0, 0.6, 6.3, 0.62, 0.2, 5)
        C.add(mb.mesh('psu_body_%d' % i, [X['psu'], X['hole'], m['plastic'], m['gold'], m['latch'], m['fanplastic']], bevel=0.012, seg=2, angle=40),
              name='psu_body')
        holes = P.honeycomb(0.0, 0.6, 0.29, hr=0.032, web=0.012) + [rect(-0.34, 0.9, -0.26, 0.96)]
        C.add(module_face('psu_face_%d' % i, C.rrect(0.92, 0.98, 0.04, 3, 0, 0.55), holes, X['face']), name='psu_face')
        mb = C.MB()
        mb.box(0.13, 0.06, 0.03, (0, 0, 0))
        C.add(mb.mesh('rled_psu_%d' % i, [X['rled']], bevel=0.008, seg=1), loc=(-0.3, 0.93, 6.515), name='rled__psu_%d' % i)
        C.decal('PSU%d' % (i + 1), 0.3, 0.075, (0.17, 0.93, 6.507), normal='+z', color='#c6d1dc', name='print')
log('psu')

C.part('psc')
mb = C.MB()
mb.mi = 0
mb.box(0.74, 0.98, 3.0, (3.0, PSU_Y + 0.55, 5.0))
mb.mi = 1
mb.box(0.78, 1.0, 0.05, (3.0, PSU_Y + 0.55, 6.48))
mb.mi = 2
mb.box(0.56, 0.3, 0.02, (3.0, PSU_Y + 0.77, 6.51))
for px in (2.84, 3.16):
    port(mb, px, PSU_Y + 0.3, 6.52, 0.26, 0.22, 0.4, 3, 4)
mb.mi = 5
for k in range(3):
    mb.box(0.06, 0.04, 0.02, (2.78 + k * 0.1, PSU_Y + 0.12, 6.51))
C.add(mb.mesh('psc', [X['sheet_dark'], X['face'], X['lcd'], m['tin'], X['hole'], X['led_on']], bevel=0.01, seg=1, angle=40), name='psc')
C.decal('PSU 6/6\n26.4 kW', 0.5, 0.24, (3.0, PSU_Y + 0.77, 6.521), normal='+z', color='#7dffb0', name='print')
log('psc')

C.part('bbu')
C.add(shelf_chassis('bbu_shelf', BBU_Y, [X['sheet_dark'], m['pcb'], m['plastic'], m['gold'], m['copper']]), name='bbu_shelf')
mb = C.MB()
mb.mi = 0
mb.box(0.78, 1.0, 0.05, (3.0, BBU_Y + 0.55, 6.48))
mb.box(0.74, 0.98, 2.0, (3.0, BBU_Y + 0.55, 5.45))
port(mb, 3.16, BBU_Y + 0.3, 6.52, 0.26, 0.22, 0.4, 1, 2)
mb.mi = 3
for k in range(3):
    mb.box(0.06, 0.04, 0.02, (2.78 + k * 0.1, BBU_Y + 0.8, 6.51))
C.add(mb.mesh('bbu_ctrl', [X['face'], m['tin'], X['hole'], X['led_on']], bevel=0.01, seg=1, angle=40), name='bbu_ctrl')
C.decal('BBU\nCTRL', 0.3, 0.2, (2.84, BBU_Y + 0.42, 6.507), normal='+z', color='#c6d1dc', name='print')
for i in range(6):
    g = C.sub('grp__bbu_%d' % i, loc=(SX(i), BBU_Y, 0))
    with C.under(g):
        mb = C.MB()
        mb.mi = 0
        mb.box(0.92, 0.98, 8.9, (0, 0.55, 2.0))
        mb.mi = 1
        mb.box(0.6, 0.55, 0.12, (0, 0.55, -2.51))
        mb.mi = 2
        for r in range(2):
            for k in range(5):
                mb.box(0.04, 0.04, 0.04, (-0.16 + k * 0.08, 0.45 + r * 0.2, -2.58))
        mb.mi = 1
        mb.tube([(-0.33, 0.2, 6.5), (-0.33, 0.2, 6.66), (-0.33, 0.82, 6.66), (-0.33, 0.82, 6.5)], 0.03, seg=10, smooth_path=False)
        mb.mi = 3
        mb.box(0.1, 0.2, 0.07, (0.36, 0.3, 6.54))
        mb.mi = 4
        for k in range(4):
            mb.box(0.06, 0.05, 0.02, (0.06 + k * 0.08, 0.93, 6.508))
        C.add(mb.mesh('bbu_body_%d' % i, [X['bbu'], m['plastic'], m['gold'], m['latch'], X['hole']], bevel=0.012, seg=2, angle=40), name='bbu_body')
        holes = [rect(-0.22, 0.3 + k * 0.075, 0.3, 0.33 + k * 0.075) for k in range(7)]
        C.add(module_face('bbu_face_%d' % i, C.rrect(0.92, 0.98, 0.04, 3, 0, 0.55), holes, X['face']), name='bbu_face')
        mb = C.MB()
        mb.box(0.11, 0.06, 0.03, (0, 0, 0))
        C.add(mb.mesh('rled_bbu_%d' % i, [X['rled']], bevel=0.008, seg=1), loc=(-0.12, 0.93, 6.515), name='rled__bbu_%d' % i)
        C.decal('BBU%d' % (i + 1), 0.3, 0.075, (0.13, 0.17, 6.507), normal='+z', color='#c6d1dc', name='print')
log('bbu')

# ---------------------------------------------------------------- AC feeds: overhead basket, two 3-phase whips, plugs
C.part('feeds')
mb = C.MB()
mb.mi = 0
for zz in [-7.85 + k * 0.32 for k in range(7)]:
    mb.tube([(-4.7, 31.1, zz), (4.7, 31.1, zz)], 0.02, seg=6, smooth_path=False)
for zz in (-7.9, -5.9):
    for yy in (31.3, 31.5):
        mb.tube([(-4.7, yy, zz), (4.7, yy, zz)], 0.02, seg=6, smooth_path=False)
for k in range(19):
    x = -4.5 + k * 0.5
    mb.tube([(x, 31.5, -7.9), (x, 31.1, -7.9), (x, 31.1, -5.9), (x, 31.5, -5.9)], 0.02, seg=6, smooth_path=False)
mb.mi = 1
for x in (-4.4, 4.4):
    mb.box(0.3, 0.15, 2.5, (x, 30.98, -6.9))
    for zz in (-7.95, -5.85):
        mb.cyl(0.04, 4.0, 10, 'y', (x, 33.0, zz))
C.add(mb.mesh('cable_basket', [X['basket'], m['steel']], angle=40), name='cable_basket')
for s, pm, band in ((-1, X['plug_red'], 'A'), (1, X['plug_blue'], 'B')):
    mb = C.MB()
    mb.mi = 0
    path = [(s * 2.6, 12.1, -6.62), (s * 2.6, 12.5, -6.64), (s * 2.95, 13.15, -6.72), (s * 3.2, 14.3, -6.75), (s * 3.2, 20.0, -6.75),
            (s * 3.2, 26.4, -6.75), (s * 3.2, 30.6, -6.75), (s * 3.25, 31.25, -6.85), (s * 3.8, 31.33, -6.9), (s * 4.8, 31.33, -6.9)]
    mb.tube(path, 0.17, seg=18, samples=140)
    mb.mi = 1
    mb.box(0.9, 0.82, 0.58, (s * 2.6, PSU_Y + 0.55, -6.62))
    for k in range(5):
        mb.box(0.03, 0.6, 0.5, (s * 2.6 + (k - 2) * 0.16, PSU_Y + 0.55, -6.92))
    mb.lathe([(0.3, 0.0), (0.3, 0.12), (0.24, 0.16), (0.24, 0.3), (0.2, 0.36), (0.17, 0.36)], seg=24, c=(s * 2.6, PSU_Y + 0.96, -6.62))
    mb.mi = 2
    mb.box(0.92, 0.18, 0.6, (s * 2.6, PSU_Y + 0.88, -6.62))
    mb.lathe([(0.2, 0.0), (0.2, 0.3), (0, 0.3)], seg=24, c=(s * 3.2, 27.5, -6.75))
    mb.lathe([(0, 0), (0.2, 0.0)], seg=24, c=(s * 3.2, 27.5, -6.75))
    mb.mi = 3
    for yy in (15.0, 18.0, 21.0, 24.0):
        mb.loft_loop([(0.17, -0.03), (0.2, -0.03), (0.2, 0.03), (0.17, 0.03)], 20, axis='y', c=(s * 3.2, yy, -6.75))
        mb.box(0.45, 0.05, 0.05, (s * 3.42, yy, -6.75))
    C.add(mb.mesh('feed_' + band, [X['jacket'], m['plastic'], pm, m['plastic_matte']], bevel=0.01, seg=1, angle=40), name='feed_' + band)
    C.decal('FEED ' + band, 0.7, 0.16, (s * 2.6, PSU_Y + 0.45, -6.913), normal='-z', color='#e8e8e8', name='print')
log('feeds')

# ---------------------------------------------------------------- network: ToR switch, cable manager, DAC cables
C.part('tor')
mb = C.MB()
mb.mi = 0
mb.box(6.86, 0.58, 8.0, (0, 25.0, 2.5))
mb.mi = 1
mb.box(6.9, 0.6, 0.04, (0, 25.0, 6.48))
for s in (-1, 1):
    mb.box(0.35, 0.6, 0.04, (s * 3.5, 25.0, 6.8))
SW_X = [-3.05 + k * 0.3 for k in range(16)]
for x in SW_X:
    for yr in (25.13, 24.87):
        port(mb, x, yr, 6.52, 0.26, 0.2, 0.5, 2, 3)
    mb.mi = 4
    mb.box(0.05, 0.03, 0.01, (x + 0.08, 25.0, 6.505))
for px in (2.0, 2.35):
    port(mb, px, 24.9, 6.52, 0.26, 0.22, 0.4, 2, 3)
port(mb, 2.7, 24.9, 6.52, 0.18, 0.08, 0.3, 2, 3)
port(mb, 3.0, 24.9, 6.52, 0.22, 0.2, 0.4, 2, 3)
mb.mi = 4
for k in range(3):
    mb.box(0.06, 0.04, 0.02, (3.3, 25.15 - k * 0.1, 6.51))
mb.mi = 5                                            # rear: two PSUs and four fan modules
for x in (-2.6, 2.6):
    mb.box(1.2, 0.5, 0.06, (x, 25.0, -1.53))
for k in range(4):
    mb.loft_loop([(0.17, -0.03), (0.2, -0.03), (0.2, 0.03), (0.17, 0.03)], 24, axis='z', c=(-1.2 + k * 0.8, 25.0, -1.53))
C.add(mb.mesh('tor_switch', [X['sheet_dark'], X['face'], m['tin'], X['hole'], X['led_on'], m['plastic']], bevel=0.01, seg=1, angle=40),
      name='tor_switch')
C.decal('TOR  32x400G', 1.1, 0.09, (2.6, 25.18, 6.502), normal='+z', color='#c6d1dc', name='print')
mb = C.MB()                                          # vertical cable manager on the right front post
mb.mi = 0
mb.box(0.4, 23.6, 0.04, (3.78, 13.0, 7.17))
for i in range(14):
    for sx in (-0.17, 0.17):
        mb.box(0.04, 0.12, 0.42, (3.78 + sx, TY(i) + 0.95, 7.38))
C.add(mb.mesh('cable_manager', [m['plastic']], bevel=0.01, seg=1), name='cable_manager')
mb = C.MB()
for i in range(14):
    y = TY(i) + 0.55
    col = 15 - i // 2
    xk, yr = SW_X[col], (25.13 if i % 2 == 0 else 24.87)
    ox, oz = 3.68 + (i % 4) * 0.055, 7.32 + (i // 4) * 0.05
    mb.mi = i % 2
    mb.tube([(1.65, y, 6.85), (1.75, y + 0.02, 7.1), (2.5, y + 0.08, 7.3), (ox - 0.1, y + 0.3, oz), (ox, y + 0.7, oz), (ox, 23.7, oz),
             (ox - 0.2, 24.35, oz - 0.05), (xk + 0.35, yr, 7.05), (xk, yr, 6.9)], 0.035, seg=8, samples=90)
    mb.mi = 2
    mb.box(0.22, 0.15, 0.36, (1.65, y, 6.66))
    mb.box(0.22, 0.13, 0.36, (xk, yr, 6.71))
log('tor')
C.add(mb.mesh('dac_cables', [X['net_blue'], X['net_black'], m['tin']], angle=40), name='dac_cables')

# ---------------------------------------------------------------- RMC and management cables
C.part('rmc')
mb = C.MB()
mb.mi = 0
mb.box(6.86, 0.42, 5.0, (0, 24.33, 4.0))
mb.mi = 1
mb.box(6.9, 0.44, 0.04, (0, 24.33, 6.48))
mb.mi = 2
mb.box(0.95, 0.28, 0.02, (-2.3, 24.33, 6.51))
for px in (2.15, 2.45, 2.75, 3.05):
    port(mb, px, 24.3, 6.52, 0.26, 0.22, 0.4, 3, 4)
mb.mi = 5
for k in range(3):
    mb.box(0.06, 0.04, 0.02, (1.6 + k * 0.1, 24.33, 6.51))
C.add(mb.mesh('rmc', [X['sheet_dark'], X['face'], X['lcd'], m['tin'], X['hole'], X['led_on']], bevel=0.01, seg=1, angle=40), name='rmc')
C.decal('RACK OK  18.0 kW', 0.85, 0.12, (-2.3, 24.33, 6.521), normal='+z', color='#7dffb0', name='print')
C.decal('RMC', 0.3, 0.1, (-1.4, 24.33, 6.502), normal='+z', color='#c6d1dc', name='print')
mb = C.MB()
for k, (yt, xt) in enumerate(((PSU_Y + 0.3, 3.16), (BBU_Y + 0.3, 3.16))):
    ox = 3.88 + k * 0.05
    mb.mi = 0
    mb.tube([(2.75 + k * 0.3, 24.3, 6.85), (2.9 + k * 0.3, 24.2, 7.15), (ox - 0.1, 23.8, 7.45), (ox, 23.0, 7.5), (ox, yt + 0.9, 7.5),
             (ox - 0.15, yt + 0.3, 7.3), (xt, yt, 7.0), (xt, yt, 6.85)], 0.03, seg=8, samples=80)
    mb.mi = 1
    mb.box(0.22, 0.18, 0.3, (2.75 + k * 0.3, 24.3, 6.67))
    mb.box(0.22, 0.18, 0.3, (xt, yt, 6.67))
C.add(mb.mesh('mgmt_cables', [X['mgmt'], m['white']], angle=40), name='mgmt_cables')
log('rmc')

# ---------------------------------------------------------------- blanking panels
C.part('blank')


def blank_mesh():
    mb = C.MB()
    mb.mi = 0
    mb.box(6.9, 1.08, 0.04, (0, 0.55, 6.48))
    for y in (0.3, 0.55, 0.8):
        mb.box(6.2, 0.04, 0.025, (0, y, 6.51))
    mb.mi = 1
    for s in (-1, 1):
        mb.box(0.12, 0.5, 0.1, (s * 3.3, 0.55, 6.5))
        mb.box(0.4, 0.08, 0.012, (s * 2.85, 0.55, 6.505))
    return mb.mesh('blank_panel', [X['bezel'], m['plastic']], bevel=0.01, seg=1, bake=True)


bm_ = blank_mesh()
for y in (20.5, 21.7, 22.9):
    C.add(bm_, loc=(0, y, 0), name='blank_panel')
log('blank')

# ---------------------------------------------------------------- protective earth
C.part('pe')
mb = C.MB()
mb.mi = 0
mb.box(2.2, 0.15, 0.2, (-2.0, 1.255, -6.95))
mb.mi = 1
for x in (-2.9, -1.1):
    mb.cyl(0.08, 0.28, 16, 'y', (x, 1.04, -6.95))
mb.mi = 2
for k in range(7):
    mb.cyl(0.035, 0.152, 10, 'y', (-2.9 + k * 0.3, 1.255, -6.95))
mb.mi = 3
for x in (-2.6, -2.0):
    mb.lathe([(0.05, 0), (0.12, 0), (0.12, 0.03), (0.05, 0.03)], seg=16, c=(x, 1.335, -6.95))
    mb.cyl(0.05, 0.25, 12, 'z', (x, 1.36, -6.82))
P.wire(mb, [(-2.6, 1.38, -6.7), (-3.0, 1.55, -6.6), (-3.4, 1.75, -6.75), (-3.58, 1.9, -6.92)], 0.045, 4, 5, period=2, seg=10)
P.wire(mb, [(-2.0, 1.38, -6.7), (-2.0, 1.1, -6.5), (-2.0, 0.6, -6.45), (-2.05, 0.02, -6.45)], 0.05, 4, 5, period=2, seg=10)
C.add(mb.mesh('pe_bar', [m['copper'], m['white'], X['hole'], m['tin'], m['w_green'], m['w_yellow']], bevel=0.008, seg=1, angle=40), name='pe_bar')
C.decal('PE', 0.2, 0.1, (-1.35, 1.255, -6.848), normal='+z', color='#3fa34d', name='print')
log('pe')

# ---------------------------------------------------------------- prints, save, render, export
C.finish_decals(KEY)
log('decals')
rig = C.studio()
cams = {
    'hero': C.camera('cam_hero', (-25, 25, 47), (0, 14.6, 0), 40, coll=rig),
    'rear': C.camera('cam_rear', (17, 19, -27), (0, 12.5, -4), 42, coll=rig),
    'shelf': C.camera('cam_shelf', (-5.5, 13.6, 15.5), (0.2, 10.9, 5.5), 34, coll=rig),
    'tray': C.camera('cam_tray', (-4.5, 23.8, 9.5), (0.2, 19.6, 1.2), 40, coll=rig),
}
HIDE = {'hero': [], 'rear': ['cover'], 'shelf': [], 'tray': ['cover', 'part__blank', 'part__rmc', 'part__tor']}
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
        hidden = [o for n in HIDE[name] for o in objs_under(n)]
        for o in hidden:
            o.hide_render = True
        C.render(cam, os.path.join(HERE, 'renders', '%s_%s.jpg' % (KEY, name)), 1600, 900)
        for o in hidden:
            o.hide_render = False
        log('render', name)

if 'noexport' not in ARGS:
    size = C.export_clean(os.path.join(PROJECT, 'models', KEY + '.glb'))
    log('glb %.2f MB' % (size / 1e6))
