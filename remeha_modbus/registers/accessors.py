# -*- coding: utf-8 -*-
"""Factory functions for concrete board and zone register instances."""

from .boards import (
    BOARD_INFO_BASE_ADDRESS,
    BOARD_INFO_REGISTERS_TEMPLATE,
    BOARD_INFO_SPAN,
)
from .models import RegisterDefinition
from .zones import ZONE_BASE_ADDRESS, ZONE_REGISTER_SPAN, ZONE_REGISTERS_TEMPLATE


def get_board_registers(board_number: int) -> list[RegisterDefinition]:
    """Get register definitions for a specific board instance (1-10)."""
    if not 1 <= board_number <= 10:
        raise ValueError(f"Board number must be 1-10, got {board_number}")
    base = BOARD_INFO_BASE_ADDRESS + (board_number - 1) * BOARD_INFO_SPAN
    registers = []
    for template in BOARD_INFO_REGISTERS_TEMPLATE:
        reg = RegisterDefinition(
            address=base + template.address,
            name=f"board{board_number}_{template.name}",
            label=dict(template.label),
            description={
                "en": f"{template.description['en']} (instance {board_number})",
                "de": f"{template.description['de']} (Instanz {board_number})",
            },
            data_type=template.data_type,
            access=template.access,
            gain=template.gain,
            unit=template.unit,
            register_count=template.register_count,
            enum_values=template.enum_values,
            bit_definitions=template.bit_definitions,
            inactive_values=template.inactive_values,
            device_not_available_values=template.device_not_available_values,
        )
        registers.append(reg)
    return registers


def get_zone_registers(zone_number: int) -> list[RegisterDefinition]:
    """Get register definitions for a specific zone (1-12).

    Each zone has the same register layout, offset by ZONE_REGISTER_SPAN.
    """
    if not 1 <= zone_number <= 12:
        raise ValueError(f"Zone number must be 1-12, got {zone_number}")

    base = ZONE_BASE_ADDRESS + (zone_number - 1) * ZONE_REGISTER_SPAN
    zone_regs = []
    for template in ZONE_REGISTERS_TEMPLATE:
        reg = RegisterDefinition(
            address=base + template.address,
            name=f"zone{zone_number}_{template.name}",
            label=dict(template.label),
            description={
                language: f"Zone {zone_number}: {text}"
                for language, text in template.description.items()
            },
            data_type=template.data_type,
            access=template.access,
            gain=template.gain,
            unit=template.unit,
            register_count=template.register_count,
            enum_values=template.enum_values,
            bit_definitions=template.bit_definitions,
            inactive_values=template.inactive_values,
            device_not_available_values=template.device_not_available_values,
        )
        zone_regs.append(reg)
    return zone_regs
