<div align="center">

# Mobile Robot Arm: v1 → v2

**A desktop mobile manipulator, from a first CAD design to a refined, enclosed, balanced and validated v2.**

<img src="https://img.shields.io/badge/Fusion%20360-F57C00?style=flat&logo=autodesk&logoColor=white" /> <img src="https://img.shields.io/badge/CadQuery-374151?style=flat" /> <img src="https://img.shields.io/badge/FEA-Gmsh%20%2B%20scikit--fem-2563EB?style=flat" /> <img src="https://img.shields.io/badge/FDM%20%2B%20SLA-7C3AED?style=flat" /> <img src="https://img.shields.io/badge/Mechatronics-059669?style=flat" />

*BEng Mechatronic and Robotic Engineering (v1) · redesigned with [ÆRGO+](https://github.com/Lingks00/aergo-plus) (v2) · by **Lau Ling Kei***

<table>
<tr>
<td width="50%" align="center"><img src="docs/Robot_Arm_Pic_v3.png" alt="v1" /><br/><b>v1</b>: open frame, 5 × SG90 along the arm, Arduino Uno</td>
<td width="50%" align="center"><img src="v2/renders/v2d_hero.png" alt="v2" /><br/><b>v2</b>: enclosed, arm motors at the base, bearing turntable, bus servos</td>
</tr>
</table>

</div>

---

## v1 → v2 at a glance

| | v1 | v2 |
|---|---|---|
| Arm actuation | 3 SG90 servos riding on the arm (shoulder overloaded) | Shoulder and elbow STS3215 **at the base**; parallelogram rod drives the forearm |
| Shoulder load | Far above stall | **17 % of stall** |
| Base rotation | On a servo horn | **6808 bearing** turntable |
| Enclosure | Open frame: plates, boards and wires exposed | **Fully enclosed**: snap-fit lid, wheels behind skirts, one bus cable |
| Screws | 49 in the BOM | ≈ 8 M3 plus the servo screws supplied with the servos |
| Validation | None | **Packaging check (0 clashes)**, **FEA** (safety factors ≈ 43 and 13), torque and tipping checks |
| Manufacturing | FDM plates | FDM PETG shells, TPU tyres, **SLA** fin-ray fingers |

## v2 detailed design

Every bought component is modelled and placed: 3 × STS3215, 2 × SCS0009, a 2S 18650 pack, an ESP32, a bus-servo driver, a DRV8833, a 5 V buck converter, 2 × N20 motors, a 6808 bearing and 2 ball casters. Full write-up: **[v2/README.md](v2/README.md)**.

<table>
<tr>
<td width="50%"><img src="v2/renders/v2d_xray.png" /><br/><sub><b>X-ray</b>: every component inside the enclosure</sub></td>
<td width="50%"><img src="v2/renders/v2d_exploded.png" /><br/><sub><b>Exploded</b>: tub → lid → bearing → turntable block → arm</sub></td>
</tr>
<tr>
<td width="50%"><img src="v2/renders/v2d_reach_up.png" /><br/><sub><b>Reaching up</b>: the parallelogram keeps the gripper level</sub></td>
<td width="50%"><img src="v2/renders/v2_annotated.png" /><br/><sub><b>Annotated side view</b>: what each part does</sub></td>
</tr>
<tr>
<td width="50%"><img src="v2/fea/fea_upper_arm.png" /><br/><sub><b>FEA, upper arm</b>: peak 0.6 MPa, safety factor ≈ 43, deflection 0.08 mm</sub></td>
<td width="50%"><img src="v2/fea/fea_turntable_block.png" /><br/><sub><b>FEA, turntable block</b>: peak 2.0 MPa at the servo boss, safety factor ≈ 13</sub></td>
</tr>
</table>

**Validation summary**
- **Packaging:** all 30 solids intersected in 3 arm poses. The first run found 10 clashes; all are fixed, and the result is **0 clashes**.
- **Stress (FEA):** PETG with a derated FDM allowable of 25 MPa; worst-case loads × 3. Both critical parts have a large margin, so the next iteration can be lighter.
- **Torque:** shoulder 17 %, elbow 9 %, wrist 12 % of stall.
- **Tipping:** safety factor 2.2 forward and 1.6 sideways (turntable on the wheel axle, battery as counterweight).

The parametric model, checks, FEA and renders are in `v2/cad/`. The full assembly STEP for Fusion 360 is `v2/exports_detailed/robot_v2_detailed.step`.

---

## v1 design (original project)

<div align="center">
<img src="docs/Robot_Arm_Pic_v3.png" alt="Labelled CAD assembly" width="760" />
<br/><sub>Labelled Fusion 360 assembly (labels match the parts list below)</sub>
</div>

| Label | Part | Role |
|---|---|---|
| A–E | 5 × SG90 servo motors | Wrist, elbow, shoulder and base-rotation joints |
| K | Gripper | End effector |
| F, J | MM10 DC drive motors + wheels | Mobile base |
| M | L298N motor driver | Drives the DC motors |
| H | Arduino Uno | Controller |
| I | 4 × 1.5 V batteries + holder | Power |
| L | Breadboard | Wiring |
| — | 3D-printed links, base and turntable | Structure |

- **Bill of materials:** 68 components with weight and power budget; estimated cost **£22.54** (see `docs/Price_list_robot_arm.xlsx`).
- **Control logic:** IR distance sensing. The robot drives forward 50 cm, turns 90°, and stops when an obstacle is within 20 cm (flowchart below).
- **Electronics:** Arduino Uno with servo PWM outputs and an L298N H-bridge for the drive motors.

<table>
<tr>
<td><img src="docs/Robot_Arm_links.JPG" /><br/><sub>Arm links</sub></td>
<td><img src="docs/Electronic_Design.png" /><br/><sub>Electronic design</sub></td>
</tr>
<tr>
<td><img src="docs/Robot_Arm_flow_logic.png" width="380" /><br/><sub>Control flowchart</sub></td>
<td><img src="docs/Mechanical_and_electronic_components_and_material_list.JPG" /><br/><sub>Components, weight, power and cost</sub></td>
</tr>
</table>

## Repository structure

```
docs/                 v1: CAD renders, labelled assembly, links, electronics, flowchart, BOM and price list
v2/README.md          v2 design brief, BOM, print guide, assembly steps, validation
v2/cad/               parametric CadQuery models, packaging check, FEA, renders
v2/exports*/          STEP (full assembly) and STL per printed part
v2/renders/, v2/fea/  images
```

## License

© 2022–2026 Lau Ling Kei. All rights reserved. Shared for portfolio viewing only; see [LICENSE](LICENSE).
