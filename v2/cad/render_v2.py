"""Render the v2 assembly (matplotlib, flat shading) in the utilitarian colour scheme."""
import sys
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d.art3d import Poly3DCollection

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import robot_v2 as rv

BODY = np.array([0.80, 0.82, 0.84])     # warm light grey (matte PETG)
DARK = np.array([0.20, 0.22, 0.25])     # charcoal (joints, tyres, lid)
ACCENT = np.array([0.96, 0.45, 0.10])   # safety orange: functional accent only
RESIN = np.array([0.30, 0.55, 0.85])    # SLA fingers
COL = {"chassis_tub": BODY, "chassis_lid": DARK, "turntable": BODY, "upper_arm": BODY, "forearm": BODY,
       "drive_rod": ACCENT, "gripper_body": DARK, "finger_0": RESIN, "finger_1": RESIN, "wheel_0": DARK, "wheel_1": DARK}


def tris(wp, tol=0.25):
    v, t = wp.val().tessellate(tol, 0.3)
    v = np.array([(p.x, p.y, p.z) for p in v]); return v[np.array(t)]


def shade(T, base, light=np.array([0.45, -0.6, 0.75])):
    n = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); n /= (np.linalg.norm(n, axis=1, keepdims=True) + 1e-9)
    k = np.clip(np.abs(n @ (light / np.linalg.norm(light))), 0, 1)[:, None]
    c = base * (0.42 + 0.58 * k); return np.clip(np.hstack([c, np.ones((len(c), 1))]), 0, 1)


def render(parts, path, elev, azim, size=(11, 8.5)):
    fig = plt.figure(figsize=size, dpi=150); ax = fig.add_subplot(projection="3d")
    Ts, Cs = [], []
    import cadquery as cq
    for name, wp in parts.items():
        if name.startswith("wheel"):  # only the part below the skirt is visible; avoids sort artefacts
            wp = wp.intersect(cq.Workplane("XY").rect(1000, 1000).extrude(rv.GROUND + 1.5))
        T = tris(wp); Ts.append(T); Cs.append(shade(T, COL.get(name, BODY)))
    T = np.concatenate(Ts); Cc = np.concatenate(Cs)
    ax.add_collection3d(Poly3DCollection(T, facecolors=Cc, edgecolors="none"))  # one collection: per-face depth sort
    V = T.reshape(-1, 3); mn, mx = V.min(0), V.max(0); c = (mn + mx) / 2; ext = (mx - mn) / 2 * 1.08
    ax.set_xlim(c[0] - ext[0], c[0] + ext[0]); ax.set_ylim(c[1] - ext[1], c[1] + ext[1]); ax.set_zlim(c[2] - ext[2], c[2] + ext[2])
    ax.set_box_aspect(tuple(2 * ext)); ax.view_init(elev, azim); ax.set_axis_off()
    fig.subplots_adjust(left=0, right=1, top=1, bottom=0)
    fig.savefig(path, facecolor="white"); plt.close(fig)


if __name__ == "__main__":
    out = HERE.parent / "renders"; out.mkdir(exist_ok=True)
    parts, _ = rv.build()
    render(parts, out / "v2_hero.png", 18, -55)
    render(parts, out / "v2_side.png", 0, -90)
    parts2, _ = rv.build(shoulder_deg=80, elbow_deg=10)
    render(parts2, out / "v2_reach_up.png", 18, -35)
    print("renders saved")
