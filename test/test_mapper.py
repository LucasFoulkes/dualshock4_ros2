# Copyright 2026 Lucas Foulkes
# Use of this source code is governed by an MIT-style license that can be found
# in the LICENSE file or at https://opensource.org/licenses/MIT.

from dualshock4_teleop.joy_axis_mapper import map_axis


def test_map_axis_deadzone():
    assert map_axis(0.04, 0.05, False, 1.0) == 0.0


def test_map_axis_invert_scale_and_clamp():
    assert map_axis(0.5, 0.0, True, 0.5) == -0.25
    assert map_axis(1.0, 0.0, False, 2.0) == 1.0
    assert map_axis(-1.0, 0.0, False, 2.0) == -1.0
