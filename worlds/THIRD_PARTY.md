# Imported Worlds and Models

The `default.sdf`, `walls.sdf`, and `forest.sdf` worlds originate from [PX4-gazebo-models, revision a15af96](https://github.com/PX4/PX4-gazebo-models/tree/a15af9628536914ff7201c992fce5e3cb5d70db9/worlds).

The [BSD 3-Clause License](LICENSE-PX4-GAZEBO-MODELS) applies. In `forest.sdf`, Fuel references were replaced with local `model://` references.

| Model | Source | License |
|---|---|---|
| `forest_grasspatch` | [grasspatch, hexarotor (Luis Pinto), v1](https://app.gazebosim.org/hexarotor/fuel/models/grasspatch) | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) |
| `forest_oak_tree` | [Oak Tree, Open Robotics (Louise Poubel), v7](https://app.gazebosim.org/OpenRobotics/fuel/models/Oak%20Tree) | [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/) |
| `forest_pine_tree` | [Pine Tree, Open Robotics (Louise Poubel), v6](https://app.gazebosim.org/OpenRobotics/fuel/models/Pine%20Tree) | [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/) |

The included model copies contain the files required to load the models. References to tree geometry and textures have been updated to use local file paths.