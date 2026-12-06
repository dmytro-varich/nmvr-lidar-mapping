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

The following table presents the technologies and tools used in the project, along with their respective roles in the system.

| Technology | Role in this project |
| :--- | :--- |
| Docker and Docker Compose | Build the Linux development environment, start the ros2_jazzy service, and mount the project directory at /workspace. |
| PX4 Autopilot (SITL) | Runs the software-in-the-loop flight controller and executes autonomous missions uploaded from QGroundControl. The PX4 source revision is pinned in the Dockerfile. |
| Gazebo Harmonic | Simulates the drone, sensors, physics, and test environments. |
| SDF (Simulation Description Format) | Defines simulation worlds, drone models, sensors, physical properties, and resource references. |
| QGroundControl (QGC) | Used to create, configure, and upload .plan mission files to PX4, as well as monitor the simulated vehicle. |
| MAVLink | Provides communication between QGroundControl and the PX4 flight controller, including mission transfer and vehicle telemetry. |
| ROS 2 Jazzy, ros_gz_bridge, and TF2 | Connect simulation data to ROS 2, transfer LiDAR point clouds and simulation time, and manage coordinate transformations between the world, drone, and LiDAR frames. |
| Python, NumPy, Pillow, and Bash | Implement ROS 2 nodes and utility scripts for point cloud filtering, pose handling, SDF inspection, Silverton terrain processing, and workflow automation. |
| OctoMap and octomap_server | Generate a probabilistic 3D occupancy map from filtered LiDAR point clouds. The mapping configuration uses a resolution of 0.20 m, and maps can be saved in the .ot format. |
| RViz2 | Visualizes LiDAR point clouds, coordinate frames, and OctoMap data using the project's RViz configurations. |

## Project Structure

