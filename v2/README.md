<div align="center">

# Mobile Robot Arm v2

**A refined, fully enclosed desktop mobile manipulator: balanced, easy to build from off-the-shelf parts, and 3D-printed (FDM + SLA).**

<img src="https://img.shields.io/badge/CadQuery-374151?style=flat" /> <img src="https://img.shields.io/badge/FDM_PETG-2563EB?style=flat" /> <img src="https://img.shields.io/badge/SLA_resin-7C3AED?style=flat" /> <img src="https://img.shields.io/badge/Bus_servos-STS3215-F97316?style=flat" /> <img src="https://img.shields.io/badge/Design_method-%C3%86RGO%2B-D97757?style=flat" />

<img src="renders/v2_hero.png" alt="Mobile Robot Arm v2" width="760" />

</div>

---

## Why a v2

The original arm ([v1](../README.md)) worked, but it had three problems:

| v1 problem | Cause | v2 answer |
|---|---|---|
| **Imbalance**: the shoulder servo was overloaded and the arm sagged | SG90 servos sat *along* the arm, so every joint carried the motors beyond it. The report assumed a 1.5 kg·cm servo could hold a ~1 kg arm, but that needs ~10 kg·cm | **Both arm motors sit at the base.** The forearm is driven through a parallelogram rod (muscles near the trunk, tendons to the hand). Bus servos give a large margin (§4) |
| **No true rotation**: the base turned on a servo horn | The horn carried bending loads it isn't designed for | A **turntable on a 6808 thin-section bearing**: the servo only supplies torque, and the bearing carries the load |
| **Exposed parts**: plates, screws, boards, wires | Open-frame build | An **enclosed tub and lid**, servos inside shells, wheels hidden behind skirts, and **one daisy-chained bus cable** routed through a hollow turntable axis |

## Design method: ÆRGO+ lenses used

