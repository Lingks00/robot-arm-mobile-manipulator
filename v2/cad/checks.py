"""
v2 engineering checks: servo torque margins and tipping stability (worst case, arm horizontal).
Masses: printed parts from CAD volume x PETG 1.27 g/cm3 x infill factor; bought parts from typical datasheets.
Edit the numbers below as you weigh real parts.
"""
import robot_v2 as rv

PETG, INFILL = 1.27, 0.5
vol = {"upper_arm": 48.5, "forearm": 42.6, "gripper_body": 23.7}   # cm^3, from robot_v2.py output
m = {k: v * PETG * INFILL for k, v in vol.items()}
M_SCS, M_STS, PAYLOAD = 13.0, 55.0, 50.0       # g
STALL = {"STS3215": 19.0, "SCS0009": 2.3}       # kg.cm at 7.4 V / 6 V (conservative datasheet values)
L1, L2 = rv.L1 / 10, rv.L2 / 10                 # cm
tip = m["gripper_body"] + 2 * M_SCS + 6          # gripper body + wrist & gripper servos + SLA fingers

shoulder = m["upper_arm"] * L1 / 2 + m["forearm"] * (L1 + L2 / 2) + tip * (L1 + L2 + 2) + PAYLOAD * (L1 + L2 + 4)
elbow = m["forearm"] * L2 / 2 + tip * (L2 + 2) + PAYLOAD * (L2 + 4)
wrist = (tip - M_SCS) * 2 + PAYLOAD * 4
print("Torque (arm horizontal, 50 g payload)")
for name, t, servo in (("shoulder", shoulder, "STS3215"), ("elbow", elbow, "STS3215"), ("wrist", wrist, "SCS0009")):
    print(f"  {name:8s} {t / 1000:5.2f} kg.cm  = {100 * t / 1000 / STALL[servo]:4.0f} % of {servo} stall")

# ---- tipping (mm, g). Support: wheels at axle x=0, y=+-wy; ball casters at x=+-cx, y=0 (diamond) ----
wy = rv.CH_W / 2 - rv.WALL - 1 - rv.WHEEL_W / 2
cx = rv.CH_L / 2 - 20
base = {"chassis+lid": (170, 0), "turntable": (66, rv.TT_X), "3x STS3215": (3 * M_STS, rv.TT_X), "2x N20 + wheels": (80, 0),
        "battery 2x18650": (105, -60), "electronics": (25, 40), "casters": (10, 0)}
mb = sum(v[0] for v in base.values()); xb = sum(v[0] * v[1] for v in base.values()) / mb
arm = [(m["upper_arm"], L1 * 5), (m["forearm"], L1 * 10 + L2 * 5), (tip, (L1 + L2) * 10 + 20), (PAYLOAD, (L1 + L2) * 10 + 40)]

def margin(edge):          # edge distance from the turntable axis along the reach direction
    over = sum(mi * max(0.0, r - edge) for mi, r in arm)
    rest = mb * edge + sum(mi * max(0.0, edge - r) for mi, r in arm)
    return rest / over if over else float("inf")

fwd_edge = cx - rv.TT_X                                  # front caster
side_edge = wy * (1 - abs(rv.TT_X) / cx)                 # diamond edge abeam the turntable
print(f"Base mass {mb:.0f} g, base CoM x = {xb:.0f} mm; arm + payload {sum(a[0] for a in arm):.0f} g")
print(f"Tipping safety factor, reaching forward : {margin(fwd_edge):.1f}")
print(f"Tipping safety factor, reaching sideways: {margin(side_edge):.1f}")
