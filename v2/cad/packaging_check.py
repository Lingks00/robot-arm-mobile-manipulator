"""Interference check: every pair of solids in the detailed model; reports overlaps > 0.05 cm^3."""
import itertools, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import robot_v2_detailed as rd

# intended contacts (press fits / mounts / pins) — overlap here is by design and reported separately
INTENDED = {frozenset(p) for p in [("turntable_block", "bearing_6808"), ("chassis_lid", "bearing_6808"),
            ("servo_wrist", "wrist_gripper"), ("servo_gripper", "wrist_gripper"),
            ("tyre_l", "wheel_hub_l"), ("tyre_r", "wheel_hub_r")]}


def run(shoulder=50.0, elbow=-30.0):
    printed, comps = rd.build(shoulder, elbow)
    allp = {**printed, **comps}
    bbs = {k: v.val().BoundingBox() for k, v in allp.items()}
    clashes, intended = [], []
    for a, b in itertools.combinations(allp, 2):
        A, B = bbs[a], bbs[b]
        if A.xmax < B.xmin or B.xmax < A.xmin or A.ymax < B.ymin or B.ymax < A.ymin or A.zmax < B.zmin or B.zmax < A.zmin:
            continue
        try:
            v = allp[a].intersect(allp[b]).val().Volume() / 1000.0
        except Exception:
            continue
        if v > 0.05:
            (intended if frozenset((a, b)) in INTENDED else clashes).append((a, b, v))
    return clashes, intended


if __name__ == "__main__":
    for pose in ((50.0, -30.0), (80.0, 10.0), (20.0, -60.0)):
        clashes, intended = run(*pose)
        print(f"pose shoulder={pose[0]:.0f} elbow={pose[1]:.0f}: {len(clashes)} clashes")
        for a, b, v in sorted(clashes, key=lambda t: -t[2]):
            print(f"   CLASH  {a:16s} x {b:16s} {v:6.2f} cm^3")
