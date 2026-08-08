# Copyright 2026 Lucas Foulkes
# Use of this source code is governed by an MIT-style license that can be found
# in the LICENSE file or at https://opensource.org/licenses/MIT.

from dualshock4_bringup.bluetooth_manager import is_ds4


def test_accepts_ds4_names():
    assert is_ds4({'Name': 'Wireless Controller'})
    assert is_ds4({'Alias': 'PS4 Controller'})
    assert is_ds4({'Name': '  dualshock 4 wireless controller '})


def test_rejects_other_devices():
    assert not is_ds4({'Name': 'JBL Flip 5'})
    assert not is_ds4({})
