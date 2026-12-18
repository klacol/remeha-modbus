# -*- coding: utf-8 -*-
"""Register definitions for maintenance and error information (chapter 8)."""

from .models import AccessMode, DataType, RegisterDefinition, _enum, _text


MAINTENANCE_REGISTERS = [
    RegisterDefinition(
        address=512, name="service_required",
        label=_text("Service required", "Wartung erforderlich"),
        description=_text("Maintenance required", "Wartung erforderlich"),
        data_type=DataType.ENUM8, access=AccessMode.READ,
        enum_values={
            0: _enum("not_required", "No", "Nein"),
            1: _enum("required", "Yes", "Ja"),
        },
    ),
    RegisterDefinition(
        address=513, name="service_notification",
        label=_text("Service notification", "Wartungsmeldung"),
        description=_text("Current or upcoming maintenance notification", "Aktuelle oder bevorstehende Wartungsmeldung"),
        data_type=DataType.ENUM8, access=AccessMode.READ,
        enum_values={
            # Values from the GTW-08 configuration manual 7854678 v01 (2023).
            0: _enum("none", "No notification", "Keine Meldung"),
            1: _enum("a", "A", "A"),
            2: _enum("b", "B", "B"),
            3: _enum("c", "C", "C"),
            4: _enum("custom", "Custom", "Benutzerdefiniert"),
            5: _enum("d", "D", "D"),
        },
    ),
    RegisterDefinition(
        address=514, name="maintenance_service_burning_hours",
        label=_text("Service burning hours", "Brennstunden seit Wartung"),
        description=_text("Burner hours since the last service", "Brennstunden seit Wartung"),
        data_type=DataType.UINT16, access=AccessMode.READ,
        gain=2.0, unit="h",
    ),
    RegisterDefinition(
        address=515, name="service_operating_hours",
        label=_text("Service operating hours", "Betriebsstunden seit Wartung"),
        description=_text("Operating hours since the last service", "Betriebsstunden seit letzter Wartung"),
        data_type=DataType.UINT16, access=AccessMode.READ,
        gain=2.0, unit="h",
    ),
    RegisterDefinition(
        address=531, name="appliance_on_error",
        label=_text("Appliance error present", "Fehler am Gerät vorhanden"),
        description=_text("Indicates whether an appliance error is present", "Fehler am Gerät vorhanden"),
        data_type=DataType.ENUM8, access=AccessMode.READ,
        enum_values={
            0: _enum("no_error", "No", "Nein"),
            1: _enum("error_present", "Yes", "Ja"),
        },
    ),
    RegisterDefinition(
        address=532, name="current_error_1",
        label=_text("Current error 1", "Fehlercode 1"),
        description=_text("Error code of instance 1", "Fehlercode Instanz 1"),
        data_type=DataType.UINT16, access=AccessMode.READ,
        device_not_available_values=(0xFFFE,),
    ),
    RegisterDefinition(
        address=533, name="error_priority_1",
        label=_text("Error priority 1", "Fehlerstufe 1"),
        description=_text("Error priority of instance 1", "Fehlerstufe Instanz 1"),
        data_type=DataType.ENUM8, access=AccessMode.READ,
        enum_values={
            0: _enum("lockout", "Lockout", "Verriegelung"),
            3: _enum("blocking", "Blocking", "Sperrung"),
            6: _enum("warning", "Warning", "Warnung"),
            # 255 = no error: observed on the device; the parameter list omits it here.
            255: _enum("no_error", "No error", "Kein Fehler"),
        },
    ),
]
