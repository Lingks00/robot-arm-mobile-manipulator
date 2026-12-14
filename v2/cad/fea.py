"""
Linear-static FEA of the most loaded printed parts (gmsh tetra mesh + scikit-fem P2 elements),
von Mises colour plots rendered with PyVista.

Material: PETG, E = 2100 MPa, nu = 0.38, yield ~ 50 MPa. For FDM we derate to an
allowable of 25 MPa (weakest, across-layer direction). Units: mm, N, MPa.
Loads include a x3 dynamic / impact factor on the worst static case (arm horizontal, 50 g payload).
"""
import sys
from pathlib import Path
import numpy as np
import gmsh
import cadquery as cq
from skfem import MeshTet, Basis, FacetBasis, ElementVector, ElementTetP2, ElementTetP1, asm, solve, condense, LinearForm
from skfem.models.elasticity import linear_elasticity, lame_parameters
from skfem.helpers import sym_grad, dot
import pyvista as pv

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import robot_v2_detailed as rd

E, NU, ALLOW = 2100.0, 0.38, 25.0
OUT = HERE.parent / "fea"; OUT.mkdir(exist_ok=True)


def mesh_part(wp, name, size):
    step = OUT / f"_{name}.step"
    cq.exporters.export(wp, str(step))
    gmsh.initialize(); gmsh.option.setNumber("General.Terminal", 0)
    gmsh.model.occ.importShapes(str(step))
    gmsh.model.occ.healShapes(); gmsh.model.occ.removeAllDuplicates(); gmsh.model.occ.synchronize()
    gmsh.option.setNumber("Mesh.AngleToleranceFacetOverlap", 0.01)
    gmsh.option.setNumber("Mesh.MeshSizeMax", size); gmsh.option.setNumber("Mesh.MeshSizeMin", size / 3)
    gmsh.model.mesh.generate(3)
    tags, xyz, _ = gmsh.model.mesh.getNodes()
    etypes, _, enodes = gmsh.model.mesh.getElements(3)
    gmsh.finalize()
    p = xyz.reshape(-1, 3).T
    idx = {t: i for i, t in enumerate(tags)}
    tets = np.array([idx[n] for n in enodes[list(etypes).index(4)]]).reshape(-1, 4).T
    used = np.unique(tets); remap = -np.ones(p.shape[1], int); remap[used] = np.arange(len(used))
    return MeshTet(p[:, used], remap[tets])


def solve_case(m, fixed_fn, loads):
    """loads: list of (facet_selector_fn, total_force_vector_N)."""
    e = ElementVector(ElementTetP2()); ib = Basis(m, e)
    lam, mu = lame_parameters(E, NU)
    K = asm(linear_elasticity(lam, mu), ib)
    f = np.zeros(ib.N)
    for sel, F in loads:
        facets = m.facets_satisfying(sel, boundaries_only=True)
        fb = FacetBasis(m, e, facets=facets)
        area = float(np.sum(fb.dx))
        t = np.array(F) / area

        @LinearForm
        def trac(v, w):
            return t[0] * v[0] + t[1] * v[1] + t[2] * v[2]
        f += asm(trac, fb)
    D = ib.get_dofs(m.facets_satisfying(fixed_fn, boundaries_only=True)).all()
    u = solve(*condense(K, f, D=D))
    # von Mises at quadrature points -> projected to P1 nodes
    uf = ib.interpolate(u); eps = sym_grad(uf)
    tr = eps[0, 0] + eps[1, 1] + eps[2, 2]
    s = 2 * mu * eps + lam * np.einsum("ij,...->ij...", np.eye(3), tr)
    vm = np.sqrt(0.5 * ((s[0, 0] - s[1, 1]) ** 2 + (s[1, 1] - s[2, 2]) ** 2 + (s[2, 2] - s[0, 0]) ** 2)
                 + 3 * (s[0, 1] ** 2 + s[1, 2] ** 2 + s[2, 0] ** 2))
    ib1 = ib.with_element(ElementTetP1())
    vm_n = ib1.project(vm)
    disp = u[ib.nodal_dofs].T[: m.p.shape[1]]
    return vm_n, disp


def plot(m, vm, disp, title, path, scale, cam):
    grid = pv.UnstructuredGrid({pv.CellType.TETRA: m.t.T}, m.p.T.copy())
    grid.point_data["von Mises [MPa]"] = vm
    warped = grid.copy(); warped.points = grid.points + scale * disp
    pl = pv.Plotter(off_screen=True, window_size=(1400, 900))
    pl.set_background("white")
    pl.add_mesh(grid.extract_surface(algorithm="dataset_surface"), style="wireframe", color="#9ca3af", opacity=0.15, line_width=0.5)
    pl.add_mesh(warped.extract_surface(algorithm="dataset_surface"), scalars="von Mises [MPa]", cmap="turbo", clim=(0, float(vm.max())), smooth_shading=True,
                scalar_bar_args=dict(title=f"von Mises stress [MPa]   peak {vm.max():.2f}  |  FDM allowable {ALLOW:.0f}  |  SF {ALLOW / vm.max():.0f}", color="black", vertical=False, position_x=0.25, width=0.5, n_labels=6))
    pl.add_text(title, font_size=13, color="black")
    pl.camera_position = cam
    pl.screenshot(str(path)); pl.close()


