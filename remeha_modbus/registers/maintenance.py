# -*- coding: utf-8 -*-
"""Register definitions for maintenance and error information (chapter 8)."""

from .models import AccessMode, DataType, RegisterDefinition, _enum, _text


def _error_instance_registers(instance: int) -> tuple[RegisterDefinition, RegisterDefinition]:
    """Return the error-code and error-priority registers of one instance."""
    code_address = 532 + (instance - 1) * 2
    code = RegisterDefinition(
        address=code_address, name=f"current_error_{instance}",
        label=_text(f"Current error {instance}", f"Fehlercode {instance}"),
        description=_text(
            f"Error code of instance {instance}",
            f"Fehlercode Instanz {instance}",
        ),
        data_type=DataType.UINT16, access=AccessMode.READ,
        device_not_available_values=(0xFFFE,),
    )
    priority = RegisterDefinition(
        address=code_address + 1, name=f"error_priority_{instance}",
        label=_text(f"Error priority {instance}", f"Fehlerstufe {instance}"),
        description=_text(
            f"Error priority of instance {instance}",
            f"Fehlerstufe Instanz {instance}",
        ),
        data_type=DataType.ENUM8, access=AccessMode.READ,
        enum_values={
            0: _enum("lockout", "Lockout", "Verriegelung"),
            3: _enum("blocking", "Blocking", "Sperrung"),
            6: _enum("warning", "Warning", "Warnung"),
            # Documented in the 2019 parameter list and observed live; the 2023
            # manual's error-priority table lists only 0, 3 and 6.
            255: _enum("no_error", "No error", "Kein Fehler"),
        },
    )
    return code, priority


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
        address=516, name="service_burner_starts",
        label=_text("Service burner starts", "Brennerstarts seit Wartung"),
        description=_text(
            "Number of heat generator starts since the last service",
            "Anzahl der Erzeugerstarts seit der letzten Wartung",
        ),
        data_type=DataType.UINT32, access=AccessMode.READ,
        register_count=2,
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
]

for _instance in range(1, 11):
    MAINTENANCE_REGISTERS.extend(_error_instance_registers(_instance))
