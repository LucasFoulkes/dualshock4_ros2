# Copyright 2026 Lucas Foulkes
# Use of this source code is governed by an MIT-style license that can be found
# in the LICENSE file or at https://opensource.org/licenses/MIT.

"""Launch Bluetooth management and SDL joystick input."""

import os

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node


def generate_launch_description():
    default_config = os.path.join(
        get_package_share_directory('dualshock4_bringup'),
        'config',
        'dualshock4.yaml',
    )
    config = LaunchConfiguration('config')

    return LaunchDescription([
        DeclareLaunchArgument(
            'config',
            default_value=default_config,
            description='Path to the DualShock 4 YAML configuration.',
        ),
        Node(
            package='dualshock4_bringup',
            executable='bluetooth_manager',
            name='dualshock4_bluetooth_manager',
            output='screen',
            parameters=[config],
        ),
        Node(
            package='joy',
            executable='game_controller_node',
            name='game_controller_node',
            output='screen',
            parameters=[config],
        ),
    ])
