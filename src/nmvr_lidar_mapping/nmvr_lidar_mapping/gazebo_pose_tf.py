"""Publish the simulated drone model pose as a ROS TF transform."""

from threading import Lock

from geometry_msgs.msg import TransformStamped
from gz.msgs10.pose_v_pb2 import Pose_V
from gz.transport13 import Node as GazeboNode
import rclpy
from rclpy.executors import ExternalShutdownException
from rclpy.node import Node
from tf2_ros import TransformBroadcaster


class GazeboPoseTF(Node):
    """Connect Gazebo model poses to the ROS transform tree."""

    def __init__(self):
        super().__init__("gazebo_pose_tf")

        self.declare_parameter("pose_topic", "/world/default/pose/info")
        self.declare_parameter("model_name", "x500_custom_0")
        self.declare_parameter("world_frame", "world")
        self.declare_parameter("model_frame", "drone_model")

        self.model_name = self.get_parameter("model_name").value
        self.world_frame = self.get_parameter("world_frame").value
        self.model_frame = self.get_parameter("model_frame").value
        topic = self.get_parameter("pose_topic").value

        self.lock = Lock()
        self.pending_transform = None
        self.first_pose_received = False

        self.broadcaster = TransformBroadcaster(self)
        self.gz_node = GazeboNode()

        if not self.gz_node.subscribe(Pose_V, topic, self.receive_pose):
            raise RuntimeError(f"Could not subscribe to Gazebo topic: {topic}")

        # Dáta z vlákna Gazeba zverejní časovač ROS.
        self.timer = self.create_timer(0.02, self.publish_pending)
        self.get_logger().info(
            f"Waiting for '{self.model_name}' on {topic}"
        )

    def receive_pose(self, message):
        """Select the model pose and preserve the simulation timestamp."""
        if not message.HasField("header"):
            return
        if not message.header.HasField("stamp"):
            return

        for pose in message.pose:
            if pose.name != self.model_name:
                continue

            transform = TransformStamped()
            transform.header.stamp.sec = message.header.stamp.sec
            transform.header.stamp.nanosec = message.header.stamp.nsec
            transform.header.frame_id = self.world_frame
            transform.child_frame_id = self.model_frame

            transform.transform.translation.x = pose.position.x
            transform.transform.translation.y = pose.position.y
            transform.transform.translation.z = pose.position.z

            transform.transform.rotation.x = pose.orientation.x
            transform.transform.rotation.y = pose.orientation.y
            transform.transform.rotation.z = pose.orientation.z
            transform.transform.rotation.w = pose.orientation.w

            with self.lock:
                self.pending_transform = transform
            return

    def publish_pending(self):
        """Publish only when a new pose has arrived."""
        with self.lock:
            transform = self.pending_transform
            self.pending_transform = None

        if transform is None:
            return

        self.broadcaster.sendTransform(transform)

        if not self.first_pose_received:
            self.get_logger().info(
                f"Publishing TF: {self.world_frame} -> {self.model_frame}"
            )
            self.first_pose_received = True


def main(args=None):
    rclpy.init(args=args)
    node = None
    try:
        node = GazeboPoseTF()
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
