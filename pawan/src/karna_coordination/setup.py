from setuptools import find_packages, setup
import os
from glob import glob

package_name = 'karna_coordination'

setup(
    name=package_name,
    version='1.0.0',
    packages=find_packages(exclude=['test']),
    data_files=[
        ('share/ament_index/resource_index/packages',
            ['resource/' + package_name]),
        ('share/' + package_name, ['package.xml']),
        (os.path.join('share', package_name, 'config'), glob('config/*.yaml')),
        (os.path.join('share', package_name, 'launch'), glob(os.path.join('launch', '*launch.[pxy][yma]*'))),
    ],
    install_requires=['setuptools'],
    zip_safe=True,
    maintainer='Pawan (RudraYantramanav NIDAR Team)',
    maintainer_email='pawan@rudrayantramanav.com',
    description='RudraYantramanav NIDAR Multi-UAV Coordination and Priority-Based Sequential Collision Avoidance (PSCA) Subsystem.',
    license='Apache-2.0',
    extras_require={
        'test': ['pytest'],
    },
    entry_points={
        'console_scripts': [
            'state_aggregator = karna_coordination.state_aggregator:main',
            'fleet_coordinator = karna_coordination.fleet_coordinator:main',
            'mission_starter = karna_coordination.mission_starter:main',
            'mission_uploader = karna_coordination.mission_uploader:main',
        ],
    },
)
