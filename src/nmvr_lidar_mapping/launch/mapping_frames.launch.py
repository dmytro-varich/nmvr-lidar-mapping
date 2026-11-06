"""Connect simulation time and the drone's coordinate frames."""

from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node


def generate_launch_description():
    lidar_z = LaunchConfiguration("lidar_z")

    return LaunchDescription([
        DeclareLaunchArgument(
            "lidar_z",
            default_value="0.16",
            description="Lidar height relative to the drone model origin.",
        ),

        # Forward simulation time from Gazebo to ROS.
        Node(
            package="ros_gz_bridge",
            executable="parameter_bridge",
            name="simulation_clock_bridge",
            arguments=[
                "/world/default/clock@rosgraph_msgs/msg/Clock[gz.msgs.Clock",
            ],
            remappings=[
                ("/world/default/clock", "/clock"),
            ],
            output="screen",
        ),

        # Publish the moving model pose using Gazebo timestamps.
        Node(
            package="nmvr_lidar_mapping",
            executable="gazebo_pose_tf",
            name="gazebo_pose_tf",
            parameters=[{"use_sim_time": True}],
            output="screen",
        ),

        # The lidar is rigidly attached to the current drone model.
        Node(
            package="tf2_ros",
            executable="static_transform_publisher",
            name="lidar_mount_tf",
            arguments=[
                "--x", "0",
                "--y", "0",
                "--z", lidar_z,
                "--roll", "0",
                "--pitch", "0",
                "--yaw", "0",
                "--frame-id", "drone_model",
                "--child-frame-id", "lidar_link",
            ],
            parameters=[{"use_sim_time": True}],
            output="screen",
        ),
        # Filter lidar measurements using the same simulation clock.
        Node(
            package="nmvr_lidar_mapping",
            executable="cloud_filter",
            name="cloud_filter",
            parameters=[{
                "use_sim_time": True,
                "min_range": 0.2,
                "max_range": 50.0,
            }],
            output="screen",
        ),
    ])