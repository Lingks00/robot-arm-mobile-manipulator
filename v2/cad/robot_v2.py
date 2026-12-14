"""
Mobile Robot Arm v2: parametric CadQuery model (concept).

Design direction (ÆRGO+ lenses: parts & assembly, manufacturing, form,
emotion, ergonomics, biomimicry for balance):
  * Enclosed chassis tub + lid; nothing electronic is exposed.
  * Turntable on a 6808 thin-section bearing (40 x 52 x 7 mm) instead of
    rotating on a servo horn.
  * Shoulder AND elbow servos live at the base (muscles near the trunk);
    the forearm is driven through a parallelogram rod (the tendon), so the
    arm's moving mass is small and the robot's centre of mass stays low.
  * Battery at the rear as counterweight.
  * One daisy-chained bus cable (STS3215 / SCS0009 servos).
  * FDM (PETG) for shells and links; SLA resin for gripper fingers.

Units: mm. Frame: X forward, Y left, Z up, origin at floor under chassis centre.
Run:  python robot_v2.py   -> STEP/STL per part in ../exports
"""
from pathlib import Path
import math
import cadquery as cq

# ---------------- bought parts (check your supplier's drawings) ----------------
STS = dict(L=45.2, W=24.7, H=35.0, shaft_off=10.0)   # STS3215 bus servo body, shaft offset from one end
SCS = dict(L=23.2, W=12.1, H=25.2)                   # SCS0009 micro bus servo (wrist, gripper)
BRG = dict(ID=40.0, OD=52.0, T=7.0)                  # 6808-2RS bearing
WHEEL_D, WHEEL_W = 64.0, 22.0                        # printed hub + TPU tyre on N20 motor
CASTER_D = 15.0                                      # ball caster

# ---------------- chassis ----------------
CH_L, CH_W, CH_H = 190.0, 150.0, 58.0
CH_R = 22.0          # plan-view corner radius (the one fillet family: 22 / 6 / 2)
WALL = 2.4
GROUND = 8.0         # chassis underside above floor
LID_T = 3.0
TT_X = 0.0           # turntable centre on the wheel axle (best sideways stability, see checks.py)

# ---------------- arm ----------------
L1, L2 = 120.0, 120.0       # upper arm, forearm (joint to joint)
LINK_W, LINK_D = 26.0, 22.0 # link section: width (Y) x depth
TOWER_H = 62.0              # shoulder axis height above turntable top


def rounded_box(l, w, h, r_plan, r_edge=0.0):
    b = cq.Workplane("XY").rect(l, w).extrude(h).edges("|Z").fillet(r_plan)
    if r_edge:
        try:
            b = b.faces(">Z").edges().fillet(r_edge)
        except Exception:
            pass
    return b


def chassis_tub():
    outer = rounded_box(CH_L, CH_W, CH_H - LID_T, CH_R)
    try:
        outer = outer.faces("<Z").edges().fillet(6)
    except Exception:
        pass
    inner = cq.Workplane("XY").workplane(offset=WALL).rect(CH_L - 2 * WALL, CH_W - 2 * WALL).extrude(CH_H).edges("|Z").fillet(CH_R - WALL)
    tub = outer.cut(inner)
    # wheel wells: open through the FLOOR only; the side skin stays continuous and hides the wheels
    for s in (1, -1):
        yc = s * (CH_W / 2 - WALL - 1 - WHEEL_W / 2)
        well = cq.Workplane("XY").workplane(offset=-1).center(0, yc).rect(WHEEL_D + 6, WHEEL_W + 4).extrude(WALL + 2)
        tub = tub.cut(well)
    # internal ribs: battery bay (rear), electronics bay (front)
    for x in (-35.0, 40.0):
        rib = cq.Workplane("XY").workplane(offset=WALL).center(x, 0).rect(WALL, CH_W - 2 * WALL - 2 * (WHEEL_W + 8)).extrude(22)
        tub = tub.union(rib)
    # snap-fit lugs for the lid (4 corners)
    for sx in (1, -1):
        for sy in (1, -1):
            lug = cq.Workplane("XY").workplane(offset=CH_H - LID_T - 8).center(sx * (CH_L / 2 - 30), sy * (CH_W / 2 - WALL - 1.5)).rect(10, 3).extrude(8)
            tub = tub.union(lug)
    # charge port + switch window at rear
    tub = tub.cut(cq.Workplane("YZ").workplane(offset=-CH_L / 2 - 1).center(25, 20).rect(14, 8).extrude(WALL + 2))
    return tub.translate((0, 0, GROUND))


