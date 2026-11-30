"""Inspect a Gazebo scene and report QGroundControl settings for a SITL test."""

import argparse
from collections import Counter
import math
from pathlib import Path
import xml.etree.ElementTree as ET


DEFAULT_LIDAR_MODEL = Path(__file__).resolve().parents[1] / "models/x500_custom/model.sdf"
DEFAULT_RESOLUTION = 0.2  # Rovnaké rozlíšenie ako v mapping_frames.launch.py.


def positive_number(value):
    number = float(value)
    if not math.isfinite(number) or number <= 0:
        raise ValueError("Expected a finite number greater than zero.")
    return number


def valid_size(value, count):
    """Check a declared dimension without interpreting world coordinates."""
    try:
        numbers = [float(number) for number in (value or "").split()]
    except ValueError:
        return False
    return len(numbers) == count and all(math.isfinite(x) and x > 0 for x in numbers)


def geometry_details(geometry):
    """Describe dimensions in the geometry's own local coordinate system."""
    for shape, fields in {
        "box": {"size": 3},
        "sphere": {"radius": 1},
        "cylinder": {"radius": 1, "length": 1},
        "capsule": {"radius": 1, "length": 1},
        "ellipsoid": {"radii": 3},
        "plane": {"size": 2},
    }.items():
        element = geometry.find(shape)
        if element is not None:
            dimensions = []
            complete = True
            for field, count in fields.items():
                value = element.findtext(field)
                if valid_size(value, count):
                    dimensions.append(f"{field}={value} m")
                else:
                    dimensions.append(f"{field}=missing or invalid")
                    complete = False
            return shape, ", ".join(dimensions), complete

    heightmap = geometry.find("heightmap")
    if heightmap is not None:
        size = heightmap.findtext("size")
        if valid_size(size, 3):
            return "heightmap", f"declared local size={size} m; terrain not resolved", False
        return "heightmap", "external terrain; dimensions not resolved", False

    if geometry.find("mesh") is not None:
        return "mesh", "external geometry; dimensions not resolved", False

    return "other", "dimensions not resolved", False


def inspect_octomap(path):
    """Read only the OctoMap header; the payload can be hundreds of MB."""
    with path.open("rb") as stream:
        magic = stream.readline(256).strip()
        if magic not in (b"# Octomap OcTree file", b"# Octomap OcTree binary file"):
            raise ValueError(f"{path}: unrecognized OctoMap header.")
        fields = {}
        for _ in range(64):
            line = stream.readline(1024).strip()
            if line == b"data":
                has_payload = bool(stream.read(1))
                break
            if not line:
                raise ValueError(f"{path}: OctoMap header is missing the data marker.")
            if not line.startswith(b"#"):
                key, _, value = line.decode("ascii").partition(" ")
                fields[key] = value.strip()
        else:
            raise ValueError(f"{path}: OctoMap header exceeds 64 lines.")
    try:
        resolution = positive_number(fields["res"])
        nodes = int(fields["size"])
        tree_id = fields["id"]
        if nodes < 0 or not tree_id:
            raise ValueError("Invalid tree size or type.")
    except (KeyError, ValueError) as error:
        raise ValueError(f"{path}: invalid OctoMap metadata.") from error
    if nodes and not has_payload:
        raise ValueError(f"{path}: OctoMap payload is missing.")
    print(f"\nOctoMap: {path} ({path.stat().st_size / 1048576:.2f} MiB)")
    print(f"  Type: {tree_id}; tree nodes: {nodes:,}; voxel size: {resolution:g} m")
    print("  Header only: occupancy, map bounds and scene match were not checked.")


def read_lidar(model_path):
    root = ET.parse(model_path).getroot()
    sensors = [
        sensor for sensor in root.iter("sensor")
        if sensor.get("type") in {"gpu_lidar", "lidar", "gpu_ray", "ray"}
    ]
    if len(sensors) != 1:
        raise ValueError(f"{model_path}: expected exactly one inline LiDAR sensor.")
    sensor = sensors[0]
    scan = sensor.find("lidar")
    if scan is None:
        scan = sensor.find("ray")
    if scan is None:
        raise ValueError(f"{model_path}: LiDAR settings are missing.")
    rate = positive_number(sensor.findtext("update_rate", "0"))
    radius = positive_number(scan.findtext("range/max", "0"))
    angle = float(scan.findtext("scan/vertical/min_angle", "0"))
    if not math.isfinite(angle) or not -math.pi / 2 <= angle <= math.pi / 2:
        raise ValueError(f"{model_path}: invalid lower vertical scan angle.")
    return rate, radius, angle


