# -*- coding: utf-8 -*-
"""Register definitions for system discovery (chapter 5)."""

from .models import AccessMode, DataType, RegisterDefinition, _enum, _text


SYSTEM_DISCOVERY_REGISTERS = [
    RegisterDefinition(
        address=128, name="number_of_devices",
        label=_text("Number of boards", "Anzahl der Platinen"),
        description=_text("Number of electronic boards present on the device", "Anzahl der elektronischen Platinen"),
        data_type=DataType.UINT8, access=AccessMode.READ,
    ),
    RegisterDefinition(
        address=189, name="number_of_zones",
        label=_text("Number of zones", "Anzahl der Kreise"),
        description=_text("Number of zones present on the device", "Anzahl der vorhandenen Kreise"),
        data_type=DataType.UINT8, access=AccessMode.READ,
    ),
    RegisterDefinition(
        address=191, name="number_of_zones_ch",
        label=_text("Number of heating zones", "Anzahl der Heizkreise"),
        description=_text("Number of heating zones present on the device", "Anzahl der Heizkreise"),
        data_type=DataType.UINT8, access=AccessMode.READ,
    ),
    RegisterDefinition(
        address=193, name="number_of_zones_dhw",
        label=_text("Number of DHW zones", "Anzahl der TWW-Kreise"),
        description=_text("Number of domestic hot water zones present on the device", "Anzahl der TWW-Kreise"),
        data_type=DataType.UINT8, access=AccessMode.READ,
    ),
    RegisterDefinition(
        address=197, name="buffer_tank_active",
        label=_text("Buffer tank active", "Puffertank aktiv"),
        description=_text("Indicates whether a buffer tank is active on the device", "Puffertank ist aktiv"),
        data_type=DataType.UINT8, access=AccessMode.READ,
    ),
    RegisterDefinition(
        address=198, name="cascade_active",
        label=_text("Cascade status", "Kaskadenstatus"),
        description=_text("Indicates whether the device is part of a cascade", "Gerät ist Teil einer Kaskade"),
        data_type=DataType.ENUM8, access=AccessMode.READ,
        enum_values={
            0: _enum("not_cascaded", "No", "Nein"),
            1: _enum("master", "Cascade master", "Kaskadenmaster"),
            2: _enum("slave", "Cascade slave", "Kaskadenslave"),
        },
    ),
    RegisterDefinition(
        address=200, name="reset_discovery_table",
        label=_text("Reset discovery table", "Ermittlungstabelle zurücksetzen"),
        description=_text("Reset the discovery table (write 0x5A to execute; automatically reset to 0)", "Ermittlungstabelle zurücksetzen (0x5A schreiben zum Ausführen, wird automatisch auf 0 zurückgesetzt)"),
        data_type=DataType.UINT8, access=AccessMode.READ_WRITE,
    ),
]