def chassis_lid():
    lid = rounded_box(CH_L, CH_W, LID_T, CH_R)
    lid = lid.cut(cq.Workplane("XY").center(TT_X, 0).circle(BRG["OD"] / 2 + 0.2).extrude(LID_T))
    # bearing seat ring (raised collar holds the 6808 outer race)
    collar = cq.Workplane("XY").workplane(offset=LID_T).center(TT_X, 0).circle(BRG["OD"] / 2 + 4).circle(BRG["OD"] / 2 + 0.15).extrude(BRG["T"])
    lid = lid.union(collar)
    # status light slot (front) and vent rhythm (repeated slots: rhythm, not decoration)
    lid = lid.cut(cq.Workplane("XY").center(CH_L / 2 - 22, 0).rect(4, 50).extrude(LID_T))
    for i in range(5):
        lid = lid.cut(cq.Workplane("XY").center(-CH_L / 2 + 28 + i * 9, 0).rect(3, 60).extrude(LID_T))
    try:
        lid = lid.faces(">Z").edges("not %CIRCLE").fillet(1.2)
    except Exception:
        pass
    return lid.translate((0, 0, GROUND + CH_H - LID_T))


def turntable():
    z0 = GROUND + CH_H
    hub = cq.Workplane("XY").workplane(offset=z0 - 1).center(TT_X, 0).circle(BRG["ID"] / 2 - 0.1).extrude(BRG["T"] + 2)
    plate = cq.Workplane("XY").workplane(offset=z0 + BRG["T"] + 1).center(TT_X, 0).circle(BRG["OD"] / 2 + 10).extrude(6)
    # shoulder tower: an enclosed box that houses BOTH arm servos side by side
    tw_l, tw_w = 58.0, 2 * STS["W"] + 3 * WALL + 6
    tower = (cq.Workplane("XY").workplane(offset=z0 + BRG["T"] + 7).center(TT_X, 0)
             .rect(tw_l, tw_w).extrude(TOWER_H).edges("|Z").fillet(6))
    try:
        tower = tower.faces(">Z").edges().fillet(10)
    except Exception:
        pass
    tt = hub.union(plate).union(tower)
    # hollow tower: bay for the shoulder + elbow STS3215 servos, closed by a printed side cover
    bay = (cq.Workplane("XY").workplane(offset=z0 + BRG["T"] + 7 + WALL).center(TT_X, 0)
           .rect(tw_l - 2 * WALL, tw_w - 2 * WALL).extrude(TOWER_H - 2 * WALL).edges("|Z").fillet(3))
    tt = tt.cut(bay)
    # cable pass-through (hollow axis)
    tt = tt.cut(cq.Workplane("XY").workplane(offset=z0 - 2).center(TT_X, 0).circle(9).extrude(BRG["T"] + 12))
    return tt


def shoulder_axis():
    return (TT_X, 0.0, GROUND + CH_H + BRG["T"] + 7 + TOWER_H - 14)


def link(length, w=LINK_W, d=LINK_D, end_r=None, rear_ext=0.0):
    """Enclosed link: stadium side profile with rounded edges, hollow core (printed with a seam lid)."""
    r = end_r or d / 2 + 4
    prof = (cq.Workplane("XZ").center(0, 0).circle(r).extrude(w / 2, both=True)
            .union(cq.Workplane("XZ").center(length, 0).circle(r * 0.85).extrude(w / 2, both=True))
            .union(cq.Workplane("XZ").polyline([(-rear_ext, -d / 2), (length, -d / 2 * 0.85), (length, d / 2 * 0.85), (-rear_ext, d / 2)]).close().extrude(w / 2, both=True)))
    if rear_ext:
        prof = prof.union(cq.Workplane("XZ").center(-rear_ext, 0).circle(d / 2).extrude(w / 2, both=True))
    try:
        prof = prof.edges("not |Y").fillet(2.0)
    except Exception:
        pass
    core = cq.Workplane("XZ").center(length / 2, 0).rect(length - 2 * r, d - 2 * WALL).extrude(w / 2 - WALL, both=True)
    return prof.cut(core)


def place(wp, angle_deg, origin):
    """Rotate a link built along +X about the Y axis (pitch) then move to origin."""
    return wp.rotate((0, 0, 0), (0, 1, 0), -angle_deg).translate(origin)


