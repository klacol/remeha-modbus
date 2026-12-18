# Sensors and registers of the remeha_modbus library

Status: 2026-12-18 · Library version 0.2.1

This overview documents all registers that `remeha_modbus` currently offers through the GTW-08 gateway: measurements, states, counters as well as setpoints and configuration values. The tables are generated from the register definitions in `remeha_modbus/registers.py`.

Regenerate with:

```bash
python scripts/generate_sensor_docs.py
```

## Overview

| Group | Read via | Definitions | Address range |
|---|---|---:|---|
| GTW-08 device information | `read_device_info()` | 2 | 1–11 |
| System discovery | `read_system_discovery()`, `read_all_sensors()` | 7 | 128–200 |
| Board information | `read_device_info()` → `board_1` … `board_n` | 5 fields per board, up to 10 boards | 129–188 |
| Main controller monitoring | `read_main_controller()`, `read_all_sensors()` | 16 | 256–292 |
| Appliance | `read_appliance()`, `read_all_sensors()` | 26 | 384–502 |
| Maintenance | `read_maintenance()`, `read_all_sensors()` | 7 | 512–533 |
| Zones / circuits | `read_zone(1)` … `read_zone(12)` | 7 fields per zone, 12 zones | 640–6783 |

`read_all_sensors()` reads the 56 registers from system discovery, main controller, appliance and maintenance. Device information, board information and zones are not part of `ALL_REGISTERS` and are read through the respective functions.

## Legend

- **Name**: key in the result dictionary. For zones, `zone{n}_<name>` is used (e.g. `zone1_zone_mode`). In the board sub-dictionaries `board_1` … `board_n`, the keys are named `board{n}_<name>` (e.g. `board1_device_type`).
- **Address**: start address of the holding register (decimal). The library reads with Modbus function code 03 and writes with 06 or 16.
- **Type**: `RegisterDefinition.data_type`. Types used in the catalog are `UINT8`, `UINT16`, `UINT32`, `INT16`, `ENUM8` and `VISIBLE_STRING`.
- **Words**: number of 16-bit registers occupied; multi-word values are assembled big-endian (first register = most significant word).
- **Access**: `read` = read-only; `read/write` = writable via `write_register()` (subject to approval by the device).
- **Gain**: multiplier raw value → physical value. The library rounds the result to four decimal places.
- **Unit**: unit of the scaled value; “–” = no unit.

### Return values and special values

- **Invalid measurements** are returned as `None` by `read_register()`. For the types used in the catalog: `UINT8` = `0xFF` (255), `UINT16` = `0xFFFF` (65535), `UINT32` = `0xFFFFFFFF`, `INT16` = `-32768`, `ENUM8` = `0xFF`.
- **ENUM8 registers with an enum table** return a text label, e.g. `0` → `"Winter"`. Unknown raw values return `unknown(<value>)`. ENUM8 registers without a table return the integer.
- **Bitfields** are not automatically split into text; `read_register()` returns the raw value, `decode_bitfield(register, value)` returns the active flags as a comma-separated string. Undefined bits appear as `Bit<n>`; if no bit is set, `decode_bitfield` returns an empty string.
- **Read errors**: group functions store the `NOT_SUPPORTED` sentinel for each affected register; `read_all_sensors()` instead returns `None` on a `ConnectionError`. A Modbus-reported error (e.g. invalid address) is not distinguished from a communication error.


## GTW-08 device information

Gateway master data. `read_device_info()` returns these fields together with the board sub-dictionaries.

| Name | Address | Type | Words | Access | Gain | Unit | Description |
|---|---:|---|---:|---|---:|---|---|
| `manufacturer_code` | 1 | `VISIBLE_STRING` | 10 | read | 1 | – | Herstellercode (USt-Code) des Gerätes |
| `device_type_gtw08` | 11 | `UINT16` | 1 | read | 1 | – | Gerätetyp GTW-08 |

## System discovery

