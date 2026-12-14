<div align="center">

# Mobile Robot Arm: CAD Design

**A low-cost mobile manipulator: a 5-servo robotic arm with gripper on a wheeled base, designed in Fusion 360 and costed to about £23.**

<img src="https://img.shields.io/badge/Fusion%20360-F57C00?style=flat&logo=autodesk&logoColor=white" /> <img src="https://img.shields.io/badge/CAD-374151?style=flat" /> <img src="https://img.shields.io/badge/Arduino-00878F?style=flat&logo=arduino&logoColor=white" /> <img src="https://img.shields.io/badge/Mechatronics-2563EB?style=flat" /> <img src="https://img.shields.io/badge/3D%20Printing-7C3AED?style=flat" />

*Design project · BEng Mechatronic and Robotic Engineering · The University of Sheffield · by **Lau Ling Kei***

<img src="docs/Robot_Arm_Pic_v3.png" alt="Labelled CAD assembly" width="850" />
<br/><sub>Labelled Fusion 360 assembly (labels match the parts list below)</sub>

</div>

> 🆕 **[v2 redesign →](v2/README.md)**: fully enclosed, balanced (both arm motors at the base, driving the forearm through a parallelogram), a turntable on a bearing, bus servos, and FDM + SLA printing. Parametric CadQuery model with STEP and STL files.
>
> <img src="v2/renders/v2_hero.png" alt="v2" width="420" />



---

## Design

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
docs/   CAD renders, labelled assembly, links, electronic design, control flowchart, BOM and price list
```

## License

© 2022 Lau Ling Kei. All rights reserved. Shared for portfolio viewing only; see [LICENSE](LICENSE).