```yaml
nmvr-lidar-mapping/
├── assets/                                # Images used in the project documentation
├── missions/                              # Mission plans for import into QGroundControl
│   ├── default_mission.plan               # Original long mission plan for the default world
│   ├── forest_footprint.plan              # Route following the forest perimeter
│   ├── silverton_terrain_survey.plan      # Terrain survey with varying flight altitude
│   └── walls_footprint.plan               # Lawn-mower route over the walled area
│
├── models/                                # Drone models and local forest assets
│   ├── forest_grasspatch/                 # Textured grass patch model
│   │   ├── materials/                     # Grass materials
│   │   │   ├── scripts/                   # Material definitions
│   │   │   │   └── grass.material         # Grass material parameters
│   │   │   └── textures/                  # Material textures
│   │   │       └── grass_dry.png          # Dry grass texture
│   │   ├── model.config                   # Model metadata
│   │   └── model.sdf                      # Patch geometry and collision
│   │
│   ├── forest_oak_tree/                   # Oak tree model
│   │   ├── materials/                     # Oak tree materials
│   │   │   ├── scripts/                   # Material scripts and shaders
│   │   │   │   ├── caster_fp.glsl         # Fragment shader for shadow casting
│   │   │   │   После посадки скрипт закрывает запись, сохраняет полное дерево .ot и открывает его в RViz. Для ручного Land в Silverton скрипт может добавить площадку в точке посадки PX4 по высотной карте сцены.├── caster_vp.glsl         # Vertex shader for shadow casting
│   │   │   │   └── oak_tree.material      # Oak bark and canopy materials
│   │   │   └── textures/                  # Oak tree textures
│   │   │       ├── bark_diffuse.png       # Bark texture
│   │   │       └── branch_diffuse.png     # Branch and foliage texture
│   │   ├── meshes/                        # 3D geometry
│   │   │   └── oak_tree.dae               # Oak tree mesh in COLLADA format
│   │   ├── model.config                   # Model metadata
│   │   └── model.sdf                      # Trunk, canopy, collision and materials
│   │
│   ├── forest_pine_tree/                  # Pine tree model
│   │   ├── materials/                     # Pine tree materials
│   │   │   ├── scripts/                   # Material scripts and shaders
│   │   │   │   ├── caster_fp.glsl         # Fragment shader for shadow casting
│   │   │   │   ├── caster_vp.glsl         # Vertex shader for shadow casting
│   │   │   │   └── pine_tree.material     # Pine bark and canopy materials
│   │   │   └── textures/                  # Pine tree textures
│   │   │       ├── bark_diffuse.png       # Bark texture
│   │   │       └── branch_2_diffuse.png   # Branch and needle texture
│   │   ├── meshes/                        # 3D geometry
│   │   │   └── pine_tree.dae              # Pine tree mesh in COLLADA format
│   │   ├── model.config                   # Model metadata
│   │   └── model.sdf                      # Trunk, canopy, collision and materials
│   │
│   └── x500_custom/                       # Custom quadcopter model for mapping
│       ├── model.config                   # Drone model metadata
│       └── model.sdf                      # X500 base, motors and GPU LiDAR sensor
│
├── results/                               # Ready-to-use OctoMap trees result examples
│   ├── forest_footprint_01.ot.gz          # Result of the forest survey
│   └── walls_demo_01.ot.gz                # Result of the walls survey
│
├── rviz/                                  # RViz configurations
│   ├── lidar_world.rviz                   # RViz configuration for LiDAR and world visualization
│   └── saved_map.rviz                     # RViz configuration for saved maps
│
├── scripts/                               # Utility and execution scripts
│   ├── container.sh                       # Select and start the host configuration
│   ├── inspect_world.py                   # SDF geometry analysis and mission planning hints
│   ├── scan.sh                            # Start, save and view commands for demonstrations
│   └── silverton_landing_pad.py           # Creates a landing pad for early landing in Silverton
│
├── src/                                   # ROS 2 packages
│   ├── coverage_planner/                  # Coverage planning prototype
│   │   ├── coverage_planner/              # Python planner modules
│   │   │   ├── __init__.py                # Python package initialization
│   │   │   ├── coverage.py                # Basic lawn-mower pattern and path length calculation
│   │   │   ├── grid_coverage.py           # Traversal of free grid cells and path connection
│   │   │   ├── grid_map.py                # Grid model, obstacles and coordinate conversion
│   │   │   ├── grid_planner.py            # A* algorithm for connecting coverage passes
│   │   │   └── planner_node.py            # ROS 2 node publishing paths, grids and markers
│   │   ├── resource/                      # ament package registration
│   │   │   └── coverage_planner           # Package marker in the ament index
│   │   ├── rviz/                          # Planning visualization configurations
│   │   │   └── coverage.rviz              # Grid, path and coverage markers
│   │   ├── test/                          # Code quality tests
│   │   │   ├── test_copyright.py          # Copyright header checks
│   │   │   ├── test_flake8.py             # Python style checks
│   │   │   └── test_pep257.py             # Docstring checks
│   │   ├── package.xml                    # ROS 2 package metadata and dependencies
│   │   ├── setup.cfg                      # Executable installation paths
│   │   └── setup.py                       # Package build configuration and entry points
│   │
│   └── nmvr_lidar_mapping/                # Main mapping package
│       ├── launch/                        # ROS 2 launch files
│       │   └── mapping_frames.launch.py   # Clock bridge, TF, filtering and OctoMap setup
│       ├── nmvr_lidar_mapping/            # Python mapping modules
│       │   ├── __init__.py                # Python package initialization
│       │   ├── cloud_filter.py            # XYZ validation, range filtering and recording mode
│       │   └── gazebo_pose_tf.py          # Converts Gazebo pose data into dynamic TF
│       ├── resource/                      # ament package registration
│       │   └── nmvr_lidar_mapping         # Package marker in the ament index
│       ├── test/                          # Code quality tests
│       │   ├── test_copyright.py          # Copyright header checks
│       │   ├── test_flake8.py             # Python style checks
│       │   └── test_pep257.py             # Docstring checks
│       ├── package.xml                    # ROS 2 package metadata and dependencies
│       ├── setup.cfg                      # Executable installation paths
│       ├── setup.py                       # Package build configuration, launch files and node entry points
│       ├── LICENSE                        # License file
│
├── worlds/                                # Gazebo simulation environments
│   └── Silverton/                         # Mountain environment and its resources
│       ├── mesh/                          # Terrain map images
│       │   ├── aerial.png                 # Terrain color texture
│       │   ├── height_map.png             # Height map used for terrain geometry
│       │   └── normal_map.png             # Normal map used for lighting
│       ├── LICENSE-PX4-GAZEBO-MODELS      # License for reused world assets
│       ├── THIRD_PARTY.md                 # Sources and licenses of worlds and models
│       ├── default.sdf                    # Default flat environment
│       ├── forest.sdf                     # Environment populated with grass and trees
│       ├── walls.sdf                      # Area with wall geometry
│       ├── Silverton.world                # Physics, lighting, sensors and terrain height map
│       └── model.config                   # Silverton resource metadata
│
├── .gitignore                             # Git ignore rules
├── compose.yaml                           # Shared Compose configuration
├── compose.linux.yaml                     # X11 and XWayland settings
├── compose.wsl.yaml                       # WSLg settings
├── Dockerfile                             # Container image definition
├── Dockerfile.dockerignore                # Files excluded from the Docker build context
├── LICENSE                                # License file
└── README.md                              # Project overview and usage instructions
```


## Architecture

