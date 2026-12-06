# nmvr-lidar-mapping

![Introduction](assets/project_intro.png)

<details>
  <summary><strong>Table of Contents</strong></summary>

- [Overview](#overview)
- [Technology Stack](#technology-stack)
- [Project Structure](#project-structure)
- [Architecture](#architecture)
- [Custom Drone](#custom-drone)
- [Maps](#maps)
- [Missions](#missions)
- [ROS2 Packages](#ros2-packages)
- [Prerequisites](#prerequisites)
- [Install](#install)
- [Usage](#usage)
- [Results](#results)
- [Demo](#demo)
- [Conclusion](#conclusion)
- [Contributors](#contributors)
- [License](#license)
- [Troubleshooting](#troubleshooting)

</details>

## Overview

<table>
<tr>
<td>

This project focuses on the development of an autonomous aerial LiDAR mapping system based on a custom quadcopter powered by **PX4-Autopilot** and integrated with **ROS 2**.

The system enables a drone to autonomously execute predefined flight missions created and configured using **QGroundControl (QGC)**. Once uploaded to the PX4 flight controller, these missions are executed autonomously while the drone collects LiDAR sensor data to reconstruct the surrounding environment as a three-dimensional (3D) map.

The collected point cloud data is processed using ROS 2 and converted into a 3D occupancy map with **OctoMap**.

The project combines mission planning with QGroundControl, autonomous flight control using PX4, robotic middleware, LiDAR data processing, and 3D environment mapping into a unified system.

</tr>
</td>
</table>

## Technology Stack

The project uses the following technologies and tools:

| Technology | Purpose |
|---|---|
| **PX4-Autopilot** | Flight control and autonomous mission execution |
| **MAVLink** | Telemetry link between PX4 SITL and QGroundControl |
| **QGroundControl (QGC)** | Drone configuration and mission planning |
| **ROS 2 Jazzy** | Communication between software components and sensor data processing |
| **Gazebo Harmonic** | Drone and environment simulation |
| **ros_gz_bridge** | Communication bridge between Gazebo Transport and ROS 2 |
| **OctoMap** | 3D occupancy map generation using LiDAR data |
| **RViz2** | Visualization of point clouds and 3D maps |
| **Python** | Development of ROS 2 packages and processing components |

## Project Structure

```yaml
nmvr-lidar-mapping/
├── assets/                              # Images used in the project documentation
│   ├── custom_drone.png
│   └── project_intro.png
├── docs/                                # Documentations, presentations, etc
├── missions/                            # QGroundControl flight plans
│   ├── default_mission.plan
│   ├── forest_footprint.plan
│   ├── silverton_terrain_survey.plan
│   └── walls_footprint.plan
├── models/                              # Gazebo models
│   ├── forest_grasspatch/
│   ├── forest_oak_tree/
│   ├── forest_pine_tree/
│   └── x500_custom/
├── results/                             # Example OctoMap results
├── rviz/                                # RViz configurations
│   ├── lidar_world.rviz
│   └── saved_map.rviz
├── scripts/                             # Setup, simulation, and inspection tools
│   ├── inspect_world.py
│   ├── run_drone.sh
│   ├── scan.sh
│   ├── setup_worlds.sh
│   └── silverton_landing_pad.py
├── src/                                 # ROS 2 packages
│   ├── coverage_planner/
│   └── nmvr_lidar_mapping/
├── worlds/                              # Gazebo worlds and third-party notices
│   ├── Silverton/
│   │   ├── mesh/
│   │   ├── model.config
│   │   └── Silverton.world
│   ├── default.sdf
│   ├── forest.sdf
│   ├── walls.sdf
│   ├── LICENSE-PX4-GAZEBO-MODELS
│   └── THIRD_PARTY.md
├── .gitignore                           # Git ignore rules
├── compose.yaml                         # Docker Compose configuration
├── Dockerfile                           # Container image definition
├── Dockerfile.dockerignore              # Files excluded from the Docker build context
└── README.md                            # Project overview and usage instructions
```

## Architecture

```mermaid
flowchart TB
    QGC["QGroundControl<br/>Mission Planning"]
    PX4["PX4 Autopilot<br/>Flight Control"]
    GZ["Gazebo Simulation"]
    LIDAR["LiDAR Sensor"]
    BRIDGE["ros_gz_bridge"]
    ROS["ROS 2"]
    PC["Point Cloud Processing"]
    OCTO["OctoMap"]
    RVIZ["RViz2"]
    MAP["3D Map (.ot)"]

    QGC -->|Mission Plan| PX4
    PX4 -->|Control| GZ
    GZ --> LIDAR
    LIDAR --> BRIDGE
    BRIDGE -->|PointCloud2| ROS
    ROS --> PC
    PC --> OCTO
    OCTO --> RVIZ
    OCTO --> MAP
```

...

## Custom Drone

The custom drone is based on the [PX4 X500](https://px4.io/project/s500-v2-2/) quadcopter model. A downward-facing 3D GPU LiDAR sensor has been added beneath the drone to capture point-cloud data for mapping. The sensor publishes its data on the `/lidar` topic at 10 Hz.

<div align="center">
    <img src="assets/custom_drone.png" alt="Drone" width="400">
    <div style="text-align: center; font-size: 12px; color: gray; margin-top: 4px;">
       PX4 X500 with 3D GPU LiDAR
    </div>
</div>

## Maps

The project includes four Gazebo worlds for simulation:

| World | Description |
|---|---|
| `default` | Basic PX4 Gazebo environment for checking the drone and LiDAR setup. |
| `forest` | Forest scene with locally included grass, oak tree, and pine tree models. |
| `walls` | Test scene with four box obstacles for mapping and obstacle-clearance experiments. |
| `Silverton` | Terrain world used for the Silverton survey mission. |

Example OctoMap files are provided in `results/`: `forest_footprint_01.ot.gz` and `walls_demo_01.ot.gz`.

+ добавить картинки

## Missions

The `missions/` directory contains QGroundControl plan files for the default flight and survey patterns in the included worlds:

| Plan | Purpose |
|---|---|
| `default_mission.plan` | Basic PX4 SITL mission. |
| `forest_footprint.plan` | Coverage flight over the forest scene. |
| `silverton_terrain_survey.plan` | Terrain survey in Silverton. |
| `walls_footprint.plan` | Coverage flight through the walls test scene. |

Open a plan in QGroundControl's Plan View and verify its location and altitude against the selected Gazebo world before starting a flight.

* добавить картинки

## ROS 2 Packages

The `src/` directory contains two ROS 2 Python packages:

| Package | Purpose |
|---|---|
| `nmvr_lidar_mapping` | Bridges Gazebo simulation data into ROS 2, publishes drone transforms, filters LiDAR point clouds, and builds 3D occupancy maps with OctoMap. |
| `coverage_planner` | Generates a grid-based coverage route around configured rectangular obstacles and publishes the path, planning grid, and visualization markers for RViz. |

## Prerequisites

The project uses Docker and includes **ROS 2 Jazzy**, **PX4 SITL**, **Gazebo**, and their dependencies. No direct installation of these tools on the host machine is required.

### Operating System

| Platform | Requirements |
|---|---|
| **Linux** | Ubuntu 22.04 / 24.04 or Linux Mint 21 / 22 (X11 recommended) |
| **Windows** | Windows 11 with WSL2 and WSLg enabled |

### Required Software

| Software | Requirements / Purpose |
|---|---|
| **Docker Engine** | v24.0 or later |
| **Docker Compose** | v2 |
| **Git** | Required to clone the repository |
| **x11-xserver-utils** | Required on Linux for GUI forwarding (`xhost`) |

<details><summary><strong>Linux-specific configuration</strong></summary>

To run Docker without `sudo`, add your user to the `docker` group:

```bash
sudo usermod -aG docker $USER
```

Log out and back in to apply the changes.

</details>
  
### Hardware and Graphics

| Component | Requirements |
|---|---|
| **RAM** | 8 GB minimum; 16 GB recommended |
| **Disk Space** | 15–20 GB of free space |
| **Intel / AMD GPU (Linux)** | Mesa drivers with `/dev/dri` access |
| **NVIDIA GPU (Linux)** | Proprietary drivers and NVIDIA Container Toolkit |
| **WSL2 GPU (Windows)** | Updated Windows GPU drivers with WSLg support (`/dev/dxg`) |

## Install

```bash
# Clone the repository
git clone https://github.com/dmytro-varich/nmvr-lidar-mapping.git
cd nmvr-lidar-mapping

# Build the Docker image and start the container
docker compose up -d --build

# Enter the ROS 2 container
docker compose exec ros2_jazzy bash

# Source the ROS 2 environment
source /opt/ros/jazzy/setup.bash

# Build the ROS 2 workspace
colcon build --symlink-install

# Source the workspace
source install/setup.bash
```

## Usage

...

## Results

...I think it will be screenshots of scanned 3d map results 

## Demo

...video here

## Conclusion

...

## Contributors

- **Dmytro Varich** ([GitHub](https://github.com/dmytro-varich), [LinkedIn](https://sk.linkedin.com/in/dvar1ch))
- **Daniil Sputai** ([GitHub](https://github.com/Sputaiok1925), [LinkedIn](https://sk.linkedin.com/in/daniil-sputai-69b447318))

## License

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)

This project is licensed under the MIT License.
See the [LICENSE](LICENSE) file for more details.

## Troubleshooting

If you encounter any issues while installing, configuring, or running the project, please report them by creating a [GitHub Issue](https://github.com/dmytro-varich/nmvr-lidar-mapping/issues).

Include a description of the problem, steps to reproduce it, and relevant error messages or logs.