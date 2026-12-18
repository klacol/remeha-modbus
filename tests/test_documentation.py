# -*- coding: utf-8 -*-
"""Tests for the Markdown documentation renderer."""

from remeha_modbus.registers import (
    ALL_REGISTERS,
    BOARD_INFO_REGISTERS_TEMPLATE,
    DEVICE_INFO_REGISTERS,
    ZONE_REGISTERS_TEMPLATE,
)
from remeha_modbus.registers.documentation import render_registers_markdown


def test_english_markdown_contains_technical_names_and_labels():
    markdown = render_registers_markdown("en")
    assert "| `outside_temperature` | Outside temperature |" in markdown
    assert "| Value | Technical name | Label (en) | Label (de) |" in markdown
    assert "| 0 | `both` | both | beide |" in markdown
    assert "| Bit | Technical name | Label (en) | Label (de) |" in markdown
    assert "| 0 | `flame` | Flame | Flamme |" in markdown


def test_german_markdown_uses_german_labels():
    markdown = render_registers_markdown("de")
    assert "| `outside_temperature` | Außentemperatur |" in markdown
    assert "| 0 | `both` | both | beide |" in markdown


def test_markdown_mentions_every_register_template():
    markdown = render_registers_markdown("en")
    for reg in [*DEVICE_INFO_REGISTERS, *ALL_REGISTERS]:
        assert f"`{reg.name}`" in markdown
    for reg in BOARD_INFO_REGISTERS_TEMPLATE:
        assert f"`board{{n}}_{reg.name}`" in markdown
    for reg in ZONE_REGISTERS_TEMPLATE:
        assert f"`zone{{n}}_{reg.name}`" in markdown