def print_qgc_settings(world, incomplete, model, resolution, test_height):
    print("\nQGroundControl (Gazebo / PX4 SITL only)")
    print("  Plan View: select PX4 and Multi-Rotor when planning offline.")
    print("  Planned Home: match the actual SITL home shown in Fly View.")
    coordinates = world.find("spherical_coordinates")
    if coordinates is not None:
        latitude = coordinates.findtext("latitude_deg")
        longitude = coordinates.findtext("longitude_deg")
        if latitude and longitude:
            print(f"  SDF world origin: {latitude}°, {longitude}° (reference only).")
    print("  Altitude Frame: Relative to Home for a test at constant altitude.")
    print("  Choose Altitude after checking the intended area in Gazebo.")
    if incomplete:
        print("  Scene geometry is incomplete. Check terrain and external models in Gazebo.")
    print("  Use Gazebo geometry for clearance; the QGC basemap shows geographic terrain.")
    print("  Survey camera trigger: leave disabled for a LiDAR-only test.")

    rate, radius, angle = read_lidar(model)
    speed = resolution * rate
    print(f"  Flight Speed: try {speed:.2f} m/s at {rate:g} Hz and {resolution:g} m voxels.")
    print("    This targets one voxel of travel per nominal scan, not a coverage guarantee.")
    downward_reach = radius * max(0, -math.sin(angle))
    print(f"  Nominal downward reach of level LiDAR: {downward_reach:.2f} m.")
    if test_height is not None:
        if test_height <= downward_reach:
            result = "within the nominal downward reach"
        else:
            result = "beyond the nominal downward reach"
        print(f"  Test separation: {test_height:g} m is {result}.")
        print("    Assumes a level LiDAR and unobstructed rays; separation is measured")
        print("    from the sensor to the target surface, independently of QGC altitude.")


def inspect_world(path, summary=False):
    root = ET.parse(path).getroot()
    worlds = [root] if root.tag == "world" else root.findall("world")
    if len(worlds) != 1:
        raise ValueError("Expected one <world> element in the SDF file.")

    world = worlds[0]
    models = world.findall(".//model")
    includes = world.findall(".//include")
    counts = Counter()
    unresolved = Counter()

    print(f"World: {world.get('name', 'unnamed')}")
    print(f"Declared models: {len(models)}")
    print(f"External includes: {len(includes)}")
    if not summary:
        print("\nDeclared geometry (local dimensions):")

    # Oddeľ vizuálnu a kolíznu geometriu pri porovnaní s mapou LiDAR.
    for model in models:
        for link in model.findall("link"):
            for role in ("visual", "collision"):
                for item in link.findall(role):
                    geometry = item.find("geometry")
                    if geometry is None:
                        continue
                    shape, dimensions, complete = geometry_details(geometry)
                    counts[role, shape] += 1
                    if not complete:
                        unresolved[role, shape] += 1
                    name = "/".join(
                        element.get("name", "unnamed")
                        for element in (model, link, item)
                    )
                    if not summary or not complete:
                        print(f"  {name} [{role}]: {shape}; {dimensions}")

    if includes:
        print("\nExternal models (not expanded):")
        if summary:
            # Zhrň opakované modely, napríklad stromy v lese.
            by_uri = Counter(include.findtext("uri", "unspecified") for include in includes)
            for uri, count in sorted(by_uri.items()):
                print(f"  {count:3} × {uri}")
        else:
            for include in includes:
                name = include.findtext("name", "unnamed")
                uri = include.findtext("uri", "unspecified")
                print(f"  {name}: {uri}")

    print("\nGeometry counts (total / unresolved):")
    for (role, shape), count in sorted(counts.items()):
        print(f"  {role} {shape}: {count} / {unresolved[role, shape]}")

    print(f"\nVisual geometry entries: {sum(n for (role, _), n in counts.items() if role == 'visual')}")
    print(f"Unresolved geometry entries: {sum(unresolved.values())}")
    if includes or unresolved:
        print("Geometry review: incomplete (external or unsupported geometry present).")
    elif not counts:
        print("Geometry review: no inline geometry found.")
    else:
        print("Geometry review: declared primitive dimensions are readable.")

    print("\nShape sizes are measured in local geometry coordinates.")
    print("This report does not expand meshes, heightmaps or external models.")
    return world, not counts or bool(includes) or bool(unresolved)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("world", type=Path, help="Path to a Gazebo .sdf or .world file")
    parser.add_argument("--summary", action="store_true", help="Show counts and unresolved entries only")
    parser.add_argument("--octomap", type=Path, help="Show header metadata from a saved .ot or .bt map")
    parser.add_argument("--lidar-model", type=Path, default=DEFAULT_LIDAR_MODEL,
                        help="Model SDF containing the LiDAR (default: x500_custom)")
    parser.add_argument("--resolution", type=positive_number,
                        help="Voxel size for the planned run in meters (default: 0.2)")
    parser.add_argument("--test-height", type=positive_number,
                        help="Check a proposed vertical LiDAR-to-surface separation in meters")
    args = parser.parse_args()

    try:
        world, incomplete = inspect_world(args.world, summary=args.summary)
        if args.octomap:
            inspect_octomap(args.octomap)
        resolution = args.resolution or DEFAULT_RESOLUTION
        print_qgc_settings(world, incomplete, args.lidar_model, resolution, args.test_height)
    except (OSError, ET.ParseError, ValueError) as error:
        parser.exit(1, f"Error: {error}\n")


if __name__ == "__main__":
    main()
