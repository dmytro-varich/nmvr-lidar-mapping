from glob import glob
from setuptools import find_packages, setup

package_name = 'nmvr_lidar_mapping'

setup(
    name=package_name,
    version='0.0.0',
    packages=find_packages(exclude=['test']),
    data_files=[
        ('share/ament_index/resource_index/packages',
            ['resource/' + package_name]),
        ('share/' + package_name, ['package.xml']),
        ('share/' + package_name + '/launch', glob('launch/*.launch.py')),
    ],
    install_requires=['setuptools'],
    zip_safe=True,
    maintainer='root',
    maintainer_email='root@todo.todo',
    description='Build an OctoMap from simulated Gazebo LiDAR scans.',
    license='TODO: License declaration',
    extras_require={
        'test': [
            'pytest',
        ],
    },
    entry_points={
        'console_scripts': [ 'gazebo_pose_tf = nmvr_lidar_mapping.gazebo_pose_tf:main',
                            'cloud_filter = nmvr_lidar_mapping.cloud_filter:main',
        ],
    },
)
