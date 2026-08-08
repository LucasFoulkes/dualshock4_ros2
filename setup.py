# Copyright 2026 Lucas Foulkes
# Use of this source code is governed by an MIT-style license that can be found
# in the LICENSE file or at https://opensource.org/licenses/MIT.

from glob import glob
import os

from setuptools import find_packages, setup

package_name = 'dualshock4_bringup'

setup(
    name=package_name,
    version='0.1.0',
    packages=find_packages(exclude=['test']),
    data_files=[
        ('share/ament_index/resource_index/packages',
         ['resource/' + package_name]),
        ('share/' + package_name, ['package.xml', 'LICENSE']),
        (os.path.join('share', package_name, 'config'), glob('config/*.yaml')),
        (os.path.join('share', package_name, 'launch'), glob('launch/*.launch.py')),
    ],
    install_requires=['setuptools'],
    tests_require=['pytest'],
    zip_safe=True,
    maintainer='luky',
    maintainer_email='lucasfoulkes@gmail.com',
    description='BlueZ connection management and event monitoring for DualShock 4 controllers.',
    license='MIT',
    entry_points={
        'console_scripts': [
            'bluetooth_manager = dualshock4_bringup.bluetooth_manager:main',
        ],
    },
)
