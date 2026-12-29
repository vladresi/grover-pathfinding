"""Write robot.json, the MitCad script. Origin: middle of the wheel axle. mm, x forward, z up."""
import json
from pathlib import Path

P = dict(body_d=160, wheel_d=65, wheel_w=14, track=124, plate_z=-12.5, plate_t=4, bay_d=100, bay_h=44, wall=3,
         caster_x=62, caster_d=18, motor_d=16, motor_l=42, shaft_d=4, lidar_d=70, lidar_h=34, mount_h=6)
script = [{"cmd": "add_parameter", "name": k, "value": v} for k, v in P.items()]
bodies = []


def feature(**definition):
    script.append({"cmd": "add_feature", "def": definition})
    return f"F{sum(s['cmd'] == 'add_feature' for s in script)}.b0"


def cyl(d, h, z=0, x=0, target=None, op="new_body"):
    extra = {"participants": [target]} if target else {}
    return feature(type="cylinder", diameter=d, height=h, operation=op, **extra,
                   at={"face": "xy", "offset1": x, "offset2": 0, "offset": z})


def axle(d, h, y, target=None, op="new_body"):
    extra = {"participants": [target]} if target else {}
    return feature(type="cylinder", diameter=d, height=h, operation=op, **extra, at={"axis": "y", "offset": y})


def box(l, w, h, x, y, z, target=None, op="new_body"):
    extra = {"participants": [target]} if target else {}
    return feature(type="box", length=l, width=w, height=h, operation=op, **extra,
                   at={"face": "xy", "offset1": x, "offset2": y, "offset": z})


def name(uid, text, look):
    script.append({"cmd": "rename_body", "uid": uid, "name": text})
    script.append({"cmd": "set_body_appearance", "uid": uid, "appearance": look})


for look, color in {"blue": [0.10, 0.32, 0.70], "graphite": [0.10, 0.11, 0.13], "light": [0.80, 0.82, 0.85], "orange": [0.90, 0.42, 0.08]}.items():
    script.append({"cmd": "create_appearance", "id": "gp_" + look, "name": "Robot " + look, "base_color": color, "roughness": 0.5})

top = "plate_z+plate_t+bay_h"
plate = cyl("body_d", "plate_t", "plate_z")
for y in ("track/2-wheel_w/2-3", "-body_d/2-1"):   # open notches for the wheels
    box("wheel_d+8", "body_d/2+1-(track/2-wheel_w/2-3)", "plate_t+2", "-(wheel_d+8)/2", y, "plate_z-1", plate, "cut")
for x in ("caster_x", "-caster_x"):                # caster sockets
    cyl("caster_d+6", "-wheel_d/2+caster_d/2-2-plate_z", "plate_z", x, plate, "join")
    feature(type="sphere", diameter="caster_d+0.6", operation="cut", participants=[plate],
            at={"face": "xy", "offset1": x, "offset2": 0, "offset": "-wheel_d/2+caster_d/2"})
name(plate, "Base plate", "gp_blue")
bay = cyl("bay_d", "bay_h", "plate_z+plate_t")
cyl("bay_d-2*wall", "bay_h+2", "plate_z+plate_t-1", 0, bay, "cut")
axle("shaft_d+4", "body_d", "-body_d/2", bay, "cut")
name(bay, "Electronics bay", "gp_light")
deck = cyl("body_d", "plate_t", top)
cyl("lidar_d*0.8", "mount_h", top + "+plate_t", 0, deck, "join")
cyl(14, "mount_h+plate_t+2", top + "-1", 0, deck, "cut")   # cable hole
name(deck, "Top deck and lidar mount", "gp_blue")
name(cyl("lidar_d", "lidar_h", top + "+plate_t+mount_h"), "Lidar (bought)", "gp_graphite")
for side, y in (("left", "track/2-wheel_w/2"), ("right", "-track/2-wheel_w/2")):
    wheel = axle("wheel_d", "wheel_w", y)
    axle("shaft_d", "wheel_w+2", y + "-1", wheel, "cut")
    name(wheel, f"Wheel {side}", "gp_graphite")
for side, y, ys in (("left", 4, "motor_l+4"), ("right", "-motor_l-4", "-track/2-wheel_w/2")):
    motor = axle("motor_d", "motor_l", y)
    axle("shaft_d", "track/2+wheel_w/2-motor_l-4", ys, motor, "join")
    name(motor, f"Motor {side} (bought)", "gp_light")
for side, x in (("front", "caster_x"), ("rear", "-caster_x")):
    ball = feature(type="sphere", diameter="caster_d", operation="new_body",
                   at={"face": "xy", "offset1": x, "offset2": 0, "offset": "-wheel_d/2+caster_d/2"})
    name(ball, f"Caster ball {side} (bought)", "gp_light")
name(box(70, 36, 18, -35, -18, 11.5), "Battery (bought)", "gp_orange")
Path(__file__).with_name("robot.json").write_text("[\n" + ",\n".join(json.dumps(s) for s in script) + "\n]\n", encoding="utf-8")
