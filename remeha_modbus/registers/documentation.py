# -*- coding: utf-8 -*-
"""Render the remeha_modbus register catalog as Markdown documentation."""

from __future__ import annotations

from .appliance import APPLIANCE_REGISTERS
from .boards import (
    BOARD_INFO_BASE_ADDRESS,
    BOARD_INFO_REGISTERS_TEMPLATE,
    BOARD_INFO_SPAN,
)
from .device_info import DEVICE_INFO_REGISTERS
from .main_controller import MAIN_CONTROLLER_REGISTERS
from .maintenance import MAINTENANCE_REGISTERS
from . import ALL_REGISTERS
from .models import DataType, RegisterDefinition, SUPPORTED_LANGUAGES
from .system_discovery import SYSTEM_DISCOVERY_REGISTERS
from .zones import (
    ZONE_BASE_ADDRESS,
    ZONE_REGISTER_SPAN,
    ZONE_REGISTERS_TEMPLATE,
)


ACCESS_LABELS = {"READ": "read", "READ_WRITE": "read/write"}


def _cell(text: object) -> str:
    return str(text).replace("|", "\\|")


def _gain(value: float) -> str:
    return f"{value:g}"


def _address_range(registers: list[RegisterDefinition]) -> str:
    start = min(reg.address for reg in registers)
    end = max(reg.address + reg.register_count - 1 for reg in registers)
    return f"{start}–{end}"


def _register_table(
    registers: list[RegisterDefinition],
    name_fn,
    address_fn,
    extra_header: tuple[str, ...] = (),
    extra_fn=None,
    address_label: str = "Address",
    language: str = "en",
) -> list[str]:
    header = [
        "Name",
        "Label",
        *extra_header,
        address_label,
        "Type",
        "Words",
        "Access",
        "Gain",
        "Unit",
        "Description",
    ]
    alignment = (
        ["---", "---"]
        + ["---:"] * len(extra_header)
        + ["---:", "---", "---:", "---", "---:", "---", "---"]
    )
    lines = [
        "| " + " | ".join(header) + " |",
        "|" + "|".join(alignment) + "|",
    ]
    for reg in registers:
        row = [
            f"`{_cell(name_fn(reg))}`",
            _cell(reg.label_for(language)),
            *(extra_fn(reg) if extra_fn else ()),
            _cell(address_fn(reg)),
            f"`{reg.data_type.name}`",
            str(reg.register_count),
            ACCESS_LABELS[reg.access.name],
            _gain(reg.gain),
            _cell(reg.unit or "–"),
            _cell(reg.description_for(language)),
        ]
        lines.append("| " + " | ".join(row) + " |")
    return lines


def _localized_options_table(
    items,
    first_header: str,
    first_value_fn,
) -> list[str]:
    """Render one value table with technical names and localized labels."""
    header = [
        first_header,
        "Technical name",
        *(f"Label ({language})" for language in SUPPORTED_LANGUAGES),
    ]
    alignment = ["---:", "---", *["---"] * len(SUPPORTED_LANGUAGES)]
    lines = [
        "| " + " | ".join(header) + " |",
        "|" + "|".join(alignment) + "|",
    ]
    for raw_value, definition in sorted(items):
        row = [
            _cell(first_value_fn(raw_value)),
            f"`{_cell(definition.name)}`",
            *(
                _cell(definition.label[language])
                for language in SUPPORTED_LANGUAGES
            ),
        ]
        lines.append("| " + " | ".join(row) + " |")
    return lines


def _value_definitions(
    registers: list[RegisterDefinition],
    name_fn,
    lines: list[str],
) -> None:
    enums = [reg for reg in registers if reg.enum_values]
    if enums:
        lines.extend(["", "**Enumeration values**", ""])
        for reg in enums:
            lines.extend([f"`{name_fn(reg)}`", ""])
            lines.extend(
                _localized_options_table(
                    reg.enum_values.items(),
                    "Value",
                    str,
                )
            )
            lines.append("")

    raw_enums = [
        name_fn(reg)
        for reg in registers
        if reg.data_type == DataType.ENUM8 and not reg.enum_values
    ]
    if raw_enums:
        lines.extend(
            [
                "No enum table is defined for these ENUM8 registers; they return "
                "the numeric raw value: "
                + ", ".join(f"`{name}`" for name in raw_enums)
                + ".",
            ]
        )

    bitfields = [reg for reg in registers if reg.bit_definitions]
    if bitfields:
        lines.extend(
            [
                "",
                "**Bitfields**",
                "",
                "`read_register()` returns the raw value as an integer; "
                "`decode_bitfield(register, value)` returns the active flag names. "
                "Pass `language=` to `decode_bitfield()` to select localized labels.",
                "",
            ]
        )
        for reg in bitfields:
            lines.extend([f"`{name_fn(reg)}`", ""])
            lines.extend(
                _localized_options_table(
                    reg.bit_definitions.items(),
                    "Bit",
                    str,
                )
            )
            lines.append("")


