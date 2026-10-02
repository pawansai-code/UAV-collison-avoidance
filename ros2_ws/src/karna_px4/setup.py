from setuptools import find_packages, setup

package_name = 'karna_px4'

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
            "simulate_px4 = karna_px4.simulate_px4:main",
            "payload_relay_controller = karna_px4.payload_relay_controller:main"
        ],
    },
)
