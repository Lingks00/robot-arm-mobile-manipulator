"""
Mobile Robot Arm v2 — detailed model with every bought component placed.

Printed parts (PETG unless noted) and bought components are separate solids so
we can (1) check packaging/clearance, (2) run FEA on printed parts, (3) render.

Frame: X forward, Y left, Z up; origin on the floor under the chassis centre. Units mm.
"""
from pathlib import Path
import math
import cadquery as cq

# ------------------------------------------------------------------ bought parts
STS = dict(L=45.2, W=24.7, H=35.0, shaft_from_end=10.0, hub_d=20.0, hub_h=4.0)  # Feetech STS3215
SCS = dict(L=23.2, W=12.1, H=25.2, hub_d=7.0, hub_h=4.0)                          # Feetech SCS0009
BRG = dict(ID=40.0, OD=52.0, T=7.0)                                                # 6808-2RS
N20 = dict(D=12.0, H=10.0, L=34.0, shaft=10.0)                                     # N20 gear-motor incl. gearbox
CELL = dict(D=18.6, L=65.0)                                                        # 18650
HOLDER = dict(L=77.0, W=41.0, H=21.0)                                              # 2S holder
ESP32 = dict(L=51.0, W=28.0, H=12.0)                                               # dev board incl. headers
BUSDRV = dict(L=45.0, W=30.0, H=14.0)                                              # bus-servo driver board
DRV8833 = dict(L=18.0, W=16.0, H=6.0)
BUCK = dict(L=22.0, W=17.0, H=8.0)
CASTER = dict(D=15.0, base_d=24.0, H=20.0)
CASTERS = ((190.0 / 2 - 22, "f"), (-190.0 / 2 + 22, "b"))
BOARD_Y = {"esp32": -40.0, "bus_driver": 38.0}   # either side of the front caster cup
SHELF_Z = 8.0 + 20.0 + 3.0                 # battery shelf top, clears the rear caster cup

# ------------------------------------------------------------------ chassis
CH_L, CH_W, CH_H = 190.0, 150.0, 58.0
CH_R, WALL, LID_T, GROUND = 22.0, 2.4, 3.0, 8.0
FLOOR_Z = GROUND + WALL
LID_Z = GROUND + CH_H - LID_T            # underside of lid
WHEEL_D, WHEEL_W = 60.0, 20.0
WHEEL_Y = CH_W / 2 - WALL - 1.5 - WHEEL_W / 2
AXLE_Z = WHEEL_D / 2
TT_X = 0.0
RIB_X = (-38.0, 42.0)                    # bay dividers: rear (battery) | middle (yaw servo, drivers) | front (MCU)

# ------------------------------------------------------------------ turntable + shoulder block
PLATE_Z = LID_Z + LID_T + BRG["T"] + 1.0  # underside of turntable plate
PLATE_R, PLATE_T = 50.0, 5.0
BLK_X, BLK_Y, BLK_H = 46.0, 96.0, 62.0    # shoulder block (houses shoulder + elbow STS3215 back to back)
SA_Z = PLATE_Z + PLATE_T + BLK_H - 15.0   # shoulder axis height
SERVO_Y = 21.0                            # body centre offset of each tower servo from y=0
ARM_Y = BLK_Y / 2 + 1.0 + 11.0            # upper-arm plane (+Y) and drive-rod plane (-Y)

# ------------------------------------------------------------------ arm
L1, L2 = 120.0, 120.0
CRANK = 24.0


def box(l, w, h, at=(0, 0, 0), r=0.0):
    b = cq.Workplane("XY").box(l, w, h).translate(at)
    if r:
        try:
            b = b.edges("|Z").fillet(r)
        except Exception:
            pass
    return b


def cyl(d, h, at=(0, 0, 0), axis="Z"):
    wp = {"Z": "XY", "Y": "XZ", "X": "YZ"}[axis]
    c = cq.Workplane(wp).circle(d / 2).extrude(h / 2, both=True)
    return c.translate(at)