def _section(
    lines: list[str],
    title: str,
    intro: str,
    registers: list[RegisterDefinition],
    *,
    name_fn=lambda reg: reg.name,
    address_fn=lambda reg: str(reg.address),
    extra_header: tuple[str, ...] = (),
    extra_fn=None,
    address_label: str = "Address",
    language: str = "en",
) -> None:
    lines.extend(["", f"## {title}", "", intro, ""])
    lines.extend(
        _register_table(
            registers,
            name_fn,
            address_fn,
            extra_header,
            extra_fn,
            address_label,
            language,
        )
    )
    _value_definitions(registers, name_fn, lines)


def render_registers_markdown(language: str = "en") -> str:
    lines: list[str] = [
        "# Sensors and registers of the remeha_modbus library",
        "",
        "Status: 2026-12-18 · Library version 0.2.1",
        "",
        "This overview documents all registers that `remeha_modbus` currently offers "
        "through the GTW-08 gateway: measurements, states, counters as well as "
        "setpoints and configuration values. The tables are generated from the "
        "register definition modules in `remeha_modbus/registers/`. `Name` is the stable "
        "technical identifier; `Label` and `Description` are shown in the selected "
        "language (`en` or `de`).",
        "",
        "Regenerate with:",
        "",
        "```bash",
        "python scripts/generate_sensor_docs.py",
        "```",
        "",
        "## Overview",
        "",
        "| Group | Read via | Definitions | Address range |",
        "|---|---|---:|---|",
        f"| GTW-08 device information | `read_device_info()` | {len(DEVICE_INFO_REGISTERS)} | {_address_range(DEVICE_INFO_REGISTERS)} |",
        f"| System discovery | `read_system_discovery()`, `read_all_sensors()` | {len(SYSTEM_DISCOVERY_REGISTERS)} | {_address_range(SYSTEM_DISCOVERY_REGISTERS)} |",
        "| Board information | `read_device_info()` → `board_1` … `board_n` | "
        f"{len(BOARD_INFO_REGISTERS_TEMPLATE)} fields per board, up to 10 boards | "
        f"{BOARD_INFO_BASE_ADDRESS}–{BOARD_INFO_BASE_ADDRESS + 10 * BOARD_INFO_SPAN - 1} |",
        f"| Main controller monitoring | `read_main_controller()`, `read_all_sensors()` | {len(MAIN_CONTROLLER_REGISTERS)} | {_address_range(MAIN_CONTROLLER_REGISTERS)} |",
        f"| Appliance | `read_appliance()`, `read_all_sensors()` | {len(APPLIANCE_REGISTERS)} | {_address_range(APPLIANCE_REGISTERS)} |",
        f"| Maintenance | `read_maintenance()`, `read_all_sensors()` | {len(MAINTENANCE_REGISTERS)} | {_address_range(MAINTENANCE_REGISTERS)} |",
        f"| Zones / circuits | `read_zone(1)` … `read_zone(12)` | {len(ZONE_REGISTERS_TEMPLATE)} fields per zone, 12 zones | "
        f"{ZONE_BASE_ADDRESS}–{ZONE_BASE_ADDRESS + 12 * ZONE_REGISTER_SPAN - 1} |",
        "",
        f"`read_all_sensors()` reads the {len(ALL_REGISTERS)} registers from system discovery, "
        "main controller, appliance and maintenance. Device information, board "
        "information and zones are not part of `ALL_REGISTERS` and are read through "
        "the respective functions.",
        "",
        "## Legend",
        "",
        "- **Name**: key in the result dictionary. For zones, `zone{n}_<name>` is used "
        "(e.g. `zone1_zone_mode`). In the board sub-dictionaries `board_1` … `board_n`, "
        "the keys are named `board{n}_<name>` (e.g. `board1_device_type`).",
        "- **Address**: start address of the holding register (decimal). The library "
        "reads with Modbus function code 03 and writes with 06 or 16.",
        "- **Type**: `RegisterDefinition.data_type`. Types used in the catalog are "
        "`UINT8`, `UINT16`, `UINT32`, `INT16`, `ENUM8` and `VISIBLE_STRING`.",
        "- **Words**: number of 16-bit registers occupied; multi-word values are "
        "assembled big-endian (first register = most significant word).",
        "- **Access**: `read` = read-only; `read/write` = writable via `write_register()` "
        "(subject to approval by the device).",
        "- **Gain**: multiplier raw value → physical value. The library rounds the "
        "result to four decimal places.",
        "- **Unit**: unit of the scaled value; “–” = no unit.",
        "",
        "### Return values and special values",
        "",
        "- **Invalid measurements** are returned as `None` by `read_register()`. For "
        "the types used in the catalog: `UINT8` = `0xFF` (255), `UINT16` = `0xFFFF` "
        "(65535), `UINT32` = `0xFFFFFFFF`, `INT16` = `-32768`, `ENUM8` = `0xFF`. "
        "Registers can declare additional inactive decoded raw values in "
        "`RegisterDefinition.inactive_values`; those return the `INACTIVE` "
        "sentinel. `RegisterDefinition.device_not_available_values` return the "
        "`DEVICE_NOT_AVAILABLE` sentinel.",
        "- **ENUM8 registers with an enum table** return the stable technical enum "
        "name, e.g. `0` → `both`; use `enum_label_for(value, language)` for the "
        "localized display label. Unknown raw values return `unknown(<value>)`. "
        "ENUM8 registers without a table return the integer.",
        "- **Bitfields** are not automatically split into text; `read_register()` "
        "returns the raw value, `decode_bitfield(register, value)` returns the active "
        "stable flag names as a comma-separated string. Pass `language=` to get the "
        "localized labels. Undefined bits appear as `Bit<n>`; if no bit is set, "
        "`decode_bitfield` returns an empty string.",
        "- **Read errors**: group functions store the `NOT_SUPPORTED` sentinel for "
        "each affected register; `read_all_sensors()` instead returns `None` on a "
        "`ConnectionError`. A Modbus-reported error (e.g. invalid address) is not "
        "distinguished from a communication error.",
        "- **Read validation and retries:** a response with a register count other "
        "than `register.register_count` is re-read up to `read_attempts` times "
        "(default 3, with `read_retry_delay` between attempts); after the last "
        "attempt a `ConnectionError` is raised. An ENUM8 value outside its enum "
        "table or a bitfield with undefined bits set is likewise re-read, but after "
        "the last attempt the last decoded value is returned. Plausible but wrong "
        "values cannot be detected from a single response.",
        "",
    ]

    inactive_value_registers = [reg for reg in ALL_REGISTERS if reg.inactive_values]
    if inactive_value_registers:
        lines.extend(
            [
                "",
                "### Register-specific inactive values",
                "",
                "These decoded raw values (compared before applying gain) mark a "
                "reading as inactive and return the `INACTIVE` sentinel for the "
                "listed register only:",
                "",
                "| Register | Label | Inactive decoded raw values |",
                "|---|---|---|",
            ]
        )
        for reg in inactive_value_registers:
            values = ", ".join(f"`{value}`" for value in reg.inactive_values)
            lines.append(
                f"| `{reg.name}` | {_cell(reg.label_for(language))} | {values} |"
            )
        lines.append("")

    device_not_available_registers = [
        reg for reg in ALL_REGISTERS if reg.device_not_available_values
    ]
    if device_not_available_registers:
        lines.extend(
            [
                "",
                "### Register-specific device-not-available values",
                "",
                "These decoded raw values mark a reading as device not available "
                "and return the `DEVICE_NOT_AVAILABLE` sentinel for the listed "
                "register only:",
                "",
                "| Register | Label | Device-not-available decoded raw values |",
                "|---|---|---|",
            ]
        )
        for reg in device_not_available_registers:
            values = ", ".join(
                f"`{value}`" for value in reg.device_not_available_values
            )
            lines.append(
                f"| `{reg.name}` | {_cell(reg.label_for(language))} | {values} |"
            )
        lines.append("")

    _section(
        lines,
        "GTW-08 device information",
        "Gateway master data. `read_device_info()` returns these fields together "
        "with the board sub-dictionaries.",
        DEVICE_INFO_REGISTERS,
        language=language,
    )

    _section(
        lines,
        "System discovery",
        "Number and type of detected boards and circuits as well as configuration "
        "state. Part of `read_all_sensors()`.",
        SYSTEM_DISCOVERY_REGISTERS,
        language=language,
    )

    lines.extend(
        [
            "",
            "## Board information (board template)",
            "",
            "Each detected board occupies six registers. Board *n* starts at "
            f"`{BOARD_INFO_BASE_ADDRESS} + (n - 1) * {BOARD_INFO_SPAN}` (n = 1…10). "
            "`read_device_info()` stores the values under `board_1` … `board_n`; the "
            "keys inside are `board{n}_<name>`.",
            "",
        ]
    )
    lines.extend(
        _register_table(
            BOARD_INFO_REGISTERS_TEMPLATE,
            lambda reg: f"board{{n}}_{reg.name}",
            lambda reg: str(BOARD_INFO_BASE_ADDRESS + reg.address),
            extra_header=("Offset",),
            extra_fn=lambda reg: (str(reg.address),),
            address_label="Board 1 address",
            language=language,
        )
    )
    _value_definitions(BOARD_INFO_REGISTERS_TEMPLATE, lambda reg: reg.name, lines)

    _section(
        lines,
        "Main controller monitoring",
        "Setpoints, actual values, status bitfields and counters of the main "
        "controller. Part of `read_all_sensors()`.",
        MAIN_CONTROLLER_REGISTERS,
        language=language,
    )

    _section(
        lines,
        "Appliance",
        "Temperatures, pressure, flow, power, status, counters and enable flags of "
        "the appliance. Part of `read_all_sensors()`.",
        APPLIANCE_REGISTERS,
        language=language,
    )

    _section(
        lines,
        "Maintenance",
        "Maintenance status, service counters and the first error instance. Part of "
        "`read_all_sensors()`.",
        MAINTENANCE_REGISTERS,
        language=language,
    )

    lines.extend(
        [
            "",
            "## Zones / circuits (chapter 9)",
            "",
            "The GTW-08 supports up to 12 circuits with an identical register layout. "
            f"Each zone occupies {ZONE_REGISTER_SPAN} registers; zone *n* starts at "
            f"`{ZONE_BASE_ADDRESS} + (n - 1) * {ZONE_REGISTER_SPAN}`. "
            "`read_zone(n)` returns the fields with the prefix `zone{n}_`. "
            "The table shows the template; the column “Zone 1 address” applies to "
            "`read_zone(1)`. The address for zone *n* is "
            f"`{ZONE_BASE_ADDRESS} + (n - 1) * {ZONE_REGISTER_SPAN} + offset`.",
            "",
        ]
    )
    lines.extend(
        _register_table(
            ZONE_REGISTERS_TEMPLATE,
            lambda reg: f"zone{{n}}_{reg.name}",
            lambda reg: str(ZONE_BASE_ADDRESS + reg.address),
            extra_header=("Offset",),
            extra_fn=lambda reg: (str(reg.address),),
            address_label="Zone 1 address",
            language=language,
        )
    )
    _value_definitions(
        ZONE_REGISTERS_TEMPLATE,
        lambda reg: f"zone{{n}}_{reg.name}",
        lines,
    )

    lines.extend(
        [
            "",
            "## Known limitations (as of 2026-12-18)",
            "",
            "These points affect the interpretation of the tabulated values. Details "
            "are in [analysis.md](analysis.md).",
            "",
            "- **`appliance_error` / `current_error_1`–`current_error_10`:** raw "
            "value `0xFFFF` is the documented invalid UINT16 sentinel and is "
            "returned as `None`; for these error-code registers it means “no error "
            "code”. Raw value `0xFFFE` (“device not available”) returns "
            "`DEVICE_NOT_AVAILABLE`; all other values are device-specific error "
            "codes.",
            "- **`error_priority_1`–`error_priority_10`:** raw value `255` is mapped "
            "to `no_error` (en: “No error”, de: “Kein Fehler”). The original 2019 "
            "parameter list documents this value explicitly; the 2023 manual's "
            "error-priority table lists only 0, 3 and 6.",
            "- **`main_controller_backup1_*` / `main_controller_backup2_*`:** these "
            "four counters come only from the 2019 parameter list and are not yet "
            "confirmed on a system with an installed backup heater. The gas-only "
            "live installation returns `0xFFFFFFFF`, handled as `INACTIVE`. "
            "Community feedback from an installation with an active auxiliary "
            "heater is requested.",
            "- **INT8 (latent):** the decoder handles negative INT8 values "
            "incorrectly (e.g. 0xFF → 255 instead of −1). No register currently "
            "uses this type.",
            "",
        ]
    )
    return "\n".join(lines)
