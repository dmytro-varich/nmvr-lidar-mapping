# nmvr-lidar-mapping

![Introduction](assets/project_intro.png)

<details>
  <summary><strong>Table of Contents</strong></summary>

- [Overview](#overview)
- [Technology Stack](#technology-stack)
- [Project Structure](#project-structure)
- [Pipeline](#pipeline)
- [Custom Drone](#custom-drone)
- [Worlds](#worlds)
- [Missions](#missions)
- [ROS2 Packages](#ros2-packages)
- [Prerequisites](#prerequisites)
- [Install](#install)
- [Usage](#usage)
- [Results](#results)
- [Demo](#demo)
- [Conclusion](#conclusion)
- [Resources](#resources)
- [Contributors](#contributors)
- [License](#license)
- [Troubleshooting](#troubleshooting)

</details>

## Overview

<table>
<tr>
<td>

This project implements a simulated aerial LiDAR mapping system using a custom PX4 X500 quadcopter model, **PX4 SITL**, **Gazebo**, and **ROS 2**.

Flight missions are prepared in **QGroundControl (QGC)** and uploaded to PX4 SITL. In Gazebo, the simulated drone follows the mission while its LiDAR collects point-cloud data.

ROS 2 filters the point clouds, and **OctoMap** combines them into a 3D occupancy map using the drone's pose from Gazebo ground truth. This is mapping with a known simulated pose, not SLAM.

Together, these components demonstrate an end-to-end workflow for autonomous mission execution and LiDAR mapping in simulation.

</tr>
</td>
</table>

## Technology Stack

The project uses the following tools across mission control, simulation, and mapping:

| Area | Technologies | Role |
|---|---|---|
| Mission control | [QGroundControl](https://docs.qgroundcontrol.com/), [MAVLink](https://mavlink.io/en/) | Plan and upload missions, then monitor the simulated vehicle over MAVLink. |
| Flight and simulation | [PX4 SITL](https://docs.px4.io/main/en/), [Gazebo Harmonic](https://gazebosim.org/docs/harmonic/), [SDFormat](http://sdformat.org/spec) | Run the flight controller and simulate the drone, sensors, and worlds. |
| Robotics middleware | [ROS 2 Jazzy](https://docs.ros.org/en/jazzy/), [ros_gz_bridge](https://github.com/gazebosim/ros_gz), [TF2](https://docs.ros.org/en/jazzy/Concepts/Intermediate/About-Tf2.html) | Connect Gazebo data to ROS 2 and manage point clouds, simulation time, and coordinate frames. |
| Mapping and visualization | [OctoMap](https://github.com/OctoMap/octomap), [octomap_server](https://github.com/OctoMap/octomap_mapping), [RViz 2](https://docs.ros.org/en/jazzy/p/rviz2/) | Build 3D occupancy maps from LiDAR data and visualize scans and saved maps. |
| Project tooling | [Docker Compose](https://docs.docker.com/compose/), [Python](https://docs.python.org/3/), [NumPy](https://numpy.org/doc/), [Pillow](https://pillow.readthedocs.io/), [Bash](https://www.gnu.org/software/bash/manual/) | Build and run the environment, process sensor and terrain data, and automate the workflow. |

## Project Structure

<details>
<summary><strong>See project structure</strong></summary>

```yaml
nmvr-lidar-mapping/
├── assets/                                # Images used in the project documentation
├── docs/                                  # Documentations, presentations, etc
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
│   │   │   │   ├── caster_vp.glsl         # Vertex shader for shadow casting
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
│   ├── forest_footprint_01.ot             # Result of the forest survey
│   └── walls_demo_01.ot                   # Result of the walls survey
│
├── rviz/                                  # RViz configurations
│   ├── lidar_world.rviz                   # RViz configuration for LiDAR and world visualization
│   └── saved_map.rviz                     # RViz configuration for saved maps
│
├── scripts/                               # Utility and execution scripts
│   ├── container.sh                       # Build, start and stop the Docker container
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
│   │   ├── setup.py                       # Package build configuration and entry points
│   │   ├── LICENSE                        # License file
│   │   └── README.md                      # Package readme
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
│       └── README.md                      # Package readme
│
├── worlds/                                # Gazebo simulation environments
│   ├── default.sdf                        # Default flat environment
│   ├── forest.sdf                         # Environment populated with grass and trees
│   ├── walls.sdf                          # Area with wall geometry
│   ├── LICENSE-PX4-GAZEBO-MODELS          # License for reused world assets
│   ├── THIRD_PARTY.md                     # Sources and licenses of worlds and models
│   └── Silverton/                         # Mountain environment and its resources
│       ├── mesh/                          # Terrain map images
│       │   ├── aerial.png                 # Terrain color texture
│       │   ├── height_map.png             # Height map used for terrain geometry
│       │   └── normal_map.png             # Normal map used for lighting
│       ├── Silverton.world                # Physics, lighting, sensors and terrain height map
│       └── model.config                   # Silverton resource metadata
│
├── .gitignore                             # Git ignore rules
├── .gitattributes                         # Git attributes
├── compose.linux.yaml                     # Linux Docker Compose overrides
├── compose.wsl.yaml                       # WSL Docker Compose overrides
├── compose.yaml                           # Docker Compose configuration
├── Dockerfile                             # Container image definition
├── Dockerfile.dockerignore                # Files excluded from the Docker build context
├── LICENSE                                # License file
└── README.md                              # Project overview and usage instructions
```

</details>


## Pipeline

```mermaid
flowchart LR
    M["Mission .plan"] --> Q["QGroundControl"]
    Q -->|"MAVLink"| P["PX4 SITL"]
    P <-->|"Sensor data & motor commands"| G["Gazebo · world & x500_custom"]
    G -->|"GPU LiDAR · PointCloudPacked"| B["ros_gz_bridge"]
    B -->|"/lidar/points · PointCloud2"| F["cloud_filter"]
    F -->|"/mapping/points_filtered"| O["octomap_server · 0.20 m"]
    G -->|"Model pose"| T["gazebo_pose_tf"]
    T -->|"/tf · world → drone_model"| O
    L["static_transform_publisher"] -->|"/tf · drone_model → lidar_link"| O
    G -->|"Simulation clock"| C["ros_gz_bridge · /clock"]
    C -.->|"Simulated time"| F
    C -.-> O
    A["scan.sh · flight monitor"] -.->|"Enable capture after takeoff"| F
    A -->|"Save after landing"| N["octomap_saver_node"]
    O -->|"Full occupancy tree"| N
    N -->|".ot file"| S["Saved map"]
    S --> V["RViz 2"]
```

The `scan.sh` script coordinates the launch of the Gazebo world, ROS 2 mapping nodes, and PX4 SITL with the `x500_custom` vehicle model. The flight mission is uploaded to the running PX4 instance through QGroundControl.

Gazebo simulates the drone's movement and LiDAR sensor. The simulated LiDAR generates `PointCloudPacked` point clouds at 10 Hz. The `ros_gz_bridge` converts them into ROS 2 `PointCloud2` messages, which `cloud_filter` filters for finite XYZ points within the configured 0.35–50 m range before publishing them to `/mapping/points_filtered`.

The `gazebo_pose_tf` node publishes the drone's pose from Gazebo as the `world → drone_model` transform. A static transform defines the LiDAR's position relative to the drone (`drone_model → lidar_link`), and Gazebo simulation time is published to ROS 2 as `/clock`. OctoMap uses the cloud timestamps and these transforms to place LiDAR measurements in the `world` frame. It marks voxels hit by a ray as occupied and the traversed voxels as free. Since the pose comes directly from Gazebo ground truth, this is 3D mapping with a known external pose, not SLAM.

The `scan.sh` script monitors PX4's flight state and enables point-cloud forwarding after takeoff. On landing, it disables further capture, waits briefly for the final scans, saves the complete occupancy tree to an `.ot` file, and opens the map in RViz 2. The ROS 2 nodes remain running until the scan process is stopped.

## Custom Drone

The custom drone is based on the [PX4 X500](https://px4.io/project/s500-v2-2/) quadcopter model. A downward-facing 3D GPU LiDAR sensor has been added beneath the drone to capture point-cloud data for mapping. It publishes Gazebo point clouds at 10 Hz on `/lidar`, which the bridge exposes to ROS 2 on `/lidar/points`.

<div align="center">
    <img src="assets/custom_drone.png" alt="Drone" width="400">
    <div style="text-align: center; font-size: 12px; color: gray; margin-top: 4px;">
       PX4 X500 with 3D GPU LiDAR
    </div>
</div>

## Worlds

The `worlds/` directory includes Gazebo worlds for simulation:

| **World** | **Preview** | **Description** |
|---|:---:|---|
| `default` | ![Default Gazebo world](assets/worlds/default_world.png) | A large, flat light-gray ground plane with the X500 quadrotor and its propellers visible near the center. |
| `forest` | ![Forest Gazebo world](assets/worlds/forest_world.png) | A rocky, dirt-colored clearing covered with grass patches and surrounded by many oak and pine trees. |
| `walls` | ![Walls Gazebo world](assets/worlds/walls_world.png) | A flat gray area with four tall gray box walls arranged into a simple maze-like layout. |
| `Silverton` | ![Silverton Gazebo world](assets/worlds/silverton_world.png) | A wide textured mountain terrain with brown ridges and slopes beneath a blue sky with scattered clouds. Created with [Gazebo Terrain Generator](https://github.com/saiaravind19/gazebo_terrain_generator). |

## Missions

The `missions/` directory contains QGroundControl mission plans for coverage and survey flights in the included worlds:

| **Mission** | **Preview** | **Description** |
|---|:---:|---|
| `default_mission.plan` | ![Default mission](assets/missions/default_mission.png) | Coverage mission for the `default` world with parallel flight tracks. |
| `forest_footprint.plan` | ![Forest footprint mission](assets/missions/forest_mission.png) | Coverage mission for the `forest` world with parallel flight tracks around the scene. |
| `walls_footprint.plan` | ![Walls footprint mission](assets/missions/walls_mission.png) | Coverage mission for the `walls` world with a lawn-mower flight pattern. |
| `silverton_terrain_survey.plan` | ![Silverton terrain survey mission](assets/missions/silverton_mission.png) | Terrain survey mission for the `Silverton` world with varying waypoint altitudes. |

## ROS 2 Packages

The `src/` directory contains ROS 2 Python packages:

| Package | Purpose |
|---|---|
| [`nmvr_lidar_mapping`](src/nmvr_lidar_mapping/README.md) | Integrates Gazebo simulation data with ROS 2, publishes drone transforms, filters LiDAR point clouds, and generates 3D occupancy maps using OctoMap. |
| [`coverage_planner`](src/coverage_planner/README.md) | Generates grid-based coverage paths around configured rectangular obstacles using A* path planning and publishes the resulting path, planning grid, and visualization markers for RViz. |

> [`coverage_planner`](src/coverage_planner/README.md) — a separate planning prototype. This package is not integrated into the project's main scanning workflow and is not used to generate or execute flight missions for terrain scanning. It was developed as an experimental implementation of grid-based coverage path planning.

## Prerequisites

Docker provides the software environment and dependencies needed to run the project's simulation and mapping workflow.

### Host requirements

| Platform | Requirements |
|---|---|
| **Linux** | Ubuntu 22.04 / 24.04 or Linux Mint 21 / 22, with an X11/XWayland desktop |
| **Windows** | Windows 11 with WSL2 and WSLg enabled; install QGroundControl on Windows |

### Required Software

| Install on the host | Requirement |
|---|---|
| **Docker Engine and Docker Compose** | Docker Engine v24.0+ and Compose v2 |
| **Git** | To clone the repository |
| **QGroundControl** | To upload mission plans and monitor the vehicle |

<details><summary><strong>Linux-specific configuration</strong></summary>

<br>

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

# Build the image and start the container (auto-detects Linux or WSL)
bash ./scripts/container.sh up
```

```bash
# Stop and remove the container when you are done
bash ./scripts/container.sh down
```

## Usage

Run an included world using `scan.sh`. Before takeoff, open the corresponding plan in QGroundControl: **Plan Flight → File → Open**, select the `.plan` file from `missions/`, then press **Upload**.

```bash
bash ./scripts/scan.sh start default --plan default_mission --output default_scan
bash ./scripts/scan.sh start forest --plan forest_footprint --output forest_scan
bash ./scripts/scan.sh start walls --plan walls_footprint --output walls_scan
bash ./scripts/scan.sh start Silverton --plan silverton_terrain_survey \
    --output silverton_scan
```

Completed scans are saved to `results/<name>.ot` and can be opened in RViz:

```bash
bash ./scripts/scan.sh view forest_scan
```

> Stop the current world by pressing **Ctrl+C** before launching the next one.

## Results

The `results/` directory contains the results of mission surveys as 3D OctoMap `.ot` files. The GIFs below show examples of generated OctoMap results from survey missions.

| Forest mapping | Walls mapping |
|---|---|
| ![Forest mapping result](assets/results/forest_result.gif) | ![Walls mapping result](assets/results/walls_result.gif) |

## Demo

The video demonstrates how to start a Forest world scan and visualize the resulting 3D map.

- [Watch the demo (MP4)](assets/demo.mp4)
- [Watch the demo on YouTube](https://youtu.be/7j04SjrrZ3Y)

## Conclusion

This project demonstrates an end-to-end simulated aerial LiDAR mapping workflow using PX4 SITL, Gazebo, ROS 2, and OctoMap. The simulated X500 executes predefined missions while LiDAR data and Gazebo ground-truth poses are used to build 3D occupancy maps. The setup supports testing the workflow across multiple worlds and mission routes.

## Resources

- [Docker Desktop](https://docs.docker.com/desktop/)
- [Gazebo Fuel](https://app.gazebosim.org/fuel)
- [Gazebo Sim](https://gazebosim.org/docs/harmonic/)
- [Gazebo Terrain Generator](https://github.com/saiaravind19/gazebo_terrain_generator)
- [MAVLink](https://mavlink.io/en/)
- [NumPy](https://numpy.org/doc/stable/)
- [OctoMap](https://github.com/OctoMap/octomap)
- [Pillow](https://pillow.readthedocs.io/en/stable/)
- [PX4 Autopilot](https://github.com/PX4/PX4-Autopilot)
- [Python](https://docs.python.org/3/)
- [QGroundControl](https://docs.qgroundcontrol.com/Stable_V4.4/en/qgc-user-guide/)
- [ROS 2 Jazzy](https://docs.ros.org/en/jazzy/)
- [ros_gz_bridge](https://github.com/gazebosim/ros_gz/tree/ros2/ros_gz_bridge)
- [RViz 2](https://docs.ros.org/en/jazzy/p/rviz2/)
- [TF2](https://docs.ros.org/en/jazzy/Concepts/Intermediate/About-Tf2.html)
- [Windows Subsystem for Linux (WSL)](https://learn.microsoft.com/en-us/windows/wsl/)

## Contributors

- **Dmytro Varich**

   [![GitHub](https://img.shields.io/badge/GitHub-Profile-181717?logo=github&logoColor=white)](https://github.com/dmytro-varich) [![LinkedIn](https://img.shields.io/badge/LinkedIn-Profile-0A66C2?logo=linkedin&logoColor=white)](https://sk.linkedin.com/in/dvar1ch)
- **Daniil Sputai**

   [![GitHub](https://img.shields.io/badge/GitHub-Profile-181717?logo=github&logoColor=white)](https://github.com/Sputaiok1925) [![LinkedIn](https://img.shields.io/badge/LinkedIn-Profile-0A66C2?logo=linkedin&logoColor=white)](https://sk.linkedin.com/in/daniil-sputai-69b447318)

## License

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)

This project is licensed under the MIT License.
See the [LICENSE](LICENSE) file for more details.

## Troubleshooting

If you encounter any issues while installing, configuring, or running the project, please report them by creating a [GitHub Issue](https://github.com/dmytro-varich/nmvr-lidar-mapping/issues).

Include a description of the problem, steps to reproduce it, and relevant error messages or logs.