Number and type of detected boards and circuits as well as configuration state. Part of `read_all_sensors()`.

| Name | Address | Type | Words | Access | Gain | Unit | Description |
|---|---:|---|---:|---|---:|---|---|
| `number_of_devices` | 128 | `UINT8` | 1 | read | 1 | – | Anzahl der elektronischen Platinen |
| `number_of_zones` | 189 | `UINT8` | 1 | read | 1 | – | Anzahl der vorhandenen Kreise |
| `number_of_zones_ch` | 191 | `UINT8` | 1 | read | 1 | – | Anzahl der Heizkreise |
| `number_of_zones_dhw` | 193 | `UINT8` | 1 | read | 1 | – | Anzahl der TWW-Kreise |
| `buffer_tank_active` | 197 | `UINT8` | 1 | read | 1 | – | Puffertank ist aktiv |
| `cascade_active` | 198 | `ENUM8` | 1 | read | 1 | – | Gerät ist Teil einer Kaskade |
| `reset_discovery_table` | 200 | `UINT8` | 1 | read/write | 1 | – | Ermittlungstabelle zurücksetzen (0x5A schreiben zum Ausführen, wird automatisch auf 0 zurückgesetzt) |

**Enumeration values:**

- `cascade_active`: `0` = Nein · `1` = Kaskadenmaster · `2` = Kaskadenslave

## Board information (board template)

Each detected board occupies six registers. Board *n* starts at `129 + (n - 1) * 6` (n = 1…10). `read_device_info()` stores the values under `board_1` … `board_n`; the keys inside are `board{n}_<name>`.

| Name | Offset | Board 1 address | Type | Words | Access | Gain | Unit | Description |
|---|---:|---:|---|---:|---|---:|---|---|
| `board{n}_device_type` | 0 | 129 | `UINT16` | 1 | read | 1 | – | Gerätetyp (CU-EHC, EEC, SCB, ...) |
| `board{n}_software_version` | 1 | 130 | `UINT16` | 1 | read | 1 | – | Softwareversion |
| `board{n}_config_table_version` | 2 | 131 | `UINT16` | 1 | read | 1 | – | Konfigurationstabelle Version |
| `board{n}_hardware_version` | 3 | 132 | `UINT16` | 1 | read | 1 | – | Hardwareversion |
| `board{n}_article_number` | 4 | 133 | `UINT32` | 2 | read | 1 | – | Artikelnummer |

## Main controller monitoring

Setpoints, actual values, status bitfields and counters of the main controller. Part of `read_all_sensors()`.

| Name | Address | Type | Words | Access | Gain | Unit | Description |
|---|---:|---|---:|---|---:|---|---|
| `power_setpoint` | 256 | `UINT8` | 1 | read/write | 1 | % | Leistungssollwert für Heizanforderung |
| `temperature_setpoint` | 257 | `INT16` | 1 | read/write | 0.01 | °C | Temperatursollwert für Heizanforderung |
| `algorithm_type` | 258 | `ENUM8` | 1 | read/write | 1 | – | Art der Regelung |
| `heat_demand_type` | 259 | `ENUM8` | 1 | read/write | 1 | – | Art der Heizanforderung |
| `main_controller_power_actual` | 272 | `UINT8` | 1 | read | 1 | % | Ist-Leistung (Zusammenfassung aller Kessel) |
| `main_controller_flow_temperature` | 273 | `INT16` | 1 | read | 0.01 | °C | Vorlauftemperatur des Geräts |
| `main_controller_return_temperature` | 274 | `INT16` | 1 | read | 0.01 | °C | Rücklauftemperatur des Geräts |
| `producer_status` | 275 | `UINT8` | 1 | read | 1 | – | Erzeuger-Statusbitfeld |
| `producer_request` | 276 | `UINT8` | 1 | read | 1 | – | Erzeuger-Anforderung |
| `appliance_error` | 277 | `UINT16` | 1 | read | 1 | – | Aktueller Fehler Gerät (0xFFFF = kein Fehler) |
| `appliance_error_priority` | 278 | `ENUM8` | 1 | read | 1 | – | Priorität Gerätefehler |
| `appliance_status_1` | 279 | `UINT16` | 1 | read | 1 | – | Gerätestatus 1 |
| `appliance_status_2` | 280 | `UINT16` | 1 | read | 1 | – | Gerätestatus 2 |
| `main_controller_burner_starts` | 288 | `UINT32` | 2 | read | 1 | – | Zähler Brennerstarts |
| `main_controller_burner_hours` | 290 | `UINT32` | 2 | read | 1 | h | Zähler Brennerstunden |
| `main_controller_service_burning_hours` | 292 | `UINT16` | 1 | read | 1 | h | Brennstunden seit letzter Wartung |

