# Copyright 2026 Lucas Foulkes
# Use of this source code is governed by an MIT-style license that can be found
# in the LICENSE file or at https://opensource.org/licenses/MIT.

"""ROS 2 node that discovers, pairs, trusts, and reconnects a DS4 through BlueZ."""

import threading
import time

import dbus
from dbus.mainloop.glib import DBusGMainLoop
import dbus.service
from gi.repository import GLib
import rclpy
from rclpy.node import Node
from std_msgs.msg import Bool

BLUEZ_SERVICE = 'org.bluez'
OBJECT_MANAGER = 'org.freedesktop.DBus.ObjectManager'
PROPERTIES_INTERFACE = 'org.freedesktop.DBus.Properties'
ADAPTER_INTERFACE = 'org.bluez.Adapter1'
DEVICE_INTERFACE = 'org.bluez.Device1'
AGENT_MANAGER_INTERFACE = 'org.bluez.AgentManager1'
AGENT_INTERFACE = 'org.bluez.Agent1'
AGENT_PATH = '/org/ros2/dualshock4_bringup/agent'

ACCEPTED_NAMES = {
    'wireless controller',
    'ps4 controller',
    'dualshock 4 wireless controller',
}
SCAN_TIMEOUT_SEC = 20.0
RETRY_INTERVAL_SEC = 3.0


def is_ds4(properties):
    """Return whether BlueZ device properties describe a DS4 controller."""
    name = str(properties.get('Name') or properties.get('Alias') or '')
    return name.strip().casefold() in ACCEPTED_NAMES


class PairingAgent(dbus.service.Object):
    """No-input/no-output BlueZ agent so controller pairing needs no PIN entry."""

    @dbus.service.method(AGENT_INTERFACE, in_signature='', out_signature='')
    def Release(self):
        pass

    @dbus.service.method(AGENT_INTERFACE, in_signature='o', out_signature='s')
    def RequestPinCode(self, _device):
        return '0000'

    @dbus.service.method(AGENT_INTERFACE, in_signature='o', out_signature='u')
    def RequestPasskey(self, _device):
        return dbus.UInt32(0)

    @dbus.service.method(AGENT_INTERFACE, in_signature='', out_signature='')
    def Cancel(self):
        pass


