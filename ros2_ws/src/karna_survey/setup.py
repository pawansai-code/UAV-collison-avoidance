from setuptools import find_packages, setup

package_name = 'karna_survey'

setup(
    name=package_name,
    version='0.0.0',
    packages=find_packages(exclude=['test']),
    data_files=[
        (
            'share/ament_index/resource_index/packages',
            ['resource/' + package_name]
        ),
        (
            'share/' + package_name,
            ['package.xml']
        ),
    ],
    install_requires=['setuptools'],
    zip_safe=True,
    maintainer='kishor',
    maintainer_email='kishor1612kumar@gmail.com',
    description='NIDAR survey path generator',
    license='Apache-2.0',
    extras_require={
        'test': [
            'pytest',
        ],
    },
    entry_points={
        'console_scripts': [
            'survey_generator = karna_survey.survey_generator:main',
        ],
    },
)