**Enumeration values:**

- `algorithm_type`: `0` = beide · `1` = Leistung · `2` = Temperatur · `3` = keine
- `heat_demand_type`: `0` = keine · `7` = Heizung · `8` = Kühlung
- `appliance_error_priority`: `0` = Verriegelung · `3` = Sperrung · `6` = Warnung · `255` = Kein Fehler

**Bitfields** (the library returns the raw value as an integer; `decode_bitfield(register, value)` returns the active flag names):

- `producer_status`: `0` = `pump_active`, `1` = `power_engine_active`, `2` = `dhw_generating`, `3` = `ch_possible`, `4` = `dhw_possible`, `5` = `cooling_possible`, `6` = `electric_possible`, `7` = `lockout_present`
- `producer_request`: `0` = `frost_protection`, `1` = `frost_protection_pump_only`, `2` = `chimney_sweep`, `3` = `maintenance_request`
- `appliance_status_1`: `0` = `flame`, `1` = `heat_pump`, `2` = `electric_backup`, `3` = `electric_backup_2`, `4` = `dhw_electric_backup`, `5` = `maintenance_required`, `6` = `reset_required`, `7` = `water_pressure_low`
- `appliance_status_2`: `0` = `pump`, `1` = `three_way_valve_open`, `2` = `three_way_valve`, `3` = `three_way_valve_closed`, `4` = `dhw_active`, `5` = `ch_active`, `6` = `cooling_active`

## Appliance

Temperatures, pressure, flow, power, status, counters and enable flags of the appliance. Part of `read_all_sensors()`.

