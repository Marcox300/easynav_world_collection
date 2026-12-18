# EasyNav World Collection

[![ROS 2 Jazzy](https://img.shields.io/badge/ROS%202-Jazzy-blue)](https://docs.ros.org/en/jazzy/)
[![Gazebo](https://img.shields.io/badge/Simulation-Gazebo%20Harmonic-orange)](https://gazebosim.org/)
[![License](https://img.shields.io/badge/License-Apache%202.0-green.svg)](LICENSE)

Integra los mundos de [world-collection](https://github.com/mertgulerx/world-collection) con
[EasyNavigation](https://github.com/EasyNavigation) para ROS 2 Jazzy. Permite elegir el mundo y el punto de
inicio del robot desde la línea de comandos, y probar navegación con costmaps y mapping en Gazebo.

> **Plataforma objetivo:** Ubuntu 24.04 + ROS 2 Jazzy + Gazebo Harmonic.

## Features

- Más de 40 mundos de Gazebo: laberintos, oficinas, almacenes, bosques, ciudad, lugares reales y obstáculos móviles.
- Selección del mundo y del punto de inicio (`spawn`) por argumento.
- Navegación con costmaps y Regulated Pure Pursuit (RPP).
- Configuración de mapping (costmap construido en línea, sin mapa previo).
- Gazebo y EasyNavigation pueden ejecutarse en terminales independientes.
- Robot actual: Kobuki con lidar 2D.

## Packages

| Package | Description |
|---|---|
| `easynav_world_collection` | Configuraciones, parámetros, RViz y lanzamientos de EasyNavigation. |
| `easynav_world_collection_description` | Descripción del robot (URDF y meshes). |
| `easynav_world_collection_worlds` | Mundos, mapas de ocupación y lanzamiento de la simulación. |

## Requirements

- Ubuntu 24.04, ROS 2 Jazzy, Gazebo Harmonic
- [EasyNavigation](https://github.com/EasyNavigation) y sus paquetes (`easynav_system`,
  `easynav_costmap_*`, `easynav_regulated_pp_controller`...), instalados desde fuentes o binarios
  siguiendo su documentación
- `colcon`, `rosdep`, `vcstool`
- Python 3 con `numpy`, `scipy`, `matplotlib` y `PyYAML` (para generar los mapas)

## Installation

```bash
source /opt/ros/jazzy/setup.bash
mkdir -p ~/easynav_ws/src && cd ~/easynav_ws/src
git clone <REPOSITORY_URL>
```

Importa los mundos. **Hay que hacerlo desde la carpeta del repositorio**, porque la ruta de destino es
relativa:

```bash
cd <REPOSITORY_NAME>
vcs import < thirdparty.repos
```

Instala dependencias y compila:

```bash
cd ~/easynav_ws
rosdep install --from-paths src --ignore-src -r -y
colcon build --symlink-install
source install/setup.bash
```

## Usage

### Navegación con mapa (RPP)

Simulación y EasyNavigation en una sola terminal:

```bash
ros2 launch easynav_world_collection easynav_costmap_rpp.launch.yaml world:=F1-08 spawn:=S1
```

O en dos terminales, para no reiniciar Gazebo en cada prueba:

```bash
# Terminal 1: solo Gazebo
ros2 launch easynav_world_collection_worlds gazebo_sim.launch.py world:=F1-08 spawn:=S1

# Terminal 2: EasyNav + RViz2 sobre la simulación ya abierta
ros2 launch easynav_world_collection easynav_costmap_rpp.launch.yaml world:=F1-08 spawn:=S1 sim:=false
```

Para enviar un objetivo, usa **2D Goal Pose** en RViz2.

### Mapping

No carga ningún mapa: construye el costmap con el lidar mientras el robot se mueve.

```bash
ros2 launch easynav_world_collection easynav_costmap_mapping.launch.yaml world:=SC1 spawn:=S1
```

### Launch arguments

| Argument | Default | Description |
|---|---|---|
| `world` | `SC1` | Mundo: id (`SC1`, `F1-08`...) o nombre de carpeta (`SC1_square_loop`). |
| `spawn` | `S1` | Punto de inicio del robot (`S1`, `S2`, `S3`). |
| `sim` | `true` | `false`: no inicia Gazebo, usa una simulación ya abierta. |
| `gui` | `true` | `false`: Gazebo sin interfaz gráfica. |
| `rviz` | `true` | `false`: no inicia RViz2. |
| `camera` | `false` | Activa la cámara RGBD. |
| `lidar_range` | `12.0` | Alcance máximo del lidar (m). |
| `params_file` | según launch | Parámetros de EasyNavigation. |
| `rviz_config` | según launch | Configuración de RViz2. |
| `startup_delay` | `5.0` | Segundos de espera antes de iniciar EasyNavigation. |

## Worlds

Todos proceden de [world-collection](https://github.com/mertgulerx/world-collection). Cada uno tiene
varios puntos de inicio, definidos en su `world.yaml`.

| Familia | Ids | Descripción |
|---|---|---|
| SC | `SC1`…`SC8` | Un reto por mundo: bucle, pasillo estrecho, callejones sin salida, rooms... |
| P | `P1`, `P2` | Interiores mixtos, pensados para ajustar parámetros. |
| F1 | `F1-01`…`F1-08` | Laberintos 8×8 y 14×14. |
| F2 | `F2-01`…`F2-08` | Plantas de oficina. |
| F3 | `F3-01`…`F3-05` | Almacenes con pasillos de estanterías. |
| F4 | `F4-01`…`F4-03` | Bosques con muro perimetral. |
| F5 | `F5-01` | Ciudad de 100×100 m. |
| RP | `RP1`…`RP3` | Lugares reales: planta de ACES (Austin), almacén y El Born (Barcelona). |

Consulta el README de world-collection para la descripción completa y las métricas de cada mundo.

### Limitaciones conocidas

- **Mundos con objetos móviles (`MO1`, `MO2`):** requieren el plugin de Gazebo de world-collection
  (`plugins/moving_objects`), que no se compila con este repositorio. Sin él, los objetos no se mueven.
- **`LS1`** (500×500 m): no se genera mapa por defecto por su tamaño.
- **Robot:** de momento solo el Kobuki. Está previsto el iRobot Create 4.

## Troubleshooting

| Problema | Causa probable |
|---|---|
| `world_collection no encontrado` al compilar | Falta `vcs import < thirdparty.repos` (ver Installation). |
| `ModuleNotFoundError: easynav_world_collection_worlds` | Falta recompilar o hacer `source install/setup.bash`. |
| El mapa no se encuentra al lanzar | Se generó después del `colcon build`: vuelve a compilar. |
| El robot aparece desplazado en el mapa | Revisa que `spawn` coincida con el de `world.yaml`. |

## Acknowledgements and license

Este repositorio se distribuye bajo Apache-2.0 (ver [LICENSE](LICENSE)). Incorpora trabajo de terceros:

- **Mundos:** [world-collection](https://github.com/mertgulerx/world-collection) de Mert Güler
  (Apache-2.0). Si lo usas en investigación, cítalo: DOI
  [10.5281/zenodo.23460686](https://doi.org/10.5281/zenodo.23460686). `RP1` incluye un `NOTICE` propio.
- **Robot:** modelo Kobuki de [kobuki_ros](https://github.com/kobuki-base/kobuki_ros) (Yujin Robot,
  BSD-3-Clause).
- **Launchers y parámetros:** adaptados de
  [easynav_playgrounds](https://github.com/EasyNavigation/easynav_playgrounds) (Intelligent Robotics Lab,
  Apache-2.0).

## Author

**Marcos Moreno Pérez**