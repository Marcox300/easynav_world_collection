# Copyright 2026 Marcos Moreno
# SPDX-License-Identifier: Apache-2.0
"""Gazebo with a world-collection world and a Kobuki at one of its spawn points."""
from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, IncludeLaunchDescription, OpaqueFunction
from launch.launch_description_sources import AnyLaunchDescriptionSource
from launch.substitutions import LaunchConfiguration

from easynav_world_collection_worlds.resolve import PKG, resolve

# Runs when the launch starts, once every argument has its real value (that is why it is wrapped
# in an OpaqueFunction below). It reads the arguments as plain strings, turns the world id and
# the spawn id into the SDF path and the spawn pose (resolve), and returns the two launch files
# to start: Gazebo with the world, and the Kobuki created at the spawn.
# It does not check that the world has an occupancy map: the simulation alone does not use it.
def _setup(context):
    cfg = {k: LaunchConfiguration(k).perform(context)
           for k in ('world', 'spawn', 'gui', 'lidar_range', 'camera', 'z')}
    info = resolve(cfg['world'], cfg['spawn'])
    print(f"[world_collection] world={info.id} ({info.folder}) spawn={info.spawn_id} "
          f"x={info.x} y={info.y} yaw={info.yaw}")
    launch_dir = get_package_share_directory(PKG) + '/launch'
    return [
        IncludeLaunchDescription(
            AnyLaunchDescriptionSource(launch_dir + '/world.launch.yaml'),
            launch_arguments={'world': info.sdf, 'gui': cfg['gui']}.items()),
        IncludeLaunchDescription(
            AnyLaunchDescriptionSource(launch_dir + '/kobuki.launch.yaml'),
            launch_arguments={'x': str(info.x), 'y': str(info.y), 'z': cfg['z'],
                              'Y': str(info.yaw), 'lidar_range': cfg['lidar_range'],
                              'camera': cfg['camera']}.items()),
    ]

# Entry point that `ros2 launch` looks for. It declares the arguments the user can pass
# (world:=P2 spawn:=S2 gui:=false ...) with their defaults, and leaves the rest of the work
# to _setup. z is the initial height: slightly above the floor so the robot does not start
# stuck in it.
def generate_launch_description():
    return LaunchDescription([
        DeclareLaunchArgument('world', default_value='SC1',
                              description='World id (SC1, F1-01, MO2...) or folder name'),
        DeclareLaunchArgument('spawn', default_value='S1', description='Spawn id (S1, S2, S3)'),
        DeclareLaunchArgument('gui', default_value='true'),
        DeclareLaunchArgument('lidar_range', default_value='12.0'),
        DeclareLaunchArgument('camera', default_value='false'),
        DeclareLaunchArgument('z', default_value='0.05'),
        OpaqueFunction(function=_setup),
    ])
