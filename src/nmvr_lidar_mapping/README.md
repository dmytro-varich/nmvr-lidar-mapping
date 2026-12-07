# nmvr_lidar_mapping

`nmvr_lidar_mapping` is a ROS 2 package for building 3D occupancy maps from LiDAR data in PX4/Gazebo simulation. It connects Gazebo sensor and pose data to ROS 2 and uses OctoMap to create the map.

## How It Works

The [`mapping_frames.launch.py`](./nmvr_lidar_mapping/launch/mapping_frames.launch.py) launch file starts the mapping pipeline:

1. `ros_gz_bridge` forwards the Gazebo simulation clock to ROS 2 `/clock`.
2. `gazebo_pose_tf` reads the drone pose from Gazebo and publishes the timestamped `world → drone_model` transform.
3. `static_transform_publisher` publishes the fixed `drone_model → lidar_link` transform (default LiDAR height: 0.16 m).
4. `cloud_filter` filters `/lidar/points`, keeping finite XYZ points between 0.35 m and 50 m, and publishes `/mapping/points_filtered` with the input cloud's timestamp and frame.
5. `octomap_server` consumes the filtered cloud and builds an occupancy map in the `world` frame at 0.20 m resolution.

> The [`scan.sh`](https://github.com/dmytro-varich/nmvr-lidar-mapping/blob/main/scripts/scan.sh) script launches the simulation and mapping pipeline and can save the resulting OctoMap.

## Contributors

- **Dmytro Varich**

   [![GitHub](https://img.shields.io/badge/GitHub-Profile-181717?logo=github&logoColor=white)](https://github.com/dmytro-varich) [![LinkedIn](https://img.shields.io/badge/LinkedIn-Profile-0A66C2?logo=linkedin&logoColor=white)](https://sk.linkedin.com/in/dvar1ch)
- **Daniil Sputai**

   [![GitHub](https://img.shields.io/badge/GitHub-Profile-181717?logo=github&logoColor=white)](https://github.com/Sputaiok1925) [![LinkedIn](https://img.shields.io/badge/LinkedIn-Profile-0A66C2?logo=linkedin&logoColor=white)](https://sk.linkedin.com/in/daniil-sputai-69b447318)

## License

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)

This project is licensed under the MIT License.
See the [LICENSE](LICENSE) file for more details.