def report(name, vm, disp, F):
    smax = float(vm.max()); dmax = float(np.linalg.norm(disp, axis=1).max())
    print(f"{name:22s} max von Mises {smax:6.2f} MPa | safety factor vs 25 MPa allowable {ALLOW / smax:5.1f} | max deflection {dmax:.3f} mm | load {F}")
    return smax, dmax


if __name__ == "__main__":
    results = {}
    # ---------- Case 1: upper arm, fixed at the shoulder horn, elbow load at the far bore ----------
    ua = rd.link_shell(rd.L1, 20, 24, 15, bore1=16.4)
    m = mesh_part(ua, "upper_arm", 2.2)
    W = 1.30 * 3.0   # forearm + wrist + gripper + payload ~130 g, x3 dynamic factor  -> 3.9 N
    vm, d = solve_case(m,
                       fixed_fn=lambda x: (x[0] ** 2 + x[2] ** 2) < 14.0 ** 2 * 0.5,      # horn/pivot region at the shoulder
                       loads=[(lambda x: (np.abs(x[0] - rd.L1) < 9.5) & (((x[0] - rd.L1) ** 2 + x[2] ** 2) < 9.0 ** 2), (0.0, 0.0, -W))])
    results["upper_arm"] = report("Upper arm", vm, d, f"{W:.1f} N at elbow")
    plot(m, vm, d, f"Upper arm (PETG) | 3.9 N at elbow (x3 dynamic) | max {vm.max():.1f} MPa", OUT / "fea_upper_arm.png", 200,
         [(60, -260, 120), (60, 0, 0), (0, 0, 1)])

    # ---------- Case 2: turntable + shoulder block, fixed at the bearing hub, arm loads at the servo bosses ----------
    # analysis geometry: same block without cosmetic fillets / M3 holes (conservative: sharp corners)
    W_ = rd.WALL
    hub = rd.cyl(rd.BRG["ID"] - 0.2, rd.BRG["T"] + 3, at=(0, 0, -(rd.BRG["T"] + 3) / 2 + 0.01))
    plate = rd.cyl(2 * rd.PLATE_R, rd.PLATE_T, at=(0, 0, rd.PLATE_T / 2))
    blk = rd.box(rd.BLK_X, rd.BLK_Y, rd.BLK_H, at=(0, 0, rd.PLATE_T + rd.BLK_H / 2))
    tb = hub.union(plate).union(blk)
    tb = tb.cut(rd.box(rd.BLK_X - 2 * W_, rd.BLK_Y - 2 * W_, rd.BLK_H - W_, at=(0, 0, rd.PLATE_T + (rd.BLK_H - W_) / 2 + 0.01)))
    tb = tb.cut(rd.cyl(18, 30, at=(0, 0, 0)))
    for s_ in (1, -1):
        tb = tb.cut(rd.cyl(rd.STS["hub_d"] + 1, W_ + 2, at=(0, s_ * (rd.BLK_Y / 2 - W_ / 2), rd.SA_Z - rd.PLATE_Z), axis="Y"))
    m2 = mesh_part(tb, "turntable_block", 3.0)
    sa = rd.SA_Z - rd.PLATE_Z
    Fv = 1.55 * 3.0                       # whole arm + payload ~155 g, x3
    M = 3.3 * 9.81 * 10 * 3.0             # shoulder torque 3.3 kg.cm -> 324 N.mm, x3 = 971 N.mm reacted by the servo case
    r = 14.0                              # couple applied as +/- Fx on bosses above / below the axis
    Fc = M / (2 * r)
    yb = rd.BLK_Y / 2
    near_wall = lambda x, s: np.abs(x[1] - s * yb) < 3.0
    loads = []
    for s in (1, -1):
        loads.append((lambda x, s=s: near_wall(x, s) & ((x[0] ** 2 + (x[2] - sa) ** 2) < 16.0 ** 2) & ((x[0] ** 2 + (x[2] - sa) ** 2) > 10.5 ** 2), (0, 0, -Fv / 2)))
        loads.append((lambda x, s=s: near_wall(x, s) & (np.abs(x[2] - (sa + r)) < 4) & (np.abs(x[0]) < 8), (Fc / 2, 0, 0)))
        loads.append((lambda x, s=s: near_wall(x, s) & (np.abs(x[2] - (sa - r)) < 4) & (np.abs(x[0]) < 8), (-Fc / 2, 0, 0)))
    vm2, d2 = solve_case(m2, fixed_fn=lambda x: (x[2] < -0.5) & ((x[0] ** 2 + x[1] ** 2) > (rd.BRG["ID"] / 2 - 1.5) ** 2), loads=loads)
    results["turntable_block"] = report("Turntable + shoulder blk", vm2, d2, f"{Fv:.1f} N + {M:.0f} N.mm")
    plot(m2, vm2, d2, f"Turntable + shoulder block (PETG) | arm weight + shoulder torque (x3) | max {vm2.max():.1f} MPa",
         OUT / "fea_turntable_block.png", 300, [(-170, -220, 140), (0, 0, 35), (0, 0, 1)])