# ================================================================== bought components
def sts3215(shaft_at, axis="Z", sign=1, body_dir=(1, 0, 0)):
    """STS3215 with shaft axis along `axis` (sign = which way the output faces).
    body_dir: which way the long body extends from the shaft (unit vector perpendicular to axis)."""
    L, W, H, e = STS["L"], STS["W"], STS["H"], STS["shaft_from_end"]
    # build with shaft on +Z at origin, body extending along +X
    body = box(L, W, H, at=(L / 2 - e, 0, -H / 2))
    hub = cyl(STS["hub_d"], STS["hub_h"], at=(0, 0, STS["hub_h"] / 2))
    s = body.union(hub)
    # orient body direction then shaft axis
    bx, by, bz = body_dir
    ang = math.degrees(math.atan2(by, bx))
    s = s.rotate((0, 0, 0), (0, 0, 1), ang)
    if axis == "Y":
        s = s.rotate((0, 0, 0), (1, 0, 0), -90 * sign)
    elif sign < 0:
        s = s.rotate((0, 0, 0), (1, 0, 0), 180)
    return s.translate(shaft_at)


def components():
    c = {}
    # base yaw servo: shaft up under the turntable, body extending forward into the middle bay
    c["servo_yaw"] = sts3215((TT_X, 0, LID_Z - 3.0), "Z", 1, (1, 0, 0))
    # shoulder (+Y output) and elbow (-Y output) servos back to back, bodies hanging down in the block
    for s, n in ((1, "servo_shoulder"), (-1, "servo_elbow")):
        L, W, H, e = STS["L"], STS["W"], STS["H"], STS["shaft_from_end"]
        y_face = s * (SERVO_Y + H / 2)                       # output face
        body = box(W, H, L, at=(TT_X, s * SERVO_Y, SA_Z + e - L / 2))
        hub = cyl(STS["hub_d"], STS["hub_h"], at=(TT_X, y_face + s * STS["hub_h"] / 2, SA_Z), axis="Y")
        c[n] = body.union(hub)
    # drive: N20 motors on the axle, inboard of each wheel
    for s, n in ((1, "l"), (-1, "r")):
        y0 = s * (WHEEL_Y - WHEEL_W / 2 - 1 - N20["L"] / 2)
        c[f"motor_{n}"] = box(N20["D"], N20["L"], N20["H"], at=(0, y0, AXLE_Z))
    # battery: 2S holder across the rear bay (counterweight)
    hx = (RIB_X[0] - WALL / 2 + (-CH_L / 2 + WALL)) / 2
    c["battery"] = box(HOLDER["W"], HOLDER["L"], HOLDER["H"], at=(hx, 0, SHELF_Z + 0.5 + HOLDER["H"] / 2))
    # electronics: front bay
    fx = (RIB_X[1] + CH_L / 2 - WALL) / 2
    c["esp32"] = box(ESP32["W"], ESP32["L"], ESP32["H"], at=(fx, BOARD_Y["esp32"], FLOOR_Z + 5 + ESP32["H"] / 2))
    c["bus_driver"] = box(BUSDRV["W"], BUSDRV["L"], BUSDRV["H"], at=(fx, BOARD_Y["bus_driver"], FLOOR_Z + 5 + BUSDRV["H"] / 2))
    # motor driver + buck: middle bay, behind the yaw servo
    c["drv8833"] = box(DRV8833["L"], DRV8833["W"], DRV8833["H"], at=(-26, -24, FLOOR_Z + 4 + 3))
    c["buck"] = box(BUCK["L"], BUCK["W"], BUCK["H"], at=(-26, 24, FLOOR_Z + 4 + 4))
    # casters
    for x, n in CASTERS:
        c[f"caster_{n}"] = cyl(CASTER["base_d"] - 6, CASTER["H"] - CASTER["D"] / 2, at=(x, 0, CASTER["D"] / 2 + (CASTER["H"] - CASTER["D"] / 2) / 2)).union(
            cq.Workplane("XY").sphere(CASTER["D"] / 2 - 0.2).translate((x, 0, CASTER["D"] / 2)))
    # bearing
    c["bearing_6808"] = (cq.Workplane("XY").circle(BRG["OD"] / 2).circle(BRG["ID"] / 2).extrude(BRG["T"])
                         .translate((TT_X, 0, LID_Z + LID_T)))
    return c