def gripper():
    body = rounded_box(34, 30, 24, 6).translate((17, 0, -12))
    fingers = []
    for s in (1, -1):
        # fin-ray finger (SLA): two flexible flanks joined by ribs, curls round objects
        f = (cq.Workplane("XZ").polyline([(0, 0), (38, 3), (38, 7), (0, 14)]).close().extrude(5, both=True)
             .cut(cq.Workplane("XZ").polyline([(4, 3), (32, 4.5), (4, 11)]).close().extrude(6, both=True)))
        for i in range(3):
            f = f.union(cq.Workplane("XZ").center(10 + i * 8, 7.0 - i * 0.3).rect(1.2, 7 - i * 1.5).extrude(5, both=True))
        fingers.append(f.rotate((0, 0, 0), (1, 0, 0), 90).translate((34, s * 9, -7 if s > 0 else 7)).rotate((34, s * 9, 0), (0, 0, 1), -s * 8))
    return body, fingers


def wheels():
    out = []
    for s in (1, -1):
        w = (cq.Workplane("XZ").circle(WHEEL_D / 2).circle(8).extrude(WHEEL_W / 2, both=True))
        w = w.union(cq.Workplane("XZ").circle(WHEEL_D / 2 - 6).circle(WHEEL_D / 2 - 10).extrude(WHEEL_W / 2 + 0.5, both=True))
        out.append(w.translate((0, s * (CH_W / 2 - WALL - 1 - WHEEL_W / 2), WHEEL_D / 2)))
    return out


def build(shoulder_deg=55.0, elbow_deg=-35.0):
    parts = {}
    parts["chassis_tub"] = chassis_tub()
    parts["chassis_lid"] = chassis_lid()
    parts["turntable"] = turntable()
    sx, sy, sz = shoulder_axis()
    ua = place(link(L1, rear_ext=0), shoulder_deg, (sx, 0, sz))
    parts["upper_arm"] = ua
    ex = sx + L1 * math.cos(math.radians(shoulder_deg)); ez = sz + L1 * math.sin(math.radians(shoulder_deg))
    fa = place(link(L2, w=LINK_W - 4, d=LINK_D - 3, rear_ext=22), elbow_deg, (ex, 0, ez))
    parts["forearm"] = fa
    # parallelogram drive rod (outboard, enclosed in a slim sleeve) from the elbow crank at the shoulder
    crank = 22.0
    a_rear = math.radians(elbow_deg + 180)
    p0 = (sx + crank * math.cos(a_rear), sz + crank * math.sin(a_rear))
    p1 = (ex + crank * math.cos(a_rear), ez + crank * math.sin(a_rear))
    rod_len = math.dist(p0, p1); rod_ang = math.degrees(math.atan2(p1[1] - p0[1], p1[0] - p0[0]))
    rod = (cq.Workplane("XZ").center(0, 0).circle(5).extrude(3, both=True)
           .union(cq.Workplane("XZ").center(rod_len, 0).circle(5).extrude(3, both=True))
           .union(cq.Workplane("XZ").center(rod_len / 2, 0).rect(rod_len, 6).extrude(3, both=True)))
    parts["drive_rod"] = place(rod, rod_ang, (p0[0], LINK_W / 2 + 6, p0[1]))
    wx = ex + L2 * math.cos(math.radians(elbow_deg)); wz = ez + L2 * math.sin(math.radians(elbow_deg))
    body, fingers = gripper()
    parts["gripper_body"] = body.translate((wx, 0, wz))
    for i, f in enumerate(fingers):
        parts[f"finger_{i}"] = f.translate((wx, 0, wz))
    for i, w in enumerate(wheels()):
        parts[f"wheel_{i}"] = w
    return parts, (wx, wz)


if __name__ == "__main__":
    out = Path(__file__).resolve().parent.parent / "exports"; out.mkdir(exist_ok=True)
    parts, tip = build()
    for name, wp in parts.items():
        cq.exporters.export(wp, str(out / f"{name}.stl"), tolerance=0.1, angularTolerance=0.2)
    asm = cq.Assembly()
    for name, wp in parts.items():
        asm.add(wp, name=name)
    asm.save(str(out / "robot_v2_assembly.step"))
    vols = {k: v.val().Volume() / 1000 for k, v in parts.items()}
    for k, v in vols.items():
        print(f"{k:14s} {v:7.1f} cm^3")
    print("gripper tip (x, z):", tuple(round(t) for t in tip))
