# dualshock4_bringup

ROS 2 Jazzy bringup for a DualShock 4 or compatible PS4 controller. BlueZ owns
the Bluetooth connection, Linux `hid-playstation` creates the input device, and
the official `joy/game_controller_node` publishes `/joy`.

## Runtime nodes

- `dualshock4_bluetooth_manager`: powers `hci0`, discovers a BR/EDR controller,
  pairs, trusts, connects, and retries after a disconnect.
- `game_controller_node`: existing node from the ROS `joy` package; publishes
  `sensor_msgs/msg/Joy` on `/joy`.

The package does not publish velocity or motor commands.

## Build and run

```bash
cd ~/Projects/ros2_ws
rosdep install --from-paths src --ignore-src -r -y
colcon build --symlink-install --packages-select dualshock4_bringup
source install/setup.bash
ros2 launch dualshock4_bringup dualshock4.launch.py
```

Disconnect USB, then hold **SHARE + PS** until the light bar flashes rapidly.
On later runs a paired and trusted controller is preferred automatically.

## Headless machines (e.g. Raspberry Pi)

The user must be in the `input` group or `game_controller_node` cannot open
`/dev/input/*` — Bluetooth connects and `~/connected` reports `true`, but
`/joy` stays silent. Desktop logins grant this access automatically; SSH
sessions do not:

```bash
sudo usermod -aG input $USER   # then log out and back in
```

## Configuration

`config/dualshock4.yaml` contains all runtime policy:

- `adapter`: BlueZ adapter such as `hci0`.
- `device_id`, `deadzone`, `autorepeat_rate`, `sticky_buttons`, and
  `coalesce_interval_ms`: official `game_controller_node` settings.

The manager publishes `~/connected` (`std_msgs/Bool`). On disconnect it returns
to search/reconnect behavior. BlueZ must be installed and `bluetooth.service`
must be running; the node powers the adapter but does not invoke privileged
systemd commands.
