from setuptools import find_packages, setup

package_name = 'karna_perception'

setup(
    name=package_name,
    version='0.0.0',
    packages=find_packages(exclude=['test']),
    data_files=[
        ('share/ament_index/resource_index/packages',
            ['resource/' + package_name]),
        ('share/' + package_name, ['package.xml']),
        (
            'share/karna_perception/config',
            ['karna_perception/config/botsort_reid.yaml'],
        ),
        (
            'share/karna_perception/weights',
            [
                'karna_perception/weights/yolo26s.pt',
                'karna_perception/weights/yolo26s-reid.onnx',
            ],
        ),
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
        'yolo_detection = karna_perception.yolo_node:main',
    ],
},
)
