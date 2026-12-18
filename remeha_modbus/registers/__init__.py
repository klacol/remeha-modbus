# -*- coding: utf-8 -*-
"""Register catalog for the Remeha GTW-08 gateway.

The describing code lives in :mod:`remeha_modbus.registers.models` and
:mod:`remeha_modbus.registers.accessors`. The register data itself is grouped
by chapter into separate modules. This package re-exports the public API
previously provided by ``remeha_modbus.registers``.
"""

from .accessors import get_board_registers, get_zone_registers
from .appliance import APPLIANCE_REGISTERS
from .boards import (
    BOARD_INFO_BASE_ADDRESS,
    BOARD_INFO_REGISTERS_TEMPLATE,
    BOARD_INFO_SPAN,
)
from .device_info import DEVICE_INFO_REGISTERS
from .main_controller import MAIN_CONTROLLER_REGISTERS
from .maintenance import MAINTENANCE_REGISTERS
from .models import (
    DEFAULT_LANGUAGE,
    INVALID_VALUES,
    SUPPORTED_LANGUAGES,
    AccessMode,
    BitDefinition,
    DataType,
    EnumValueDefinition,
    LocalizedText,
    RegisterDefinition,
    decode_bitfield,
    localized_text,
)
from .system_discovery import SYSTEM_DISCOVERY_REGISTERS
from .zones import (
    ZONE_BASE_ADDRESS,
    ZONE_REGISTER_SPAN,
    ZONE_REGISTERS_TEMPLATE,
)

# All non-zone registers combined for easy iteration
ALL_REGISTERS = (
    SYSTEM_DISCOVERY_REGISTERS
    + MAIN_CONTROLLER_REGISTERS
    + APPLIANCE_REGISTERS
    + MAINTENANCE_REGISTERS
)

__all__ = [
    "ALL_REGISTERS",
    "APPLIANCE_REGISTERS",
    "BOARD_INFO_BASE_ADDRESS",
    "BOARD_INFO_REGISTERS_TEMPLATE",
    "BOARD_INFO_SPAN",
    "DEFAULT_LANGUAGE",
    "DEVICE_INFO_REGISTERS",
    "INVALID_VALUES",
    "MAIN_CONTROLLER_REGISTERS",
    "MAINTENANCE_REGISTERS",
    "SUPPORTED_LANGUAGES",
    "SYSTEM_DISCOVERY_REGISTERS",
    "ZONE_BASE_ADDRESS",
    "ZONE_REGISTER_SPAN",
    "ZONE_REGISTERS_TEMPLATE",
    "AccessMode",
    "BitDefinition",
    "DataType",
    "EnumValueDefinition",
    "LocalizedText",
    "RegisterDefinition",
    "decode_bitfield",
    "get_board_registers",
    "get_zone_registers",
    "localized_text",
]
