import os
from glob import glob
from setuptools import find_packages, setup

package_name = 'karna_hardware'

setup(
    name=package_name,
    version='0.0.0',
    packages=find_packages(exclude=['test']),
    data_files=[
        ('share/ament_index/resource_index/packages',
            ['resource/' + package_name]),
        ('share/' + package_name, ['package.xml']),
        (os.path.join("share", package_name, "assets"), glob("assets/*.mp4")),
    ],
    install_requires=['setuptools'],
    zip_safe=True,
    maintainer='gideon',
    maintainer_email='gideon@todo.todo',
    description='TODO: Package description',
    license='TODO: License declaration',
    extras_require={
        'test': [
            'pytest',
        ],
    },
    entry_points={
        'console_scripts': [
            "simulate_cam = karna_hardware.camera.simulate_cam:main",
            "simulate_detections = karna_hardware.camera.simulate_detections:main",
        ],
    },
)
