"""Create a temporary landing area in the Silverton simulation."""

import math
from pathlib import Path
import re
import subprocess
import sys
from threading import Event
import xml.etree.ElementTree as ET

from gz.msgs10.boolean_pb2 import Boolean
from gz.msgs10.entity_factory_pb2 import EntityFactory
from gz.msgs10.pose_v_pb2 import Pose_V
from gz.transport13 import Node
from PIL import Image


def px4_fields(listener, topic, current_setpoint=False):
    output = subprocess.check_output(
        [listener, topic, "-n", "1"], text=True, timeout=1
    )
    pattern = r"^[ \t]*(\w+):[ \t]*(\S+)"
    if current_setpoint:
        sections = re.split(r"^[ \t]*(?:current|next)\b[^\n]*\n", output, flags=re.M)
        if len(sections) != 3:
            return {}
        fields = dict(re.findall(pattern, sections[1], re.M))
        header = dict(re.findall(pattern, sections[0].split("previous", 1)[0], re.M))
        fields["timestamp"] = header.get("timestamp", "0")
        return fields
    return dict(re.findall(pattern, output, re.M))


def drone_position(node):
    ready = Event()
    position = []

    def receive(message):
        for pose in message.pose:
            if pose.name == "x500_custom_0" and not ready.is_set():
                position.extend((pose.position.x, pose.position.y, pose.position.z))
                ready.set()
                return

    topic = "/world/Silverton/pose/info"
    if not node.subscribe(Pose_V, topic, receive):
        raise ValueError("Gazebo drone pose subscription failed")
    try:
        if not ready.wait(1):
            raise ValueError("Gazebo drone pose unavailable")
        return position
    finally:
        node.unsubscribe(topic)


def terrain_range(scene, x, y):
    heightmap = ET.parse(scene).find(".//visual/geometry/heightmap")
    width, depth, scale = map(float, heightmap.findtext("size").split())
    cx, cy, base = map(float, heightmap.findtext("pos").split())
    # Take into account the entire platform floor plan and the adjacent pixels of the elevation map
    with Image.open(scene.parent / heightmap.findtext("uri")) as image:
        col = (x - cx + width / 2) * (image.width - 1) / width
        row = (cy - y + depth / 2) * (image.height - 1) / depth
        if not (0 <= col < image.width and 0 <= row < image.height):
            raise ValueError("landing point is outside the Silverton terrain")
        dx, dy = 2 * (image.width - 1) / width, 2 * (image.height - 1) / depth
        bounds = (
            max(0, math.floor(col - dx)), max(0, math.floor(row - dy)),
            min(image.width, math.ceil(col + dx) + 1), min(image.height, math.ceil(row + dy) + 1),
        )
        return tuple(base + value * scale / 65535 for value in image.crop(bounds).getextrema())


def create_pad(listener, scene, landing_id):
    target = px4_fields(listener, "position_setpoint_triplet", current_setpoint=True)
    current = px4_fields(listener, "vehicle_global_position")
    if target.get("type") != "4" or target.get("valid", "").lower() not in ("true", "1"):
        return 2
    if int(target.get("timestamp", "0")) < landing_id:
        return 2
    if current.get("lat_lon_valid", "").lower() not in ("true", "1"):
        return 2

    node = Node()
    x, y, z = drone_position(node)
    lat, lon = float(current["lat"]), float(current["lon"])
    # Move the drone's actual position by the difference between the GPS position and the PX4 target.
    x += math.radians(float(target["lon"]) - lon) * 6386100 * math.cos(math.radians(lat))
    y += math.radians(float(target["lat"]) - lat) * 6359140
    if not all(map(math.isfinite, (x, y, z))):
        raise ValueError("invalid landing coordinates")
    if max(abs(x), abs(y)) < 1:
        print("Silverton: landing on the existing launch pad.")
        return 0

    low, high = terrain_range(scene, x, y)
    top = max(high + 0.15, 1.65) if max(abs(x), abs(y)) < 4 else high + 0.15
    if z < top + 0.5:
        raise ValueError("drone is already too close to the terrain for a new pad")
    thickness = top - low + 0.25
    geometry = f"<geometry><box><size>4 4 {thickness:.3f}</size></box></geometry>"
    sdf = f"""<sdf version="1.9"><model name="survey_landing_pad_{landing_id}">
        <static>true</static><link name="pad">
        <collision name="surface">{geometry}</collision>
        <visual name="surface">{geometry}</visual></link></model></sdf>"""
    request = EntityFactory(sdf=sdf, allow_renaming=False)
    request.pose.position.x, request.pose.position.y = x, y
    request.pose.position.z = top - thickness / 2
    request.pose.orientation.w = 1
    ok, response = node.request("/world/Silverton/create", request, EntityFactory, Boolean, 2500)
    if not ok or not response.data:
        raise ValueError("Gazebo did not create the pad")
    print(f"Silverton: landing pad created at x={x:.1f}, y={y:.1f}.")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(create_pad(sys.argv[1], Path(sys.argv[2]), int(sys.argv[3])))
    except (OSError, ValueError, IndexError, KeyError, subprocess.SubprocessError) as error:
        sys.exit(f"Silverton: {error}")
