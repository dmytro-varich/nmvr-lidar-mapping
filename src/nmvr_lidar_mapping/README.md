# nmvr_lidar_mapping

A ROS 2 package that bridges Gazebo data, publishes drone and LiDAR transforms, filters LiDAR point clouds, and builds 3D occupancy maps with OctoMap. The `gazebo_pose_tf` node publishes the timestamped `world → drone_model` transform. `cloud_filter` filters `/lidar/points` to finite XYZ returns within 0.35–50 m and publishes `/mapping/points_filtered`. The launch file also bridges simulation time, publishes the static `drone_model → lidar_link` transform, and starts `octomap_server`.