# ================================================================== printed parts
def chassis_tub():
    outer = box(CH_L, CH_W, CH_H - LID_T, at=(0, 0, GROUND + (CH_H - LID_T) / 2), r=CH_R)
    try:
        outer = outer.faces("<Z").edges().fillet(6)
    except Exception:
        pass
    inner = box(CH_L - 2 * WALL, CH_W - 2 * WALL, CH_H, at=(0, 0, FLOOR_Z + CH_H / 2), r=CH_R - WALL)
    tub = outer.cut(inner)
    for s in (1, -1):   # wheel wells through the floor only (skirt hides wheels)
        tub = tub.cut(box(WHEEL_D + 6, WHEEL_W + 4, 10, at=(0, s * WHEEL_Y, GROUND)))
    for x in RIB_X:     # bay dividers with a cable notch
        rib = box(WALL, CH_W - 2 * WALL - 2 * (WHEEL_W + 8), 24, at=(x, 0, FLOOR_Z + 12))
        rib = rib.cut(box(WALL + 1, 16, 10, at=(x, 0, FLOOR_Z + 19)))
        tub = tub.union(rib)
    # yaw-servo cradle (two rails) + PCB standoffs + battery cradle lips + N20 clamp blocks
    yaw_bottom = LID_Z - 3.0 - STS["H"]
    for s in (1, -1):
        tub = tub.union(box(STS["L"], 4, yaw_bottom - FLOOR_Z, at=(TT_X + STS["L"] / 2 - STS["shaft_from_end"], s * (STS["W"] / 2 + 2), (yaw_bottom + FLOOR_Z) / 2)))
    fx = (RIB_X[1] + CH_L / 2 - WALL) / 2
    for key, dims in (("esp32", ESP32), ("bus_driver", BUSDRV)):
        for sx in (1, -1):
            for sy in (1, -1):
                tub = tub.union(cyl(5, 5, at=(fx + sx * (dims["W"] / 2 - 3), BOARD_Y[key] + sy * (dims["L"] / 2 - 3), FLOOR_Z + 2.5)))
    hx = (RIB_X[0] - WALL / 2 + (-CH_L / 2 + WALL)) / 2
    shelf = box(HOLDER["W"] + 6, HOLDER["L"] + 6, 2.4, at=(hx, 0, SHELF_Z - 1.2))
    for sx in (1, -1):
        for sy in (1, -1):
            shelf = shelf.union(box(4, 4, SHELF_Z - FLOOR_Z, at=(hx + sx * (HOLDER["W"] / 2), sy * (HOLDER["L"] / 2), (SHELF_Z + FLOOR_Z) / 2)))
    for s in (1, -1):
        shelf = shelf.union(box(HOLDER["W"] + 6, 3, 6, at=(hx, s * (HOLDER["L"] / 2 + 1.5), SHELF_Z + 3)))
    tub = tub.union(shelf)
    for x, _ in CASTERS:   # caster cups: hole through the floor + printed cup that holds the caster housing
        tub = tub.cut(cyl(CASTER["base_d"] - 5.6, 30, at=(x, 0, GROUND + 5)))
        cup = (cq.Workplane("XY").circle(CASTER["base_d"] / 2).circle(CASTER["base_d"] / 2 - 2.8).extrude(CASTER["H"] - GROUND + 2)
               .translate((x, 0, GROUND)))
        cup = cup.union(cq.Workplane("XY").circle(CASTER["base_d"] / 2).extrude(2).translate((x, 0, CASTER["H"] + 0.1)))
        tub = tub.union(cup)
    for s in (1, -1):
        y0 = s * (WHEEL_Y - WHEEL_W / 2 - 1 - N20["L"] / 2)
        clamp = box(N20["D"] + 6, 14, AXLE_Z + N20["H"] / 2 + 2 - FLOOR_Z, at=(0, y0, (AXLE_Z + N20["H"] / 2 + 2 + FLOOR_Z) / 2))
        clamp = clamp.cut(box(N20["D"] + 0.4, 16, N20["H"] + 0.4, at=(0, y0, AXLE_Z)))
        tub = tub.union(clamp)
    # lid snap lugs, rear charge port + switch
    for sx in (1, -1):
        for sy in (1, -1):
            tub = tub.union(box(10, 3, 8, at=(sx * (CH_L / 2 - 32), sy * (CH_W / 2 - WALL - 1.5), LID_Z - 4)))
    tub = tub.cut(box(WALL + 2, 12, 7, at=(-CH_L / 2 + WALL / 2, 30, FLOOR_Z + 14)))
    tub = tub.cut(box(WALL + 2, 14, 8, at=(-CH_L / 2 + WALL / 2, -30, FLOOR_Z + 14)))
    return tub


