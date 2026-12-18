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
            # Values from GTW-08 configuration manual 7854678 v01 (2023).
            0: _enum("scheduling", "Scheduling", "Zeitprogramm"),
            1: _enum("manual", "Manual", "Manuell"),
            2: _enum("off", "Off", "Aus"),
        },
    ),
    RegisterDefinition(
        address=10, name="zone_room_setpoint_1",
        label=_text("Room temperature setpoint 1", "Raumtemperatursollwert 1"),
        description=_text("Room temperature setpoint for user activity 1", "Raumtemperatursollwert Benutzeraktivität 1"),
        data_type=DataType.UINT16, access=AccessMode.READ_WRITE,
        gain=0.1, unit="°C",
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
    RegisterDefinition(
        address=460, name="flow_temperature",
        label=_text("Flow temperature", "Vorlauftemperatur"),
        description=_text("Measured flow temperature of the zone", "Gemessene Vorlauftemperatur des Kreises"),
        data_type=DataType.INT16, access=AccessMode.READ,
        gain=0.01, unit="°C",
        inactive_values=(-1,),
    ),
    RegisterDefinition(
        address=461, name="current_flow_setpoint",
        label=_text("Current flow setpoint", "Aktueller Vorlauf-Sollwert"),
        description=_text("Current flow temperature setpoint of the zone", "Aktueller Vorlauftemperatur-Sollwert des Kreises"),
        data_type=DataType.UINT16, access=AccessMode.READ,
        gain=0.01, unit="°C",
    ),
    RegisterDefinition(
        address=466, name="heating_demand",
        label=_text("Heating demand", "Heizanforderung"),
        description=_text("On/off heating demand for the zone", "Ein/Aus-Heizanforderung des Kreises"),
        data_type=DataType.ENUM8, access=AccessMode.READ,
        enum_values={
            0: _enum("off", "Off", "Aus"),
            1: _enum("on", "On", "Ein"),
        },
    ),
    RegisterDefinition(
        address=467, name="current_activity",
        label=_text("Current activity", "Aktuelle Aktivität"),
        description=_text("Current activity of the zone", "Aktuelle Aktivität des Kreises"),
        data_type=DataType.ENUM8, access=AccessMode.READ,
        enum_values={
            0: _enum("off", "Off", "Aus"),
            1: _enum("eco", "Eco", "Eco"),
            2: _enum("comfort", "Comfort", "Komfort"),
            3: _enum("anti_legionella", "Anti legionella", "Anti-Legionellen"),
        },
    ),
    RegisterDefinition(
        address=468, name="current_operating_mode",
        label=_text("Current operating mode", "Aktueller Betriebsmodus"),
        description=_text("Current operating mode of the zone", "Aktueller Betriebsmodus des Kreises"),
        data_type=DataType.ENUM8, access=AccessMode.READ,
        enum_values={
            # Values from GTW-08 configuration manual 7854678 v01 (2023).
            0: _enum("scheduling", "Scheduling", "Zeitprogramm"),
            1: _enum("manual", "Manual", "Manuell"),
            2: _enum("off", "Off", "Aus"),
            3: _enum("temporary", "Temporary", "Temporär"),
        },
    ),
    RegisterDefinition(
        address=469, name="current_heating_mode",
        label=_text("Current heating mode", "Aktueller Heizmodus"),
        description=_text("Current operating mode of the zone", "Aktueller Modus, in dem der Kreis arbeitet"),
        data_type=DataType.ENUM8, access=AccessMode.READ,
        enum_values={
            0: _enum("standby", "Standby", "Standby"),
            1: _enum("heating", "Heating", "Heizung"),
            2: _enum("cooling", "Cooling", "Kühlen"),
        },
    ),
    RegisterDefinition(
        address=470, name="pump_running",
        label=_text("Pump running", "Pumpe läuft"),
        description=_text("Status of the pump of the zone", "Status der Pumpe des Kreises"),
        data_type=DataType.ENUM8, access=AccessMode.READ,
        enum_values={
            0: _enum("not_running", "No", "Nein"),
            1: _enum("running", "Yes", "Ja"),
        },
        inactive_values=(0xFF,),
    ),
    RegisterDefinition(
        address=475, name="pump_run_hours",
        label=_text("Pump run hours", "Pumpenstunden"),
        description=_text("Number of pump operating hours of the zone", "Anzahl der Betriebsstunden der Pumpe des Kreises"),
        data_type=DataType.UINT32, access=AccessMode.READ,
        register_count=2, unit="h",
        inactive_values=(0xFFFFFFFF,),
    ),
    RegisterDefinition(
        address=477, name="pump_starts",
        label=_text("Pump starts", "Pumpenstarts"),
        description=_text("Number of times the pump of the zone has started", "Anzahl der Starts der Pumpe des Kreises"),
        data_type=DataType.UINT32, access=AccessMode.READ,
        register_count=2,
        inactive_values=(0xFFFFFFFF,),
    ),
]
