from setuptools import find_packages, setup

package_name = 'karna_mission'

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
            'split_boundary_server = karna_mission.split_boundary_server:main',
            'generate_survey_server = karna_mission.generate_survey_server:main',
            'generate_delivery_routes_server = karna_mission.generate_delivery_routes_server:main',
            'plan_fleet_mission_server = karna_mission.plan_fleet_mission_server:main',
            
            'test_generate_delivery_routes_client = karna_mission.generate_delivery_routes_client:main',
        ],
    },
)