| Name | Address | Type | Words | Access | Gain | Unit | Description |
|---|---:|---|---:|---|---:|---|---|
| `outside_temperature` | 384 | `INT16` | 1 | read | 0.01 | °C | Außentemperaturmessung |
| `season_mode` | 385 | `ENUM8` | 1 | read | 1 | – | Jahreszeitbedingter Modus |
| `summer_winter_threshold` | 386 | `UINT16` | 1 | read/write | 0.01 | °C | Außentemperatur: Obergrenze für Heizung (30.5 = deaktiviert) |
| `frost_min_outside_temp` | 388 | `INT16` | 1 | read/write | 0.01 | °C | Außentemperatur für Frostschutzaktivierung |
| `force_summer_mode` | 389 | `ENUM8` | 1 | read/write | 1 | – | Sommermodus erzwingen |
| `appliance_flow_temperature` | 400 | `INT16` | 1 | read | 0.01 | °C | Vorlauftemperatur |
| `appliance_return_temperature` | 401 | `INT16` | 1 | read | 0.01 | °C | Rücklauftemperatur |
| `flue_gas_temperature` | 402 | `INT16` | 1 | read | 0.01 | °C | Abgastemperatur |
| `heat_pump_flow_temperature` | 403 | `INT16` | 1 | read | 0.01 | °C | Vorlauftemperatur Wärmepumpe |
| `heat_pump_return_temperature` | 404 | `INT16` | 1 | read | 0.01 | °C | Rücklauftemperatur Wärmepumpe |
| `internal_setpoint` | 405 | `UINT16` | 1 | read | 0.01 | °C | Interner Sollwert für Trinkwarmwasserbereitung |
| `ch_setpoint` | 406 | `UINT16` | 1 | read | 0.01 | °C | Heizungssollwert der Anlage |
| `water_pressure` | 409 | `UINT8` | 1 | read | 0.1 | bar | Aktueller Wasserdruck |
| `flow_rate` | 410 | `UINT16` | 1 | read | 0.01 | l/min | Durchfluss |
| `appliance_status` | 411 | `ENUM8` | 1 | read | 1 | – | Gerätestatus |
| `appliance_sub_status` | 412 | `ENUM8` | 1 | read | 1 | – | Geräte-Substatus |
| `appliance_power_actual` | 413 | `UINT16` | 1 | read | 0.1 | % | Tatsächlich erzeugte relative Leistung |
| `ionisation_current` | 415 | `UINT8` | 1 | read | 1 | µA | Flammenstrom |
| `appliance_burner_starts` | 419 | `UINT32` | 2 | read | 1 | – | Zähler Brennerstarts |
| `appliance_burner_hours` | 421 | `UINT32` | 2 | read | 1 | h | Zähler Brennerstunden |
| `ch_energy_consumption` | 433 | `UINT32` | 2 | read | 1 | kWh | Gesamtenergieverbrauch für Heizung |
| `dhw_energy_consumption` | 435 | `UINT32` | 2 | read | 1 | kWh | Gesamtenergieverbrauch für Trinkwasserbereitung |
| `cooling_energy_consumption` | 437 | `UINT32` | 2 | read | 1 | kWh | Gesamtenergieverbrauch für Kühlung |
| `ch_enabled` | 500 | `ENUM8` | 1 | read/write | 1 | – | Heizung erlaubt |
| `dhw_enabled` | 501 | `ENUM8` | 1 | read/write | 1 | – | Warmwasserbereitung erlaubt |
| `cooling_enabled` | 502 | `ENUM8` | 1 | read/write | 1 | – | Kühlung |

**Enumeration values:**

- `season_mode`: `0` = Winter · `1` = Winter Frostschutz · `2` = Sommer Neutralbereich · `3` = Sommer
- `force_summer_mode`: `0` = Off · `1` = On
- `ch_enabled`: `0` = Off · `1` = On
- `dhw_enabled`: `0` = Off · `1` = On
- `cooling_enabled`: `0` = Off · `1` = Active cooling on · `2` = Free cooling on

No enum table is defined for these ENUM8 registers; they return the numeric raw value: `appliance_status`, `appliance_sub_status`.

## Maintenance

Maintenance status, service counters and the first error instance. Part of `read_all_sensors()`.

| Name | Address | Type | Words | Access | Gain | Unit | Description |
|---|---:|---|---:|---|---:|---|---|
| `service_required` | 512 | `ENUM8` | 1 | read | 1 | – | Wartung erforderlich |
| `service_notification` | 513 | `ENUM8` | 1 | read | 1 | – | Aktuelle oder bevorstehende Wartungsmeldung |
| `maintenance_service_burning_hours` | 514 | `UINT16` | 1 | read | 1 | h | Brennstunden seit Wartung |
| `service_operating_hours` | 515 | `UINT16` | 1 | read | 1 | h | Betriebsstunden seit letzter Wartung |
| `appliance_on_error` | 531 | `ENUM8` | 1 | read | 1 | – | Fehler am Gerät vorhanden |
| `current_error_1` | 532 | `UINT16` | 1 | read | 1 | – | Fehlercode Instanz 1 |
| `error_priority_1` | 533 | `ENUM8` | 1 | read | 1 | – | Fehlerstufe Instanz 1 |

**Enumeration values:**

- `service_required`: `0` = Nein · `1` = Ja
- `service_notification`: `1` = A · `2` = B · `3` = C · `4` = Benutzerdefiniert
- `appliance_on_error`: `0` = Nein · `1` = Ja
- `error_priority_1`: `0` = Verriegelung · `3` = Sperrung · `6` = Warnung

