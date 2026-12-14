"""PyVista renders of the detailed v2 model: hero, x-ray (components visible), exploded view."""
import sys
from pathlib import Path
import numpy as np
import pyvista as pv

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import robot_v2_detailed as rd

OUT = HERE.parent / "renders"; OUT.mkdir(exist_ok=True)
BODY, CHAR, ACCENT, RESIN = "#d4d6d9", "#2b2f36", "#f2711c", "#4f86c6"
COMP = {"servo": "#1f2937", "motor": "#c9a227", "battery": "#2f9e44", "esp32": "#1d4ed8", "bus_driver": "#0e7490",
        "drv8833": "#b91c1c", "buck": "#7c3aed", "caster": "#9ca3af", "bearing": "#a8b0ba"}
PRINT_COL = {"chassis_tub": BODY, "chassis_lid": CHAR, "turntable_block": BODY, "block_cover": BODY, "upper_arm": BODY,
             "forearm": BODY, "elbow_crank": CHAR, "drive_rod": ACCENT, "wrist_gripper": CHAR, "finger_a": RESIN, "finger_b": RESIN,
             "wheel_hub_l": CHAR, "wheel_hub_r": CHAR, "tyre_l": "#111111", "tyre_r": "#111111"}


def to_pv(wp, tol=0.15):
    v, t = wp.val().tessellate(tol, 0.2)
    pts = np.array([(p.x, p.y, p.z) for p in v]); faces = np.hstack([np.full((len(t), 1), 3), np.array(t)]).ravel()
    return pv.PolyData(pts, faces).compute_normals(split_vertices=True, feature_angle=35)


def comp_colour(name):
    for k, c in COMP.items():
        if name.startswith(k) or k in name:
            return c
    return "#444"


def plotter(size=(1600, 1100)):
    pl = pv.Plotter(off_screen=True, window_size=size, lighting="none")
    pl.set_background("#f7f7f8", top="#ffffff")
    pl.add_light(pv.Light(position=(300, -400, 600), focal_point=(0, 0, 80), intensity=0.85))
    pl.add_light(pv.Light(position=(-400, 300, 300), focal_point=(0, 0, 80), intensity=0.35))
    pl.add_light(pv.Light(light_type="headlight", intensity=0.25))
    floor = pv.Plane(center=(20, 0, -0.2), direction=(0, 0, 1), i_size=900, j_size=900)
    pl.add_mesh(floor, color="#eceef1", ambient=0.3, diffuse=0.6)
    return pl


def add(pl, mesh, color, opacity=1.0, spec=0.25):
    pl.add_mesh(mesh, color=color, opacity=opacity, smooth_shading=True, specular=spec, specular_power=25, ambient=0.18, diffuse=0.85)


CAM_HERO = [(430, -520, 330), (60, 0, 95), (0, 0, 1)]


def hero(printed, comps, path):
    pl = plotter()
    for k, w in printed.items():
        add(pl, to_pv(w), PRINT_COL.get(k, BODY))
    pl.camera_position = CAM_HERO
    pl.enable_anti_aliasing("ssaa")
    pl.screenshot(str(path)); pl.close()


def xray(printed, comps, path):
    pl = plotter()
    shells = {"chassis_tub", "chassis_lid", "turntable_block", "block_cover", "wrist_gripper"}
    for k, w in printed.items():
        if k in shells:
            add(pl, to_pv(w), PRINT_COL.get(k, BODY), opacity=0.18, spec=0.0)
        else:
            add(pl, to_pv(w), PRINT_COL.get(k, BODY))
    for k, w in comps.items():
        add(pl, to_pv(w), comp_colour(k), spec=0.4)
    labels = {"servo_yaw": "STS3215 base yaw", "servo_shoulder": "STS3215 shoulder", "servo_elbow": "STS3215 elbow", "battery": "2S 18650 (counterweight)",
              "esp32": "ESP32", "bus_driver": "bus-servo driver", "drv8833": "DRV8833", "buck": "5 V buck", "motor_l": "N20 motor",
              "bearing_6808": "6808 bearing", "servo_wrist": "SCS0009 wrist", "caster_f": "ball caster"}
    pts, txt = [], []
    for k, lab in labels.items():
        bb = comps[k].val().BoundingBox(); pts.append(((bb.xmin + bb.xmax) / 2, (bb.ymin + bb.ymax) / 2, bb.zmax)); txt.append(lab)
    pl.add_point_labels(np.array(pts), txt, font_size=15, point_size=8, point_color="#f2711c", text_color="#111827",
                        shape_color="white", shape_opacity=0.85, always_visible=True)
    pl.camera_position = [(380, -460, 420), (20, 0, 60), (0, 0, 1)]
    pl.enable_anti_aliasing("ssaa")
    pl.screenshot(str(path)); pl.close()


def exploded(printed, comps, path):
    pl = plotter((1600, 1300))
    lift = {"chassis_tub": 0, "chassis_lid": 70, "bearing_6808": 95, "turntable_block": 125, "block_cover": 125,
            "servo_shoulder": 125, "servo_elbow": 125, "upper_arm": 175, "forearm": 205, "elbow_crank": 175, "drive_rod": 175,
            "wrist_gripper": 235, "finger_a": 245, "finger_b": 245, "servo_wrist": 235, "servo_gripper": 235}
    side = {"block_cover": (-45, 0, 0), "servo_shoulder": (0, 40, 0), "servo_elbow": (0, -40, 0)}
    for k, w in {**printed, **comps}.items():
        dz = lift.get(k, 0); dx, dy, _ = side.get(k, (0, 0, 0))
        m = to_pv(w).translate((dx, dy, dz), inplace=False)
        col = PRINT_COL.get(k) or comp_colour(k)
        add(pl, m, col)
    pl.camera_position = [(700, -820, 640), (70, 0, 200), (0, 0, 1)]
    pl.enable_anti_aliasing("ssaa")
    pl.screenshot(str(path)); pl.close()


if __name__ == "__main__":
    printed, comps = rd.build(50.0, -30.0)
    hero(printed, comps, OUT / "v2d_hero.png")
    xray(printed, comps, OUT / "v2d_xray.png")
    exploded(printed, comps, OUT / "v2d_exploded.png")
    p2, c2 = rd.build(80.0, 15.0)
    hero(p2, c2, OUT / "v2d_reach_up.png")
    print("renders done")
