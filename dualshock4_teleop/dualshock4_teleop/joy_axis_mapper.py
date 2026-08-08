#!/usr/bin/env python3
"""Map one joystick axis to a deadman-gated normalized command."""

import time

import rclpy
from rclpy.node import Node
from sensor_msgs.msg import Joy
from std_msgs.msg import Float32


JOY_TIMEOUT_NS = 500_000_000
PUBLISH_PERIOD_S = 1.0 / 50.0


def map_axis(value, deadzone, invert, scale):
    """Apply mapper configuration and clamp the result to [-1, 1]."""
    if abs(value) < deadzone:
        value = 0.0
    if invert:
        value = -value
    return max(-1.0, min(1.0, value * scale))


class JoyAxisMapper(Node):
    """Publish a normalized axis command while the deadman is held."""

    def __init__(self):
        super().__init__('joy_axis_mapper')

        self.axis = self.declare_parameter('axis', 0).value
        self.deadman_button = self.declare_parameter(
            'deadman_button', 9).value
        self.deadzone = self.declare_parameter('deadzone', 0.0).value
        self.invert = self.declare_parameter('invert', False).value
        self.scale = self.declare_parameter('scale', 1.0).value
        output_topic = self.declare_parameter(
            'output_topic', '/actuators/steering/command').value

        self.target = 0.0
        self.deadman_held = False
        self.last_joy_ns = None

        self.publisher = self.create_publisher(Float32, output_topic, 1)
        self.subscription = self.create_subscription(
            Joy, 'joy', self.on_joy, 1)
        self.timer = self.create_timer(PUBLISH_PERIOD_S, self.tick)

        self.get_logger().info(
            f'axis={self.axis} deadman_button={self.deadman_button} '
            f'scale={self.scale} -> {output_topic}')

    def on_joy(self, message):
        """Record the latest joystick state without publishing."""
        self.last_joy_ns = time.monotonic_ns()

        if self.deadman_button < 0:
            self.deadman_held = True
        elif self.deadman_button < len(message.buttons):
            self.deadman_held = bool(
                message.buttons[self.deadman_button])
        else:
            self.deadman_held = False

        value = (
            message.axes[self.axis]
            if 0 <= self.axis < len(message.axes)
            else 0.0
        )
        self.target = map_axis(
            value, self.deadzone, self.invert, self.scale)

    def tick(self):
        """Publish while input is fresh and deadman remains held."""
        joy_fresh = (
            self.last_joy_ns is not None
            and time.monotonic_ns() - self.last_joy_ns < JOY_TIMEOUT_NS
        )
        if joy_fresh and self.deadman_held:
            self.publisher.publish(Float32(data=self.target))


def main(args=None):
    """Run the Joy axis mapper node."""
    rclpy.init(args=args)
    node = JoyAxisMapper()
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
