# Copyright 2026 Marcos Moreno
# SPDX-License-Identifier: Apache-2.0
"""Simulation + EasyNav + RViz2 on a world-collection world (sim:=false: EasyNav + RViz2 only).

The params file's map and initial pose are pointed at the chosen world and spawn
(on a temporary copy; the installed file is not modified). The
easynav_<config>.launch.yaml files include this one with their own params_file."""
import tempfile

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import (DeclareLaunchArgument, IncludeLaunchDescription, OpaqueFunction,
                            Shutdown, TimerAction)
from launch.conditions import IfCondition
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node

from easynav_world_collection_worlds.resolve import PKG, resolve, write_patched_params

HERE = 'easynav_world_collection'


def _setup(context):
    get = lambda k: LaunchConfiguration(k).perform(context)  # noqa: E731
    info = resolve(get('world'), get('spawn'))

    out = write_patched_params(get('params_file'), info, tempfile.mkdtemp(prefix='easynav_wc_'))
    print(f'[world_collection] params for {info.id}/{info.spawn_id}: {out}')

    run_sim = get('sim').lower() in ('true', '1', 'yes')
    actions = []
    if run_sim:
        sim = get_package_share_directory(PKG) + '/launch/gazebo_sim.launch.py'
        actions.append(IncludeLaunchDescription(
            PythonLaunchDescriptionSource(sim),
            launch_arguments={'world': get('world'), 'spawn': get('spawn'), 'gui': get('gui'),
                              'lidar_range': get('lidar_range'),
                              'camera': get('camera')}.items()))
    easynav = Node(package='easynav_system', executable='system_main', output='screen',
                   on_exit=Shutdown(), parameters=[str(out)])
    # With the simulation started here, give Gazebo time to come up first
    delay = float(get('startup_delay')) if run_sim else 0.0
    actions.append(TimerAction(period=delay, actions=[easynav]) if delay > 0 else easynav)
    actions.append(Node(package='rviz2', executable='rviz2', output='screen',
                        arguments=['-d', get('rviz_config')],
                        parameters=[{'use_sim_time': True}],
                        condition=IfCondition(LaunchConfiguration('rviz'))))
    return actions


def generate_launch_description():
    share = get_package_share_directory(HERE)
    return LaunchDescription([
        DeclareLaunchArgument('world', default_value='SC1',
                              description='World id (SC1, F1-01, MO2...) or folder name'),
        DeclareLaunchArgument('spawn', default_value='S1', description='Spawn id (S1, S2, S3)'),
        DeclareLaunchArgument('params_file',
                              default_value=share + '/params/costmap.rpp.params.yaml',
                              description='EasyNav ROS 2 parameters file'),
        DeclareLaunchArgument('rviz_config', default_value=share + '/rviz/easynav_costmap.rviz',
                              description='RViz2 configuration file'),
        DeclareLaunchArgument('sim', default_value='true',
                              description='false: do not start Gazebo (use a running simulation)'),
        DeclareLaunchArgument('gui', default_value='true'),
        DeclareLaunchArgument('rviz', default_value='true'),
        DeclareLaunchArgument('lidar_range', default_value='12.0'),
        DeclareLaunchArgument('camera', default_value='false'),
        DeclareLaunchArgument('startup_delay', default_value='5.0',
                              description='Seconds to wait before starting EasyNav'),
        OpaqueFunction(function=_setup),
    ])
