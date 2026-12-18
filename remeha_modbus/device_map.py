# -*- coding: utf-8 -*-
"""Best-effort appliance identification for Remeha boilers connected via GTW-08.

The GTW-08 does not expose a boiler model name. Board article numbers and the
gateway device type are generic controller hardware shared by several
appliance models, so they must not be used on their own for identification.
This module instead matches the complete board fingerprint observed through
the device information registers: device type, software version and
configuration table version for each board.

A match is only a hint, not proof of the appliance model. Firmware updates
change the fingerprint, and different boiler sizes may use the same boards.
The model name in an entry must come from an external source such as the
appliance type plate or the installation invoice.

Community contributions welcome! If you have a Remeha boiler with a GTW-08,
please submit a PR or issue with:
  - Your boiler model name (from the type plate)
  - The output of: scripts/test_connection.py (Device Info section)
"""

from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class BoardFingerprint:
    """Identifiers reported for one board."""
    device_type: int
    software_version: int
    config_table_version: int


@dataclass(frozen=True)
class DeviceIdentification:
    """Observed board configuration associated with an appliance model."""
    model: str
    boards: tuple[BoardFingerprint, ...]
    notes: str = ""


# =============================================================================
# Known device configurations
#
# To add your device:
# 1. Run scripts/test_connection.py and note the full Device Info output
# 2. Add an entry below with the model name from the boiler's type plate and
#    the complete ordered board fingerprint (device_type, software_version,
#    config_table_version) for every reported board.
# 3. Mention the source of the model name and any uncertainty in notes.
# 4. Submit a PR to https://github.com/klacol/remeha-modbus
# =============================================================================

KNOWN_DEVICES: list[DeviceIdentification] = [
    DeviceIdentification(
        model="Remeha Quinta Ace 65 S-Control",
        boards=(
            BoardFingerprint(8, 267, 6),     # CU-GH08 controller
            BoardFingerprint(5123, 284, 0),
            BoardFingerprint(6410, 259, 1),  # SCB-10_D, article 7724481
            BoardFingerprint(7688, 256, 0),  # GTW-08 gateway, article 7651932
        ),
        notes=(
            "The same controller hardwaremay be used by other appliance models."
        ),
    ),
]


def _observed_boards(
    device_info: Mapping[str, Any],
) -> tuple[BoardFingerprint, ...] | None:
    """Extract the ordered board fingerprint from read_device_info() output."""
    boards: list[BoardFingerprint] = []
    index = 1
    while f"board_{index}" in device_info:
        board = device_info[f"board_{index}"]
        if not isinstance(board, Mapping):
            return None
        prefix = f"board{index}_"
        try:
            boards.append(
                BoardFingerprint(
                    int(board[prefix + "device_type"]),
                    int(board[prefix + "software_version"]),
                    int(board[prefix + "config_table_version"]),
                )
            )
        except (KeyError, TypeError, ValueError):
            return None
        index += 1
    return tuple(boards)


def identify_device(device_info: Mapping[str, Any]) -> str | None:
    """Return a possible model name for a complete board fingerprint.

    Accepts the result of ``read_device_info()``. Returns the model name from
    a matching known configuration, or ``None`` if no complete fingerprint
    matches. A match is only a best-effort hint — see the module docstring.
    """
    observed = _observed_boards(device_info)
    if not observed:
        return None
    for device in KNOWN_DEVICES:
        if observed == device.boards:
            return device.model
    return None
