from setuptools import find_packages, setup

package_name = 'karna_web'

setup(
    name=package_name,
    version='0.0.0',
    packages=find_packages(exclude=['test']),
    data_files=[
        ('share/ament_index/resource_index/packages',
            ['resource/' + package_name]),
        ('share/' + package_name, ['package.xml']),
    ],
    install_requires=['setuptools'],
    zip_safe=True,
    maintainer='hari',
    maintainer_email='gideonjacob.in@gmail.com',
    description='TODO: Package description',
    license='TODO: License declaration',
    extras_require={
        'test': [
            'pytest',
        ],
    },
    entry_points={
        'console_scripts': [
            "telemetry_bridge = karna_web.telemetry_bridge:main",
            "command_bridge = karna_web.command_bridge:main",
            "camera_feed_bridge = karna_web.camera_feed_bridge:main",
            "mission_action_server = karna_web.mission_action_server:main",
            "return_to_home_server = karna_web.return_to_home_server:main",
            "real_telemetry_bridge = karna_web.real_telemetry_bridge:main"
        ],
    },
)