def chassis_lid():
    lid = box(CH_L, CH_W, LID_T, at=(0, 0, LID_Z + LID_T / 2), r=CH_R)
    lid = lid.cut(cyl(BRG["OD"] + 0.3, LID_T + 1, at=(TT_X, 0, LID_Z + LID_T / 2)))
    collar = (cq.Workplane("XY").circle(BRG["OD"] / 2 + 4).circle(BRG["OD"] / 2 + 0.15).extrude(BRG["T"])
              .translate((TT_X, 0, LID_Z + LID_T)))
    lid = lid.union(collar)
    lid = lid.cut(box(4, 50, LID_T + 1, at=(CH_L / 2 - 20, 0, LID_Z + LID_T / 2)))        # status light slot
    for i in range(6):                                                                    # vents over the drivers
        lid = lid.cut(box(3, 56, LID_T + 1, at=(-CH_L / 2 + 26 + i * 8, 0, LID_Z + LID_T / 2)))
    return lid


def turntable_block():
    hub = cyl(BRG["ID"] - 0.2, BRG["T"] + 3, at=(TT_X, 0, LID_Z + LID_T + (BRG["T"] + 3) / 2 - 2))
    plate = cyl(2 * PLATE_R, PLATE_T, at=(TT_X, 0, PLATE_Z + PLATE_T / 2))
    blk = box(BLK_X, BLK_Y, BLK_H, at=(TT_X, 0, PLATE_Z + PLATE_T + BLK_H / 2), r=8)
    try:
        blk = blk.faces(">Z").edges().fillet(10)
    except Exception:
        pass
    part = hub.union(plate).union(blk)
    # internal bay for the two STS3215 + cable path through the hollow hub
    part = part.cut(box(BLK_X - 2 * WALL, BLK_Y - 2 * WALL, BLK_H - WALL, at=(TT_X, 0, PLATE_Z + PLATE_T + (BLK_H - WALL) / 2 + 0.01)))
    part = part.cut(cyl(18, 40, at=(TT_X, 0, LID_Z + 6)))
    # output bosses through the side walls
    for s in (1, -1):
        part = part.cut(cyl(STS["hub_d"] + 1, WALL + 2, at=(TT_X, s * (BLK_Y / 2 - WALL / 2), SA_Z), axis="Y"))
    # horn interface (yaw horn bolts to hub underside) = 4 x M3
    for a in range(4):
        part = part.cut(cyl(3.2, 8, at=(TT_X + 11 * math.cos(a * math.pi / 2), 11 * math.sin(a * math.pi / 2), LID_Z + 1)))
    return part


def block_cover():
    """Removable rear cover of the shoulder block (access to the two servos), 2 x M3."""
    return box(WALL, BLK_Y - 20, BLK_H - 16, at=(TT_X - BLK_X / 2 - WALL / 2 - 0.2, 0, PLATE_Z + PLATE_T + BLK_H / 2), r=0)