```mermaid
flowchart LR
    M["Миссия .plan"] --> Q["QGroundControl"]
    Q -->|"MAVLink"| P["PX4 SITL"]
    P <-->|"Датчики и команды двигателям"| G["Gazebo · мир и x500_custom"]
    G -->|"GPU LiDAR · PointCloudPacked"| B["ros_gz_bridge"]
    B -->|"/lidar/points · PointCloud2"| F["cloud_filter"]
    F -->|"/mapping/points_filtered"| O["octomap_server · 0,20 м"]
    G -->|"Поза модели · время симуляции"| T["TF2 и /clock"]
    T --> O
    O -->|"После посадки"| S["maps - файл .ot"]
    S --> V["RViz 2"]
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
| [`nmvr_lidar_mapping`](src/nmvr_lidar_mapping/README.md) | Integrates Gazebo simulation data with ROS 2, publishes drone transforms, filters LiDAR point clouds, and generates 3D occupancy maps using OctoMap. |
| [`coverage_planner`](src/coverage_planner/README.md) | Generates grid-based coverage paths around configured rectangular obstacles using A* path planning and publishes the resulting path, planning grid, and visualization markers for RViz. |

> coverage_planner — a separate planning prototype. This package is not integrated into the project's main scanning workflow and is not used to generate or execute flight missions for terrain scanning. It was developed as an experimental implementation of grid-based coverage path planning.

## Prerequisites

The project uses Docker and includes **ROS 2 Jazzy**, **PX4 SITL**, **Gazebo**, and their dependencies. No direct installation of these tools on the host machine is required.

### Operating System

| Platform | Requirements |
|---|---|
| **Linux** | Linux desktop with X11 or XWayland (e.g. Ubuntu 24.04) |
| **Windows** | Windows 11 with WSL2 and WSLg enabled |

### Required Software

| Software | Requirements / Purpose |
|---|---|
| **Docker** | Docker Engine with Compose v2 on Linux or Docker Desktop 4.34+ on Windows |
| **Git** | Required to clone the repository |
| **QGroundControl** | Host desktop app with UDP auto-connect enabled on port 14550 |

- **Windows:** Enable the Ubuntu distribution under **Docker Desktop → Settings → Resources → WSL Integration**. Enable **Host networking** under **Settings → Resources → Network**. Run the commands in Ubuntu WSL with WSLg active.
- **Linux:** Run the commands as your desktop user. The Docker Engine must be accessible to that user, and the desktop session must provide `DISPLAY` and a readable X11 authorization file (`XAUTHORITY` or `~/.Xauthority`). A Wayland desktop needs XWayland for Gazebo and RViz.

### Hardware and Graphics

| Component | Requirements |
|---|---|
| **RAM** | 8 GB minimum; 16 GB recommended |
| **Disk Space** | 15–20 GB of free space |
| **Linux graphics** | Mesa hardware rendering via `/dev/dri` when available. |
| **WSL2 GPU (Windows)** | Updated Windows graphics drivers for WSLg hardware rendering via `/dev/dxg`. |

The launcher uses software rendering when the graphics device is unavailable. Use `NMVR_SOFTWARE_RENDERING=1 ./scripts/container.sh up` to force software rendering if hardware rendering fails.

## Install

Open an Ubuntu WSL terminal on Windows or a desktop terminal on Linux.

```bash
git clone https://github.com/dmytro-varich/nmvr-lidar-mapping.git
cd nmvr-lidar-mapping
./scripts/container.sh up
```

The launcher selects the graphics configuration for the current host. Both configurations use the same Dockerfile and mount the project at `/workspace`. The image builds PX4 and the mapping package. The first build needs internet access.

## Usage

Start QGroundControl on the host. Run one of these commands from the project directory on WSL or Linux.

```bash
./scripts/scan.sh start forest   --plan forest_footprint         --output forest_01
./scripts/scan.sh start walls    --plan walls_footprint          --output walls_01
./scripts/scan.sh start Silverton --plan silverton_terrain_survey --output silverton_01
./scripts/scan.sh start default  --plan default_mission          --output default_01
```

1. When QGroundControl connects, open the plan printed in the terminal using **Plan Flight → File → Open**, then select **Upload**.
2. Wait for **Ready To Fly** and select **Exit Plan → Start Mission**. Mapping starts at takeoff.
3. After landing, wait for `Saved: maps/<name>.ot` and RViz. Stop the simulation with **Ctrl+C** before starting another flight. Use a fresh `--output` name for each run.

To create your own mission, start the world without `--plan` and save the new QGroundControl plan in `missions/`. Use `./scripts/container.sh down` when you finish.

## Results

The repository includes OctoMaps from the forest and walls flights. Extract one into `maps/` and open it directly in RViz.

```bash
mkdir -p maps
gzip -dc results/forest_footprint_01.ot.gz > maps/forest_example.ot
./scripts/scan.sh view forest_example

gzip -dc results/walls_demo_01.ot.gz > maps/walls_example.ot
./scripts/scan.sh view walls_example
```

In RViz, **OctoMap** shows occupied voxel centers and **Voxel Boxes (0.20 m)** shows cubes colored by height. The **Occupied Voxels** display uses the stored voxel sizes.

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