## Zones / circuits (chapter 9)

The GTW-08 supports up to 12 circuits with an identical register layout. Each zone occupies 512 registers; zone *n* starts at `640 + (n - 1) * 512`. `read_zone(n)` returns the fields with the prefix `zone{n}_`. The table shows the template; the column “Zone 1 address” applies to `read_zone(1)`. The address for zone *n* is `640 + (n - 1) * 512 + offset`.

| Name | Offset | Zone 1 address | Type | Words | Access | Gain | Unit | Description |
|---|---:|---:|---|---:|---|---:|---|---|
| `zone{n}_zone_type` | 0 | 640 | `ENUM8` | 1 | read | 1 | – | Art des Kreises |
| `zone{n}_zone_function` | 1 | 641 | `ENUM8` | 1 | read | 1 | – | Funktion des Kreises |
| `zone{n}_zone_flow_setpoint` | 8 | 648 | `UINT16` | 1 | read/write | 0.01 | °C | Temperatursollwert für Kreis |
| `zone{n}_zone_mode` | 9 | 649 | `ENUM8` | 1 | read/write | 1 | – | Modus des Kreises |
| `zone{n}_zone_room_setpoint_1` | 10 | 650 | `UINT16` | 1 | read/write | 0.01 | °C | Raumtemperatursollwert Benutzeraktivität 1 |
| `zone{n}_zone_dhw_comfort_setpoint` | 25 | 665 | `UINT16` | 1 | read/write | 0.01 | °C | Komfort-Warmwassertemperatur |
| `zone{n}_zone_dhw_reduced_setpoint` | 26 | 666 | `UINT16` | 1 | read/write | 0.01 | °C | Reduzierte Warmwassertemperatur |

**Enumeration values:**

- `zone{n}_zone_type`: `0` = nicht vorhanden · `1` = nur HZG · `2` = HZG + Kühlung · `3` = TWW · `4` = Prozesswärme · `5` = Schwimmbad · `254` = Sonstige
- `zone{n}_zone_function`: `0` = deaktiviert · `1` = ungemischt · `2` = Mischerkreis · `3` = Schwimmbad · `4` = Hochtemperatur · `5` = Gebläsekonvektor · `6` = TWW-Speicher · `7` = Elektr. TWW-Speicher · `8` = Zeitprogramm · `9` = Prozesswärme · `10` = TWW Schichten · `11` = TWW BIC · `12` = Gewerbl. WW-Speicher · `254` = TWW primär
- `zone{n}_zone_mode`: `0` = Zeitprogramm · `1` = Manuell · `2` = Frostschutz

## Known limitations (as of 2026-12-18)

These points affect the interpretation of the tabulated values. Details are in [analysis.md](analysis.md).

- **`zone_room_setpoint_1`:** the library currently uses `gain=0.01`. Section 3.2.1 of the parameter list requires gain 0.1 for room temperatures. This appears to be a factor of 10 too small; the table shows the current code state and the fix is still pending.
- **`appliance_error_priority`:** `255 = Kein Fehler` is defined as an enum value, but is currently caught by the ENUM8 invalid sentinel and returned as `None`. `error_priority_1` and `current_error_1` also return `None` in the error-free state (raw value 255 and 65535 respectively).
- **`appliance_error`:** `0xFFFF` means “no error” according to its description, but is treated as an invalid UINT16 value and returned as `None`.
- **`service_notification`:** no label is defined for raw value `0` (returned as `unknown(0)`). The enum table only contains 1–4.
- **`appliance_status`, `appliance_sub_status`:** no enum table is implemented for these ENUM8 registers; they return the numeric codes.
- **INT8 (latent):** the decoder handles negative INT8 values incorrectly (e.g. 0xFF → 255 instead of −1). No register currently uses this type.
