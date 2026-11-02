#!/bin/bash

# Exit immediately if a command exits with a non-zero status
set -e

# Default values for arguments
WORLD="default"
POSE="0,0,0,0,0,0"

# Parse command line arguments
while [[ "$#" -gt 0 ]]; do
    case $1 in
        -w|--world) WORLD="$2"; shift ;;
        -p|--pose) POSE="$2"; shift ;;
        *) echo "Unknown parameter passed: $1"; exit 1 ;;
    esac
    shift
done

echo "=== Preparing Environment for PX4 SITL & Gazebo Harmonic ==="

# 1. Export necessary simulation resource paths
export GZ_SIM_RESOURCE_PATH=/workspace/models:/PX4-Autopilot/Tools/simulation/gz/models:/PX4-Autopilot/Tools/simulation/gz/worlds:/root/.gz/fuel/fuel.gazebosim.org/openrobotics/models:/root/.gz/fuel/fuel.gazebosim.org/unz/worlds:/opt/ros/jazzy/share

# 2. Ensure custom model symlink is up to date
ln -sf /workspace/models/x500_custom /PX4-Autopilot/Tools/simulation/gz/models/x500_custom
echo "-> Custom model symlink verified."

# 3. Start ROS 2 bridge for 3D PointCloud in the background so teammates can receive data
echo "-> Starting ros_gz_bridge for /lidar/points..."
ros2 run ros_gz_bridge parameter_bridge /lidar/points@sensor_msgs/msg/PointCloud2[gz.msgs.PointCloudPacked &
BRIDGE_PID=$!

# Cleanup background bridge on script exit
trap "kill $BRIDGE_PID 2>/dev/null || true" EXIT

# 4. Launch PX4 SITL with specified world and pose
echo "=== Launching PX4 SITL ==="
echo "World: $WORLD | Pose: $POSE"

cd /PX4-Autopilot
PX4_GZ_WORLD="$WORLD" \
PX4_SYS_AUTOSTART=4001 \
PX4_GZ_MODEL=x500_custom \
PX4_GZ_MODEL_POSE="$POSE" \
./build/px4_sitl_default/bin/px4
