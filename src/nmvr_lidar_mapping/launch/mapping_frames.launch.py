"""Connect simulation time and the drone's coordinate frames."""

from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node
from launch_ros.parameter_descriptions import ParameterValue


def generate_launch_description():
    lidar_z = LaunchConfiguration("lidar_z")
    world = LaunchConfiguration("world")
    capture_flag = ParameterValue(LaunchConfiguration("capture_flag"), value_type=str)
    clock_topic = ["/world/", world, "/clock"]
    pose_topic = ["/world/", world, "/pose/info"]

    return LaunchDescription([
        DeclareLaunchArgument(
            "lidar_z",
            default_value="0.16",
            description="Lidar height relative to the drone model origin.",
        ),
        DeclareLaunchArgument("world", default_value="default"),
        DeclareLaunchArgument("capture_flag", default_value=""),
        # Sprístupni čas simulácie z Gazeba v ROS.
        Node(
            package="ros_gz_bridge",
            executable="parameter_bridge",
            name="simulation_clock_bridge",
            arguments=[clock_topic + ["@rosgraph_msgs/msg/Clock[gz.msgs.Clock"]],
            remappings=[(clock_topic, "/clock")],
            output="screen",
        ),

        # Zverejni polohu modelu s časovou značkou Gazeba.
        Node(
            package="nmvr_lidar_mapping",
            executable="gazebo_pose_tf",
            name="gazebo_pose_tf",
            parameters=[{"use_sim_time": True, "pose_topic": pose_topic}],
            output="screen",
        ),

        # LiDAR má pevnú polohu vzhľadom na telo dronu.
        Node(
            package="tf2_ros",
            executable="static_transform_publisher",
            name="lidar_mount_tf",
            arguments=[
                "--x", "0", "--y", "0", "--z", lidar_z,
                "--roll", "0", "--pitch", "0", "--yaw", "0",
                "--frame-id", "drone_model",
                "--child-frame-id", "lidar_link",
            ],
            parameters=[{"use_sim_time": True}],
            output="screen",
        ),
        # Filter používa rovnaký čas simulácie.
        Node(
            package="nmvr_lidar_mapping",
            executable="cloud_filter",
            name="cloud_filter",
            parameters=[{
                "use_sim_time": True,
                "min_range": 0.35,  # Odstráň odrazy od podvozku x500.
                "max_range": 50.0,
                "capture_flag": capture_flag,
            }],
            output="screen",
        ),
        # Vytvor 3D mapu obsadenosti z filtrovaných skenov.
        Node(
            package="octomap_server",
            executable="octomap_server_node",
            name="octomap_server",
            parameters=[{
                "use_sim_time": True,
                "frame_id": "world",
                "base_frame_id": "drone_model",
                "resolution": 0.2,
                "sensor_model.max_range": 50.0,
                "filter_ground": False,
            }],
            remappings=[("cloud_in", "/mapping/points_filtered")],
            output="screen",
        ),
    ])