def link_shell(length, width, depth, end_r, bore1=8.2):
    """Hollow tapered link along +X from origin, pivots at 0 and length (axes along Y)."""
    prof = (cq.Workplane("XZ").circle(end_r).extrude(width / 2, both=True)
            .union(cq.Workplane("XZ").center(length, 0).circle(end_r * 0.85).extrude(width / 2, both=True))
            .union(cq.Workplane("XZ").polyline([(0, -depth / 2), (length, -depth * 0.85 / 2), (length, depth * 0.85 / 2), (0, depth / 2)]).close().extrude(width / 2, both=True)))
    try:
        prof = prof.edges("not |Y").fillet(2.0)
    except Exception:
        pass
    core = cq.Workplane("XZ").center(length / 2, 0).rect(length - 2 * end_r, depth * 0.85 - 2 * WALL).extrude(width / 2 - WALL, both=True)
    prof = prof.cut(core)
    prof = prof.cut(cq.Workplane("XZ").circle(4.1).extrude(width, both=True))                       # pivot bore 8 mm pin
    prof = prof.cut(cq.Workplane("XZ").center(length, 0).circle(bore1 / 2).extrude(width, both=True))
    return prof


def pose(shoulder_deg=50.0, elbow_deg=-30.0):
    sx, sz = TT_X, SA_Z
    ex, ez = sx + L1 * math.cos(math.radians(shoulder_deg)), sz + L1 * math.sin(math.radians(shoulder_deg))
    wx, wz = ex + L2 * math.cos(math.radians(elbow_deg)), ez + L2 * math.sin(math.radians(elbow_deg))
    return (sx, sz), (ex, ez), (wx, wz)


def arm_parts(shoulder_deg=50.0, elbow_deg=-30.0):
    (sx, sz), (ex, ez), (wx, wz) = pose(shoulder_deg, elbow_deg)
    p = {}
    ua = link_shell(L1, 20, 24, 15, bore1=16.4).cut(cq.Workplane("XZ").circle(STS["hub_d"] / 2 + 0.3).extrude(-3).translate((0, -7, 0)))
    p["upper_arm"] = ua.rotate((0, 0, 0), (0, 1, 0), -shoulder_deg).translate((sx, ARM_Y, sz))
    # forearm on the centreline, with an elbow cross-tube that reaches both side planes
    fa = link_shell(L2, 22, 22, 13)
    tube = cq.Workplane("XZ").circle(8).circle(4.1).extrude(ARM_Y, both=True)
    fa = fa.union(tube)
    crank = cq.Workplane("XZ").polyline([(0, -5), (-CRANK, -4), (-CRANK, 4), (0, 5)]).close().extrude(3).translate((0, -ARM_Y + 3, 0))
    fa = fa.union(crank).union(cq.Workplane("XZ").center(-CRANK, 0).circle(5).extrude(3).translate((0, -ARM_Y + 3, 0)))
    p["forearm"] = fa.rotate((0, 0, 0), (0, 1, 0), -elbow_deg).translate((ex, 0, ez))
    # elbow crank at the shoulder (on the elbow servo horn) + drive rod
    ca = math.radians(elbow_deg + 180)
    c0 = (sx + CRANK * math.cos(ca), sz + CRANK * math.sin(ca))
    c1 = (ex + CRANK * math.cos(ca), ez + CRANK * math.sin(ca))
    sc = (cq.Workplane("XZ").circle(STS["hub_d"] / 2 + 3).extrude(3)
          .union(cq.Workplane("XZ").polyline([(0, -6), (CRANK, -4), (CRANK, 4), (0, 6)]).close().extrude(3))
          .union(cq.Workplane("XZ").center(CRANK, 0).circle(5).extrude(3)))
    p["elbow_crank"] = sc.rotate((0, 0, 0), (0, 1, 0), -(elbow_deg + 180)).translate((sx, -ARM_Y + 6, sz))
    rl = math.dist(c0, c1); ra = math.degrees(math.atan2(c1[1] - c0[1], c1[0] - c0[0]))
    rod = (cq.Workplane("XZ").circle(5).circle(2).extrude(3, both=True)
           .union(cq.Workplane("XZ").center(rl, 0).circle(5).circle(2).extrude(3, both=True))
           .union(cq.Workplane("XZ").center(rl / 2, 0).rect(rl - 8, 6).extrude(3, both=True)))
    p["drive_rod"] = rod.rotate((0, 0, 0), (0, 1, 0), -ra).translate((c0[0], -ARM_Y - 2, c0[1]))
    # wrist housing + gripper
    a = math.radians(elbow_deg)
    WO = 13.0   # wrist offset beyond the forearm end lobe
    wrist = box(30, 26, 26, at=(14 + WO, 0, 0), r=5)
    wrist = wrist.cut(box(SCS["L"] + 0.6, SCS["W"] + 0.6, SCS["H"] + 0.4, at=(14 + WO, 0, 0)))
    gb = box(24, 34, 18, at=(42 + WO, 0, 0), r=5)
    gb = gb.cut(box(SCS["W"] + 0.6, SCS["L"] + 0.6, 12.4, at=(42 + WO, 0, 0)))
    p["wrist_gripper"] = wrist.union(gb).rotate((0, 0, 0), (0, 1, 0), -elbow_deg).translate((wx, 0, wz))
    for s, n in ((1, "a"), (-1, "b")):
        f = (cq.Workplane("XY").polyline([(0, 0), (34, 2), (34, 6), (0, 12)]).close().extrude(6, both=True)
             .cut(cq.Workplane("XY").polyline([(4, 3), (29, 4), (4, 9)]).close().extrude(7, both=True)))
        for i in range(3):
            f = f.union(box(1.2, 6 - i * 1.4, 12, at=(9 + i * 7, 6 - i * 0.2, 0)))
        f = f.translate((54 + WO, 0, 0)).mirror("XZ") if s < 0 else f.translate((54 + WO, 0, 0))
        f = f.translate((0, s * 3, 0))
        p[f"finger_{n}"] = f.rotate((0, 0, 0), (0, 1, 0), -elbow_deg).translate((wx, 0, wz))
    # wrist + gripper micro servos (components)
    comp = {"servo_wrist": box(SCS["L"], SCS["W"], SCS["H"], at=(14 + WO, 0, 0)).rotate((0, 0, 0), (0, 1, 0), -elbow_deg).translate((wx, 0, wz)),
            "servo_gripper": box(SCS["W"], SCS["L"], 12, at=(42 + WO, 0, 0)).rotate((0, 0, 0), (0, 1, 0), -elbow_deg).translate((wx, 0, wz))}
    return p, comp


