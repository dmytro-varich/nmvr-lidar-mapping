# coverage_planner

`coverage_planner` is a standalone ROS 2 prototype for planning coverage routes over a local 2D grid. It marks configured rectangular obstacles and their clearance as blocked cells, creates sweep lanes through free cells, and connects lane segments with A* search.

## How It Works

The `coverage_planner` node builds the grid and route at startup, then publishes the results once per second:

- `/coverage/path` (`nav_msgs/Path`): route waypoints in the `map` frame at the configured altitude.
- `/coverage/planning_grid` (`nav_msgs/OccupancyGrid`): free and blocked grid cells.
- `/coverage/markers` (`visualization_msgs/MarkerArray`): survey boundary and route start marker for RViz.

The grid dimensions, origin, resolution, altitude, lane spacing, clearance, and rectangular obstacles are configurable ROS parameters. Obstacles are supplied as groups of `xmin, ymin, xmax, ymax` values. Default settings define a 20 × 10 m area, 0.5 m grid resolution, and 0.5 m obstacle clearance.

## Contributors

- **Dmytro Varich**

   [![GitHub](https://img.shields.io/badge/GitHub-Profile-181717?logo=github&logoColor=white)](https://github.com/dmytro-varich) [![LinkedIn](https://img.shields.io/badge/LinkedIn-Profile-0A66C2?logo=linkedin&logoColor=white)](https://sk.linkedin.com/in/dvar1ch)
- **Daniil Sputai**

   [![GitHub](https://img.shields.io/badge/GitHub-Profile-181717?logo=github&logoColor=white)](https://github.com/Sputaiok1925) [![LinkedIn](https://img.shields.io/badge/LinkedIn-Profile-0A66C2?logo=linkedin&logoColor=white)](https://sk.linkedin.com/in/daniil-sputai-69b447318)

## License

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)

This project is licensed under the MIT License.
See the [LICENSE](LICENSE) file for more details.
