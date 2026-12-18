# -*- coding: utf-8 -*-
"""Zone register template (chapter 9)."""

from .models import AccessMode, DataType, RegisterDefinition, _enum, _text


ZONE_BASE_ADDRESS = 640


ZONE_REGISTER_SPAN = 512


ZONE_REGISTERS_TEMPLATE = [
    RegisterDefinition(
        address=0, name="zone_type",
        label=_text("Zone type", "Kreisart"),
        description=_text("Type of zone", "Art des Kreises"),
        data_type=DataType.ENUM8, access=AccessMode.READ,
        enum_values={
            0: _enum("not_present", "not present", "nicht vorhanden"),
            1: _enum("heating_only", "heating only", "nur HZG"),
            2: _enum("heating_cooling", "heating + cooling", "HZG + Kühlung"),
            3: _enum("dhw", "DHW", "TWW"),
            4: _enum("process_heat", "process heat", "Prozesswärme"),
            5: _enum("swimming_pool", "swimming pool", "Schwimmbad"),
            254: _enum("other", "other", "Sonstige"),
        },
    ),
    RegisterDefinition(
        address=1, name="zone_function",
        label=_text("Zone function", "Kreisfunktion"),
        description=_text("Function of the zone", "Funktion des Kreises"),
        data_type=DataType.ENUM8, access=AccessMode.READ,
        enum_values={
            0: _enum("disabled", "disabled", "deaktiviert"),
            1: _enum("unmixed", "unmixed", "ungemischt"),
            2: _enum("mixing_circuit", "mixing circuit", "Mischerkreis"),
            3: _enum("swimming_pool", "swimming pool", "Schwimmbad"),
            4: _enum("high_temperature", "high temperature", "Hochtemperatur"),
            5: _enum("fan_coil_unit", "fan coil unit", "Gebläsekonvektor"),
            6: _enum("dhw_tank", "DHW tank", "TWW-Speicher"),
            7: _enum("electric_dhw_tank", "electric DHW tank", "Elektr. TWW-Speicher"),
            8: _enum("time_program", "time program", "Zeitprogramm"),
            9: _enum("process_heat", "process heat", "Prozesswärme"),
            10: _enum("dhw_stratification", "DHW stratification", "TWW Schichten"),
            11: _enum("dhw_bic", "DHW BIC", "TWW BIC"),
            12: _enum("commercial_dhw_tank", "commercial DHW tank", "Gewerbl. WW-Speicher"),
            254: _enum("dhw_primary", "DHW primary", "TWW primär"),
        },
    ),
    RegisterDefinition(
        address=8, name="zone_flow_setpoint",
        label=_text("Flow setpoint", "Vorlauftemperatur-Sollwert"),
        description=_text("Temperature setpoint for the zone", "Temperatursollwert für Kreis"),
        data_type=DataType.UINT16, access=AccessMode.READ_WRITE,
        gain=0.01, unit="°C",
    ),
    RegisterDefinition(
        address=9, name="zone_mode",
        label=_text("Zone mode", "Kreismodus"),
        description=_text("Mode of the zone", "Modus des Kreises"),
        data_type=DataType.ENUM8, access=AccessMode.READ_WRITE,
        enum_values={
            0: _enum("time_program", "time program", "Zeitprogramm"),
            1: _enum("manual", "manual", "Manuell"),
            2: _enum("frost_protection", "frost protection", "Frostschutz"),
        },
    ),
    RegisterDefinition(
        address=10, name="zone_room_setpoint_1",
        label=_text("Room temperature setpoint 1", "Raumtemperatursollwert 1"),
        description=_text("Room temperature setpoint for user activity 1", "Raumtemperatursollwert Benutzeraktivität 1"),
        data_type=DataType.UINT16, access=AccessMode.READ_WRITE,
        gain=0.01, unit="°C",
    ),
    RegisterDefinition(
        address=25, name="zone_dhw_comfort_setpoint",
        label=_text("DHW comfort setpoint", "Warmwassertemperatur Komfort"),
        description=_text("Domestic hot water comfort temperature", "Komfort-Warmwassertemperatur"),
        data_type=DataType.UINT16, access=AccessMode.READ_WRITE,
        gain=0.01, unit="°C",
    ),
    RegisterDefinition(
        address=26, name="zone_dhw_reduced_setpoint",
        label=_text("DHW reduced setpoint", "Warmwassertemperatur reduziert"),
        description=_text("Reduced domestic hot water temperature", "Reduzierte Warmwassertemperatur"),
        data_type=DataType.UINT16, access=AccessMode.READ_WRITE,
        gain=0.01, unit="°C",
    ),
]
