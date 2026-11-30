"""Filter invalid and out-of-range lidar measurements."""

import math
from pathlib import Path

import numpy as np
import rclpy
from rclpy.executors import ExternalShutdownException
from rclpy.node import Node
from rclpy.qos import qos_profile_sensor_data
from sensor_msgs.msg import PointCloud2
from sensor_msgs_py import point_cloud2


class CloudFilter(Node):
    """Publish valid XYZ points while preserving their frame and timestamp."""

    def __init__(self):
        super().__init__("cloud_filter")

        self.declare_parameter("input_topic", "/lidar/points")
        self.declare_parameter("output_topic", "/mapping/points_filtered")
        self.declare_parameter("min_range", 0.2)
        self.declare_parameter("max_range", 50.0)
        capture_flag = self.declare_parameter("capture_flag", "").value
        self.capture_flag = Path(capture_flag) if capture_flag else None

        input_topic = self.get_parameter("input_topic").value
        output_topic = self.get_parameter("output_topic").value
        self.min_range = float(self.get_parameter("min_range").value)
        self.max_range = float(self.get_parameter("max_range").value)

        if not (0.0 <= self.min_range < self.max_range and math.isfinite(self.max_range)):
            raise ValueError("Ranges must satisfy 0 <= min_range < max_range.")

        self.publisher = self.create_publisher(
            PointCloud2,
            output_topic,
            qos_profile_sensor_data,
        )
        self.subscription = self.create_subscription(
            PointCloud2,
            input_topic,
            self.filter_cloud,
            qos_profile_sensor_data,
        )

        self.first_cloud_received = False
        self.get_logger().info(
            f"Filtering {input_topic} -> {output_topic}; "
            f"range: {self.min_range:.2f}–{self.max_range:.2f} m"
        )

    def filter_cloud(self, message):
        """Keep finite points within the configured sensor range."""
        if self.capture_flag is not None and not self.capture_flag.is_file():
            return

        field_names = {field.name for field in message.fields}
        if not {"x", "y", "z"}.issubset(field_names):
            self.get_logger().error(
                "Input cloud has no complete XYZ fields.",
                throttle_duration_sec=5.0,
            )
            return

        points = point_cloud2.read_points(message, field_names=("x", "y", "z"), skip_nans=False)
        xyz = np.column_stack([points[axis].reshape(-1) for axis in ("x", "y", "z")])

        # Odstráň neplatné hodnoty pred výpočtom vzdialenosti.
        finite_xyz = xyz[np.isfinite(xyz).all(axis=1)]
        squared_distance = np.square(finite_xyz, dtype=np.float64).sum(axis=1)
        in_range = (squared_distance >= self.min_range ** 2) & (squared_distance <= self.max_range ** 2)
        filtered_xyz = finite_xyz[in_range]

        # OctoMap používa súradnice XYZ, intenzitu odrazu nepotrebuje.
        output = point_cloud2.create_cloud_xyz32(message.header, filtered_xyz)
        output.is_dense = True
        self.publisher.publish(output)

        if not self.first_cloud_received:
            self.get_logger().info(
                f"First cloud: {len(xyz)} input points, "
                f"{len(filtered_xyz)} retained"
            )
            self.first_cloud_received = True


def main(args=None):
    rclpy.init(args=args)
    node = None
    try:
        node = CloudFilter()
        rclpy.spin(node)
    except (KeyboardInterrupt, ExternalShutdownException):
        pass
    finally:
        if node is not None:
            node.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()


if __name__ == "__main__":
    main()
