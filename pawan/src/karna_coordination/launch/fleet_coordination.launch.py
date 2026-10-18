import os
from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node


def generate_launch_description():
    pkg_share = get_package_share_directory('karna_coordination')
    default_params_file = os.path.join(pkg_share, 'config', 'fleet_params.yaml')

    params_file_arg = DeclareLaunchArgument(
        'params_file',
        default_value=default_params_file,
        description='Full path to the ROS 2 parameters file for fleet coordination'
    )

    use_sim_time_arg = DeclareLaunchArgument(
        'use_sim_time',
        default_value='false',
        description='Use simulation clock if true'
    )

    params_file = LaunchConfiguration('params_file')
    use_sim_time = LaunchConfiguration('use_sim_time')

    state_aggregator_node = Node(
        package='karna_coordination',
        executable='state_aggregator',
        name='state_aggregator',
        output='screen',
        parameters=[params_file, {'use_sim_time': use_sim_time}]
    )

    fleet_coordinator_node = Node(
        package='karna_coordination',
        executable='fleet_coordinator',
        name='fleet_coordinator',
        output='screen',
        parameters=[params_file, {'use_sim_time': use_sim_time}]
    )

    return LaunchDescription([
        params_file_arg,
        use_sim_time_arg,
        state_aggregator_node,
        fleet_coordinator_node,
    ])
