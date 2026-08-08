# dualshock4_ros2

ROS 2 support for using a Sony DualShock 4 controller with the Lukuma robot.

This repository contains two independent ROS 2 packages:

- `dualshock4_bringup`: connects the controller and publishes `sensor_msgs/Joy`.
- `dualshock4_teleop`: maps joystick inputs to normalized robot command topics.

The packages remain separate because bringup and command mapping have different
responsibilities, while this repository keeps all DualShock 4 ROS 2 integration
in one place.

## Build

Clone this repository anywhere under a ROS 2 workspace's `src/` directory,
then build the packages normally:

```bash
cd ~/ros2_ws
colcon build --packages-select dualshock4_bringup dualshock4_teleop --symlink-install
source install/setup.bash
```

Robot-wide startup is owned by the separate `robot` package.