def wheels():
    out = {}
    for s, n in ((1, "l"), (-1, "r")):
        hub = cq.Workplane("XZ").circle(WHEEL_D / 2 - 5).circle(1.6).extrude(WHEEL_W / 2, both=True)
        for k in range(5):
            hub = hub.cut(cq.Workplane("XZ").center(17 * math.cos(k * 2 * math.pi / 5), 17 * math.sin(k * 2 * math.pi / 5)).circle(5).extrude(WHEEL_W, both=True))
        tyre = cq.Workplane("XZ").circle(WHEEL_D / 2).circle(WHEEL_D / 2 - 5).extrude(WHEEL_W / 2, both=True)
        out[f"wheel_hub_{n}"] = hub.translate((0, s * WHEEL_Y, AXLE_Z))
        out[f"tyre_{n}"] = tyre.translate((0, s * WHEEL_Y, AXLE_Z))
    return out


def build(shoulder_deg=50.0, elbow_deg=-30.0):
    printed = {"chassis_tub": chassis_tub(), "chassis_lid": chassis_lid(), "turntable_block": turntable_block(), "block_cover": block_cover()}
    arm, arm_comp = arm_parts(shoulder_deg, elbow_deg)
    printed.update(arm)
    printed.update(wheels())
    comps = components()
    comps.update(arm_comp)
    return printed, comps


if __name__ == "__main__":
    out = Path(__file__).resolve().parent.parent / "exports_detailed"; out.mkdir(exist_ok=True)
    printed, comps = build()
    asm = cq.Assembly()
    for k, v in {**printed, **comps}.items():
        asm.add(v, name=k)
    asm.export(str(out / "robot_v2_detailed.step"))
    for k, v in printed.items():
        cq.exporters.export(v, str(out / f"{k}.stl"), tolerance=0.08, angularTolerance=0.15)
    for k, v in printed.items():
        print(f"printed {k:16s} {v.val().Volume() / 1000:7.1f} cm^3")
    print("components:", ", ".join(comps))
