# -*- coding: utf-8 -*-
"""Board information register template (part of chapter 5)."""

from .models import AccessMode, DataType, RegisterDefinition, _text


BOARD_INFO_REGISTERS_TEMPLATE = [
    RegisterDefinition(
        address=0, name="device_type",
        label=_text("Device type", "Gerätetyp"),
        description=_text("Device type (CU-EHC, EEC, SCB, ...)", "Gerätetyp (CU-EHC, EEC, SCB, ...)"),
        data_type=DataType.UINT16, access=AccessMode.READ,
    ),
    RegisterDefinition(
        address=1, name="software_version",
        label=_text("Software version", "Softwareversion"),
        description=_text("Software version", "Softwareversion"),
        data_type=DataType.UINT16, access=AccessMode.READ,
    ),
    RegisterDefinition(
        address=2, name="config_table_version",
        label=_text("Configuration table version", "Konfigurationstabellen-Version"),
        description=_text("Configuration table version", "Konfigurationstabelle Version"),
        data_type=DataType.UINT16, access=AccessMode.READ,
    ),
    RegisterDefinition(
        address=3, name="hardware_version",
        label=_text("Hardware version", "Hardwareversion"),
        description=_text("Hardware version", "Hardwareversion"),
        data_type=DataType.UINT16, access=AccessMode.READ,
    ),
    RegisterDefinition(
        address=4, name="article_number",
        label=_text("Article number", "Artikelnummer"),
        description=_text("Article number", "Artikelnummer"),
        data_type=DataType.UINT32, access=AccessMode.READ,
        register_count=2,
    ),
]


BOARD_INFO_BASE_ADDRESS = 129


BOARD_INFO_SPAN = 6