class DualShock4BluetoothManager(Node):
    """Keep one DS4 paired, trusted, and connected; input itself goes via SDL."""

    def __init__(self):
        super().__init__('dualshock4_bluetooth_manager')
        self.declare_parameter('adapter', 'hci0')
        self._adapter_path = '/org/bluez/' + self.get_parameter('adapter').value

        self._connected = False
        self._busy = False  # async Pair/Connect in flight
        self._retry_at = 0.0
        self._discovering = False
        self._scan_started = 0.0
        self._agent = None
        self._bus = None
        self._loop = None
        self._last_log = None

        pub = self.create_publisher(Bool, '~/connected', 10)
        self.create_timer(0.5, lambda: pub.publish(Bool(data=self._connected)))

        self._stop = threading.Event()
        threading.Thread(target=self._bluez_loop, daemon=True).start()

    def _log(self, message):
        if message != self._last_log:
            self.get_logger().info(message)
            self._last_log = message

    def _bluez_loop(self):
        DBusGMainLoop(set_as_default=True)
        self._bus = dbus.SystemBus()
        self._loop = GLib.MainLoop()
        GLib.timeout_add(500, self._tick)
        self._loop.run()

    def _tick(self):
        if self._stop.is_set():
            self._loop.quit()
            return False
        now = time.monotonic()
        if self._busy or now < self._retry_at:
            return True
        try:
            self._ensure_adapter()
            self._ensure_agent()
            device = self._find_controller()
            if device is None:
                self._connected = False
                self._discover(now)
            else:
                self._handle_device(*device)
        except Exception as exc:  # noqa: BLE001 - keep retrying whatever BlueZ throws
            self._connected = False
            self._log(f'BlueZ error, retrying: {exc}')
            self._retry_at = now + RETRY_INTERVAL_SEC
        return True

    def _adapter_interface(self, interface):
        return dbus.Interface(
            self._bus.get_object(BLUEZ_SERVICE, self._adapter_path), interface)

    def _ensure_adapter(self):
        properties = self._adapter_interface(PROPERTIES_INTERFACE)
        if not properties.Get(ADAPTER_INTERFACE, 'Powered'):
            properties.Set(ADAPTER_INTERFACE, 'Powered', dbus.Boolean(True))

    def _ensure_agent(self):
        if self._agent is not None:
            return
        agent = PairingAgent(self._bus, AGENT_PATH)
        manager = dbus.Interface(
            self._bus.get_object(BLUEZ_SERVICE, '/org/bluez'),
            AGENT_MANAGER_INTERFACE)
        try:
            manager.RegisterAgent(dbus.ObjectPath(AGENT_PATH), 'NoInputNoOutput')
        except dbus.exceptions.DBusException as exc:
            if exc.get_dbus_name() != 'org.bluez.Error.AlreadyExists':
                raise
        self._agent = agent

    def _find_controller(self):
        manager = dbus.Interface(
            self._bus.get_object(BLUEZ_SERVICE, '/'), OBJECT_MANAGER)
        candidates = [
            (path, interfaces[DEVICE_INTERFACE])
            for path, interfaces in manager.GetManagedObjects().items()
            if DEVICE_INTERFACE in interfaces and is_ds4(interfaces[DEVICE_INTERFACE])
        ]
        if not candidates:
            return None
        return max(candidates, key=lambda item: (
            bool(item[1].get('Connected')), bool(item[1].get('Paired'))))

    def _handle_device(self, path, properties):
        self._stop_discovery()
        address = str(properties.get('Address', ''))
        if properties.get('Connected'):
            self._connected = True
            self._log(f'Connected {address}')
            return
        self._connected = False
        device_object = self._bus.get_object(BLUEZ_SERVICE, path)
        device = dbus.Interface(device_object, DEVICE_INTERFACE)
        if not properties.get('Paired'):
            self._log(f'Pairing {address}')
            self._call_async('Pairing', address, device.Pair, timeout=60.0)
            return
        if not properties.get('Trusted'):
            dbus.Interface(device_object, PROPERTIES_INTERFACE).Set(
                DEVICE_INTERFACE, 'Trusted', dbus.Boolean(True))
        self._log(f'Connecting {address}')
        self._call_async('Connecting', address, device.Connect, timeout=20.0)

    def _call_async(self, verb, address, method, timeout):
        self._busy = True

        def done():
            self._busy = False

        def failed(error):
            self._busy = False
            if getattr(error, 'get_dbus_name', str)() == 'org.bluez.Error.AlreadyConnected':
                return
            self._log(f'{verb} {address} failed: {error}')
            self._retry_at = time.monotonic() + RETRY_INTERVAL_SEC

        method(reply_handler=done, error_handler=failed, timeout=timeout)

    def _discover(self, now):
        if not self._discovering:
            adapter = self._adapter_interface(ADAPTER_INTERFACE)
            adapter.SetDiscoveryFilter({'Transport': dbus.String('bredr')})
            try:
                adapter.StartDiscovery()
            except dbus.exceptions.DBusException as exc:
                if exc.get_dbus_name() != 'org.bluez.Error.InProgress':
                    raise
            self._discovering = True
            self._scan_started = now
            self._log('Searching. Hold SHARE + PS until the light flashes.')
        elif now - self._scan_started > SCAN_TIMEOUT_SEC:
            self._stop_discovery()
            self._retry_at = now + RETRY_INTERVAL_SEC

    def _stop_discovery(self):
        if not self._discovering:
            return
        try:
            self._adapter_interface(ADAPTER_INTERFACE).StopDiscovery()
        except dbus.exceptions.DBusException:
            pass
        self._discovering = False

    def destroy_node(self):
        self._stop.set()
        return super().destroy_node()


def main(args=None):
    rclpy.init(args=args)
    node = DualShock4BluetoothManager()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()


if __name__ == '__main__':
    main()