Selected with the [ÆRGO+](https://github.com/Lingks00/aergo-plus) lens selector for *"refine it, enclose it, make it easy to build and balanced"*:
- **Parts and assembly**: snap-fit lid, press-in bearing, clip-in motors, one screw size.
- **Manufacturing**: FDM for shells, SLA for fingers.
- **Form and emotion**: a refined utilitarian look.
- **Ergonomics**: nothing to pinch or snag.
- **Biomimicry**: actuation kept near the body, for balance.
- **Prototyping**: what to print first.

Environment and IP were not needed for this brief.

## 1. Form: "refined utilitarian"

| Rule | How it shows |
|---|---|
| **One radius family** (22 / 6 / 2 mm) | Plan corners, edge rounds and small edges use only these three radii, so everything reads as one product |
| **Two neutrals and one functional accent** | Warm light-grey body, charcoal lid, joints and tyres; **safety orange only on the moving drive rod**, so the accent marks motion |
| **Honest openings** | Vent slots repeat in rhythm over the electronics; one status-light slot at the front; nothing decorative |
| **Calm silhouette** | Squared-off tub with soft corners. The tower rises from the turntable like an instrument column, and the arm tapers toward the tool |

<table>
<tr>
<td width="50%"><img src="renders/v2_side.png" /><br/><sub>Side view: low, central mass; wheels hidden by the skirt</sub></td>
<td width="50%"><img src="renders/v2_reach_up.png" /><br/><sub>Reaching up: the parallelogram keeps the gripper level</sub></td>
</tr>
</table>

## 2. Architecture

<img src="renders/v2_annotated.png" alt="Annotated side view" width="900" />

```
Chassis tub (FDM)  ── 2× N20 gear-motors in clip brackets → wheels behind skirts (TPU tyres)
   │                 ball casters front + rear · 2S 18650 pack at the REAR (counterweight)
   │                 electronics bay at the front: ESP32 + bus-servo driver + DRV8833
   ├─ Lid (FDM, snap-fit) with bearing collar
   └─ 6808 bearing ─ Turntable (FDM) ← base-yaw STS3215 inside the chassis
                        └─ Tower: shoulder STS3215 + elbow STS3215 side by side (enclosed)
                             ├─ Upper arm (FDM, hollow shell)
                             ├─ Drive rod (parallelogram) → forearm (FDM, hollow shell)
                             └─ Wrist SCS0009 → gripper body + 2 fin-ray fingers (SLA)
One bus cable: driver → yaw → shoulder → elbow → wrist → gripper, through the hollow turntable axis
```

## 3. Bill of materials (off-the-shelf)

| Qty | Part | Notes |
|---:|---|---|
| 3 | **Feetech STS3215** serial-bus servo | Base yaw, shoulder, elbow. Horns and screws included |
| 2 | **Feetech SCS0009** micro bus servo | Wrist and gripper |
| 1 | **6808-2RS** bearing (40 × 52 × 7 mm) | Turntable |
| 2 | **N20** micro gear-motor (6 V, ~200 rpm) | Drive |
| 2 | Ball caster (15 mm ball) | Front and rear |
| 2 | 18650 cell + 2S holder with BMS | 7.4 V for the bus servos |
| 1 | ESP32 dev board | Control, Wi-Fi or Bluetooth |
| 1 | Bus-servo driver board (half-duplex UART) | For STS and SCS servos |
| 1 | DRV8833 motor driver | N20 motors |
| 1 | 5 V buck converter, switch, USB-C charge port | |
| ~8 | M3 × 8 screws and heat-set inserts | Turntable hub and tower cover only |

**Printed:** chassis tub, lid, turntable and tower, tower cover, upper arm, forearm, drive rod, gripper body and wheel hubs in **PETG (FDM)**; tyres in **TPU**; 2 fingers in **SLA resin**.

## 4. Engineering checks ([`cad/checks.py`](cad/checks.py))

Worst case: arm horizontal with a 50 g payload. Masses come from CAD volumes plus datasheets.

| Check | Result | Comment |
|---|---|---|
| Shoulder torque | **3.3 kg·cm = 17 % of stall** | v1's SG90 shoulder was far above its stall torque |
| Elbow torque | 1.6 kg·cm = 9 % of stall | Elbow motor at the base, driven through the rod |
| Wrist torque | 0.3 kg·cm = 12 % of stall | Micro servo is fine |
| Tipping, reaching forward | **Safety factor 2.2** | Battery at the rear acts as the counterweight |
| Tipping, reaching sideways | **Safety factor 1.6** | Limited by track width. Turntable placed on the wheel axle to maximise it. Use a software limit: at full sideways reach, payload ≤ 50 g |

## 5. Manufacturing

| Part | Process | Settings |
|---|---|---|
| Chassis tub, lid, tower | FDM PETG | 0.2 mm layers, 3 walls, 20 % gyroid; tub printed open side up (no supports) |
| Arm links, drive rod, gripper body | FDM PETG | Printed on their side so layers run along the link; 4 walls at the joints |
| Tyres | FDM TPU 95A | Press-fit onto PETG hubs |
| Fin-ray fingers | **SLA**, tough or semi-flexible resin | A fine finish and thin flexing ribs that FDM can't make well |

All parts fit a 220 × 220 mm bed. The design files are parametric: change the servo, bearing or wheel sizes at the top of [`cad/robot_v2.py`](cad/robot_v2.py) and regenerate.

## 6. Assembly (about 20 minutes)

1. Clip the **N20 motors** into the tub brackets and press the wheels on. Snap in the **casters**.
2. Drop the **battery** into the rear bay and the **electronics** into the front bay. Plug in the single bus cable.
3. Fit the **base-yaw servo** under the lid and press the **6808 bearing** into the lid collar.
4. **Snap the lid** onto the tub (4 lugs, no screws).
5. Screw the **turntable hub** onto the yaw-servo horn (M3). Feed the bus cable up through the hollow axis.
6. Slide the **shoulder and elbow servos** into the tower bay side by side, daisy-chain them, and close the **tower cover** (2 × M3).
7. Fit the **upper arm** on the shoulder horn and the **drive rod** on the elbow crank. Pin the rod to the **forearm**.
8. Clip the **wrist servo** into the forearm, then fit the **gripper** and push on the **SLA fingers**.

## 7. v1 → v2

| | v1 | v2 |
|---|---|---|
| Moving mass on the arm | 3 SG90 servos along the arm | 2 micro servos at the wrist only |
| Shoulder load | far above stall (overloaded) | 17 % of stall |
| Base rotation | On a servo horn | 6808 bearing turntable |
| Exposed electronics and wiring | Yes | No (enclosed, one bus cable) |
| Screws | 49 in the BOM | ≈ 8 M3 plus the servo screws supplied with the servos |
| Finish | FDM plates | FDM shells and SLA fingers, a controlled colour scheme |

## 8. Next prototype

Print a **focused prototype** first: the turntable, the lid collar and the tower with the two STS3215s. Check bearing fit, hub run-out and cable routing through the axis, then print the arm.

## Files

```
cad/robot_v2.py     parametric model (CadQuery): run it to export STEP and STL
cad/render_v2.py    renders
cad/checks.py       torque and tipping checks
exports/            robot_v2_assembly.step + STL per part
renders/            images
```

*This is a concept CAD model. Check the dimensions of the bought parts against your suppliers' drawings before printing.*

© 2026 Lau Ling Kei. All rights reserved. Shared for portfolio viewing only (see the repo [LICENSE](../LICENSE)).
