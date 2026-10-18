from launch import LaunchDescription
from launch_ros.actions import Node

def generate_launch_description():
    return LaunchDescription([
        # UAV 1 (Karna 01)
        Node(
            package='mavros',
            executable='mavros_node',
            namespace='karna_01',
            parameters=[
                {'fcu_url': 'udp://:14541@'},
                {'gcs_url': 'udp://@localhost:14550'},
                {'target_system_id': 2},
                {'target_component_id': 1}
            ],
            output='screen'
        ),
        
        # UAV 2 (Karna 02)
        Node(
            package='mavros',
            executable='mavros_node',
            namespace='karna_02',
            parameters=[
                {'fcu_url': 'udp://:14542@'},
                {'gcs_url': 'udp://@localhost:14551'}, 
                {'target_system_id': 3},
                {'target_component_id': 1}
            ],
            output='screen'
        )
    ])
