# dualshock4_teleop

ROS 2 Jazzy mapping from a DualShock 4 `sensor_msgs/msg/Joy` stream to a
normalized Ackermann steering command. Controller connection and `/joy`
publication remain the responsibility of `dualshock4_bringup`.

## Interface

- Subscribes: `/joy` (`sensor_msgs/msg/Joy`)
- Publishes: `/actuators/steering/command` (`std_msgs/msg/Float32`)
- Output range: `[-1.0, 1.0]`
- Publishes at 20 Hz only while the deadman button is held

The default SDL mapping uses left-stick horizontal (axis 0) and L1
(button 9). Keep `game_controller_node` at `autorepeat_rate: 20.0` so
controller loss can be detected.

## Build

```bash
cd ~/ros2_ws
colcon build --symlink-install --packages-select dualshock4_teleop
source install/setup.bash
```

## Run in its own terminal

```bash
source /opt/ros/jazzy/setup.bash
source ~/ros2_ws/install/setup.bash
ros2 run dualshock4_teleop joy_axis_mapper \
  --ros-args --params-file \
  $(ros2 pkg prefix dualshock4_teleop)/share/dualshock4_teleop/config/steering.yaml
```

Start `dualshock4_bringup` separately first. Start
`pico_ackermann_driver` in another terminal. There is deliberately no
combined launch file.

Before the first powered servo test, set `scale: 0.1` in
`config/steering.yaml`.
