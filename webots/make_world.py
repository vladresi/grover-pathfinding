"""Write one Webots world. Robot dimensions come from cad/robot.json."""
import numpy as np
from scipy.spatial.transform import Rotation

from scene import CAD, CELL, N, RADIUS, ROOT, SIZE, START, TRACK, WHEEL_R, centre

BLUE, LIGHT, DARK = "0.12 0.35 0.75", "0.8 0.82 0.85", "0.1 0.11 0.13"


def look(position, target=(0, 0, 0)):
    d = np.subtract(target, position)
    r = Rotation.from_euler("ZY", [np.arctan2(d[1], d[0]), np.arctan2(-d[2], np.hypot(d[0], d[1]))]).as_rotvec()
    a = np.linalg.norm(r)
    return " ".join(f"{v:.6f}" for v in (*(r / a), a)), " ".join(map(str, position))


def shape(geometry, color):
    return f"Shape {{ appearance PBRAppearance {{ baseColor {color} roughness 0.6 metalness 0 }} geometry {geometry} }}"


def mesh(name, color, offset="0 0 0"):
    """MitCad exports millimetres, Webots uses metres."""
    return f'Transform {{ translation {offset} scale 0.001 0.001 0.001 children [ {shape(f"""Mesh {{ url [ "../../cad/export/{name}.stl" ] }}""", color)} ] }}'


def obstacles(grid):
    out, height = [], 0.2
    for r in range(N):
        c = 0
        while c < N:
            if grid.free[r, c]:
                c += 1
                continue
            end = c
            while end < N and not grid.free[r, end]:
                end += 1
            x = ((c + end) / 2) * CELL - SIZE / 2
            box = f"Box {{ size {(end - c) * CELL} {CELL} {height} }}"
            out.append(f'Solid {{ translation {x} {(r + 0.5) * CELL - SIZE / 2} {height / 2} name "box {r} {c}" children [ DEF B{r}_{c} {shape(box, "0.55 0.42 0.42")} ] boundingObject USE B{r}_{c} }}')
            c = end
    t, half = 0.05, SIZE / 2 + 0.025
    for i, (x, y, a, b) in enumerate([(half, 0, t, SIZE + 2 * t), (-half, 0, t, SIZE + 2 * t), (0, half, SIZE, t), (0, -half, SIZE, t)]):
        out.append(f'Solid {{ translation {x} {y} 0.05 name "wall {i}" children [ DEF W{i} {shape(f"Box {{ size {a} {b} 0.1 }}", "0.35 0.37 0.4")} ] boundingObject USE W{i} }}')
    return "\n".join(out)


def wheel(side, y, turn):
    return f"""HingeJoint {{ jointParameters HingeJointParameters {{ axis 0 1 0 anchor 0 {y} 0 }}
  device [ RotationalMotor {{ name "{side} motor" maxVelocity 20 maxTorque 0.5 }} ]
  endPoint Solid {{ translation 0 {y} 0 name "{side} wheel" contactMaterial "wheel"
    children [ Pose {{ rotation 0 0 1 {turn} children [ {mesh("wheel", DARK, f"0 {-TRACK / 2} 0")} ] }} ]
    boundingObject Pose {{ rotation 1 0 0 1.5707963 children [ Cylinder {{ radius {WHEEL_R} height {CAD["wheel_w"] / 1000} }} ] }}
    physics Physics {{ density -1 mass 0.06 }} }} }}"""


def world(grid, index, planner, surprise):
    args = f'controllerArgs [ "{index}" "{planner}" "{int(surprise)}" ]'
    rotation, position = look((0, -8.0, 9.4), (0, -0.75, 0))
    sx, sy = centre(START)
    ball = CAD["caster_d"] / 2000
    casters = " ".join(f'Pose {{ translation {s * CAD["caster_x"] / 1000} 0 {ball - WHEEL_R} children [ Sphere {{ radius {ball} subdivision 2 }} ] }}' for s in (1, -1))
    caster_shapes = " ".join(f'Pose {{ translation {s * CAD["caster_x"] / 1000} 0 {ball - WHEEL_R} children [ {shape(f"Sphere {{ radius {ball} subdivision 2 }}", LIGHT)} ] }}' for s in (1, -1))
    low, high = CAD["plate_z"] / 1000, (CAD["plate_z"] + 2 * CAD["plate_t"] + CAD["bay_h"] + CAD["mount_h"]) / 1000
    lidar_z = high + CAD["lidar_h"] / 2000
    return f"""#VRML_SIM R2025a utf8
WorldInfo {{ title "Grover-guided search and A*" basicTimeStep 16
  contactProperties [ ContactProperties {{ material1 "caster" coulombFriction [ 0.01 ] }} ContactProperties {{ material1 "wheel" coulombFriction [ 1.2 ] }} ] }}
Viewpoint {{ orientation {rotation} position {position} }}
Background {{ skyColor [ 0.9 0.92 0.95 ] luminosity 0.8 }}
DirectionalLight {{ direction 0.3 0.4 -1 intensity 1.6 castShadows TRUE }}
Solid {{ translation 0 0 -0.05 name "ground" children [ DEF G {shape(f"Box {{ size {SIZE + 1} {SIZE + 1} 0.1 }}", "0.7 0.72 0.75")} ] boundingObject USE G }}
Robot {{ translation 0 0 0.002 name "floor" supervisor TRUE controller "floor" {args}
  children [ Display {{ name "display" width 900 height 900
    children [ Shape {{ appearance PBRAppearance {{ baseColorMap ImageTexture {{ }} roughness 1 metalness 0 }} geometry Plane {{ size {SIZE} {SIZE} }} castShadows FALSE }} ] }} ] }}
{obstacles(grid)}
DEF CAR Robot {{ translation {sx} {sy} {WHEEL_R} rotation 0 0 1 0.785398 name "car" supervisor TRUE controller "drive" {args} contactMaterial "caster"
  children [
    {mesh("base_plate", BLUE)} {mesh("electronics_bay", LIGHT)} {mesh("top_deck", BLUE)} {mesh("lidar", DARK)} {caster_shapes}
    GPS {{ }} InertialUnit {{ }}
    Lidar {{ translation 0 0 {lidar_z} horizontalResolution 360 fieldOfView 6.2831853 verticalFieldOfView 0.02 numberOfLayers 1 near 0.05 minRange 0.1 maxRange 2 }}
    {wheel("left", TRACK / 2, 0)}
    {wheel("right", -TRACK / 2, 3.14159265)}
  ]
  boundingObject Group {{ children [ Pose {{ translation 0 0 {(low + high) / 2} children [ Cylinder {{ radius {RADIUS} height {high - low:.4f} }} ] }} {casters} ] }}
  physics Physics {{ density -1 mass 0.9 centerOfMass [ 0 0 0 ] }} }}
"""


def write(grid, index, planner, surprise=False):
    path = ROOT / "webots/worlds" / f"map{index}_{planner}{'_surprise' if surprise else ''}.wbt"
    path.write_text(world(grid, index, planner, surprise), encoding="utf-8", newline="\n")
    # hide the 2-D overlay of the floor display, which would cover the 3-D view
    project = path.with_name(f".{path.stem}.wbproj")
    project.unlink(missing_ok=True)  # Webots leaves it hidden, and Windows refuses to overwrite hidden files
    project.write_text(
        "Webots Project File version R2025a\nrenderingDevicePerspectives: floor:display;0;1;0;0\n", encoding="utf-8")
    return path
