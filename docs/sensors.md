# Sensors and registers of the remeha_modbus library

Status: 2026-12-18 · Library version 0.2.1

This overview documents all registers that `remeha_modbus` currently offers through the GTW-08 gateway: measurements, states, counters as well as setpoints and configuration values. The tables are generated from the register definition modules in `remeha_modbus/registers/`. `Name` is the stable technical identifier; `Label` and `Description` are shown in the selected language (`en` or `de`).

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
| Main controller monitoring | `read_main_controller()`, `read_all_sensors()` | 22 | 256–304 |
| Appliance | `read_appliance()`, `read_all_sensors()` | 26 | 384–502 |
| Maintenance | `read_maintenance()`, `read_all_sensors()` | 26 | 512–551 |
| Zones / circuits | `read_zone(1)` … `read_zone(12)` | 16 fields per zone, 12 zones | 640–6783 |

`read_all_sensors()` reads the 81 registers from system discovery, main controller, appliance and maintenance. Device information, board information and zones are not part of `ALL_REGISTERS` and are read through the respective functions.

## Legend

- **Name**: key in the result dictionary. For zones, `zone{n}_<name>` is used (e.g. `zone1_zone_mode`). In the board sub-dictionaries `board_1` … `board_n`, the keys are named `board{n}_<name>` (e.g. `board1_device_type`).
- **Address**: start address of the holding register (decimal). The library reads with Modbus function code 03 and writes with 06 or 16.
- **Type**: `RegisterDefinition.data_type`. Types used in the catalog are `UINT8`, `UINT16`, `UINT32`, `INT16`, `ENUM8` and `VISIBLE_STRING`.
- **Words**: number of 16-bit registers occupied; multi-word values are assembled big-endian (first register = most significant word).
- **Access**: `read` = read-only; `read/write` = writable via `write_register()` (subject to approval by the device).
- **Gain**: multiplier raw value → physical value. The library rounds the result to four decimal places.
- **Unit**: unit of the scaled value; “–” = no unit.

### Return values and special values

- **Invalid measurements** are returned as `None` by `read_register()`. For the types used in the catalog: `UINT8` = `0xFF` (255), `UINT16` = `0xFFFF` (65535), `UINT32` = `0xFFFFFFFF`, `INT16` = `-32768`, `ENUM8` = `0xFF`. Registers can declare additional inactive decoded raw values in `RegisterDefinition.inactive_values`; those return the `INACTIVE` sentinel. `RegisterDefinition.device_not_available_values` return the `DEVICE_NOT_AVAILABLE` sentinel.
- **ENUM8 registers with an enum table** return the stable technical enum name, e.g. `0` → `both`; use `enum_label_for(value, language)` for the localized display label. Unknown raw values return `unknown(<value>)`. ENUM8 registers without a table return the integer.
- **Bitfields** are not automatically split into text; `read_register()` returns the raw value, `decode_bitfield(register, value)` returns the active stable flag names as a comma-separated string. Pass `language=` to get the localized labels. Undefined bits appear as `Bit<n>`; if no bit is set, `decode_bitfield` returns an empty string.
- **Read errors**: group functions store the `NOT_SUPPORTED` sentinel for each affected register; `read_all_sensors()` instead returns `None` on a `ConnectionError`. A Modbus-reported error (e.g. invalid address) is not distinguished from a communication error.
- **Read validation and retries:** a response with a register count other than `register.register_count` is re-read up to `read_attempts` times (default 3, with `read_retry_delay` between attempts); after the last attempt a `ConnectionError` is raised. An ENUM8 value outside its enum table or a bitfield with undefined bits set is likewise re-read, but after the last attempt the last decoded value is returned. Plausible but wrong values cannot be detected from a single response.


### Register-specific inactive values

These decoded raw values (compared before applying gain) mark a reading as inactive and return the `INACTIVE` sentinel for the listed register only:

| Register | Label | Inactive decoded raw values |
|---|---|---|
| `main_controller_backup1_starts` | Backup heater 1 starts (main controller) | `4294967295` |
| `main_controller_backup1_hours` | Backup heater 1 hours (main controller) | `4294967295` |
| `main_controller_backup2_starts` | Backup heater 2 starts (main controller) | `4294967295` |
| `main_controller_backup2_hours` | Backup heater 2 hours (main controller) | `4294967295` |
| `heat_pump_flow_temperature` | Heat pump flow temperature | `-1` |
| `heat_pump_return_temperature` | Heat pump return temperature | `-1` |
| `flow_rate` | Flow rate | `65535` |
| `cooling_energy_consumption` | Cooling energy consumption | `4294967295` |
| `cooling_enabled` | Cooling enabled | `255` |


### Register-specific device-not-available values

These decoded raw values mark a reading as device not available and return the `DEVICE_NOT_AVAILABLE` sentinel for the listed register only:

| Register | Label | Device-not-available decoded raw values |
|---|---|---|
| `appliance_error` | Appliance error | `65534` |
| `current_error_1` | Current error 1 | `65534` |
| `current_error_2` | Current error 2 | `65534` |
| `current_error_3` | Current error 3 | `65534` |
| `current_error_4` | Current error 4 | `65534` |
| `current_error_5` | Current error 5 | `65534` |
| `current_error_6` | Current error 6 | `65534` |
| `current_error_7` | Current error 7 | `65534` |
| `current_error_8` | Current error 8 | `65534` |
| `current_error_9` | Current error 9 | `65534` |
| `current_error_10` | Current error 10 | `65534` |


## GTW-08 device information

Gateway master data. `read_device_info()` returns these fields together with the board sub-dictionaries.

| Name | Label | Address | Type | Words | Access | Gain | Unit | Description |
|---|---|---:|---|---:|---|---:|---|---|
| `manufacturer_code` | Manufacturer code | 1 | `VISIBLE_STRING` | 10 | read | 1 | – | Manufacturer code (VAT code) of the device |
| `device_type_gtw08` | GTW-08 device type | 11 | `UINT16` | 1 | read | 1 | – | Device type of the GTW-08 gateway |

## System discovery

Number and type of detected boards and circuits as well as configuration state. Part of `read_all_sensors()`.

| Name | Label | Address | Type | Words | Access | Gain | Unit | Description |
|---|---|---:|---|---:|---|---:|---|---|
| `number_of_devices` | Number of boards | 128 | `UINT8` | 1 | read | 1 | – | Number of electronic boards present on the device |
| `number_of_zones` | Number of zones | 189 | `UINT8` | 1 | read | 1 | – | Number of zones present on the device |
| `number_of_zones_ch` | Number of heating zones | 191 | `UINT8` | 1 | read | 1 | – | Number of heating zones present on the device |
| `number_of_zones_dhw` | Number of DHW zones | 193 | `UINT8` | 1 | read | 1 | – | Number of domestic hot water zones present on the device |
| `buffer_tank_active` | Buffer tank active | 197 | `UINT8` | 1 | read | 1 | – | Indicates whether a buffer tank is active on the device |
| `cascade_active` | Cascade status | 198 | `ENUM8` | 1 | read | 1 | – | Indicates whether the device is part of a cascade |
| `reset_discovery_table` | Reset discovery table | 200 | `UINT8` | 1 | read/write | 1 | – | Reset the discovery table (write 0x5A to execute; automatically reset to 0) |

**Enumeration values**

`cascade_active`

| Value | Technical name | Label (en) | Label (de) |
|---:|---|---|---|
| 0 | `not_cascaded` | No | Nein |
| 1 | `master` | Cascade master | Kaskadenmaster |
| 2 | `slave` | Cascade slave | Kaskadenslave |


## Board information (board template)

Each detected board occupies six registers. Board *n* starts at `129 + (n - 1) * 6` (n = 1…10). `read_device_info()` stores the values under `board_1` … `board_n`; the keys inside are `board{n}_<name>`.

| Name | Label | Offset | Board 1 address | Type | Words | Access | Gain | Unit | Description |
|---|---|---:|---:|---|---:|---|---:|---|---|
| `board{n}_device_type` | Device type | 0 | 129 | `UINT16` | 1 | read | 1 | – | Device type (CU-EHC, EEC, SCB, ...) |
| `board{n}_software_version` | Software version | 1 | 130 | `UINT16` | 1 | read | 1 | – | Software version |
| `board{n}_config_table_version` | Configuration table version | 2 | 131 | `UINT16` | 1 | read | 1 | – | Configuration table version |
| `board{n}_hardware_version` | Hardware version | 3 | 132 | `UINT16` | 1 | read | 1 | – | Hardware version |
| `board{n}_article_number` | Article number | 4 | 133 | `UINT32` | 2 | read | 1 | – | Article number |

## Main controller monitoring

Setpoints, actual values, status bitfields and counters of the main controller. Part of `read_all_sensors()`.

| Name | Label | Address | Type | Words | Access | Gain | Unit | Description |
|---|---|---:|---|---:|---|---:|---|---|
| `power_setpoint` | Power setpoint | 256 | `UINT8` | 1 | read/write | 1 | % | Power setpoint for the heating request |
| `temperature_setpoint` | Temperature setpoint | 257 | `INT16` | 1 | read/write | 0.01 | °C | Temperature setpoint for the heating request |
| `algorithm_type` | Control algorithm type | 258 | `ENUM8` | 1 | read/write | 1 | – | Type of control algorithm |
| `heat_demand_type` | Heat demand type | 259 | `ENUM8` | 1 | read/write | 1 | – | Type of heating request |
| `main_controller_power_actual` | Actual power (main controller) | 272 | `UINT8` | 1 | read | 1 | % | Actual power (summary of all boilers) |
| `main_controller_flow_temperature` | Flow temperature (main controller) | 273 | `INT16` | 1 | read | 0.01 | °C | Flow temperature of the device |
| `main_controller_return_temperature` | Return temperature (main controller) | 274 | `INT16` | 1 | read | 0.01 | °C | Return temperature of the device |
| `producer_status` | Producer status | 275 | `UINT8` | 1 | read | 1 | – | Producer status bitfield |
| `producer_request` | Producer request | 276 | `UINT8` | 1 | read | 1 | – | Producer request bitfield |
| `appliance_error` | Appliance error | 277 | `UINT16` | 1 | read | 1 | – | Current appliance error (0xFFFF = no error) |
| `appliance_error_priority` | Appliance error priority | 278 | `ENUM8` | 1 | read | 1 | – | Priority of the appliance error |
| `appliance_status_1` | Appliance status 1 | 279 | `UINT16` | 1 | read | 1 | – | Appliance status 1 |
| `appliance_status_2` | Appliance status 2 | 280 | `UINT16` | 1 | read | 1 | – | Appliance status 2 |
| `main_controller_burner_starts` | Burner starts (main controller) | 288 | `UINT32` | 2 | read | 1 | – | Burner start counter |
| `main_controller_burner_hours` | Burner hours (main controller) | 290 | `UINT32` | 2 | read | 1 | h | Burner hours counter |
| `main_controller_service_burning_hours` | Burner hours since last service | 292 | `UINT16` | 1 | read | 2 | h | Burner hours since the last service |
| `main_controller_service_burner_starts` | Service burner starts (main controller) | 293 | `UINT32` | 2 | read | 1 | – | Heat generator starts since the last service |
| `main_controller_backup1_starts` | Backup heater 1 starts (main controller) | 295 | `UINT32` | 2 | read | 1 | – | Number of starts of auxiliary heat generator 1 |
| `main_controller_backup1_hours` | Backup heater 1 hours (main controller) | 297 | `UINT32` | 2 | read | 1 | h | Operating hours of auxiliary heat generator 1 |
| `main_controller_backup2_starts` | Backup heater 2 starts (main controller) | 299 | `UINT32` | 2 | read | 1 | – | Number of starts of auxiliary heat generator 2 |
| `main_controller_backup2_hours` | Backup heater 2 hours (main controller) | 301 | `UINT32` | 2 | read | 1 | h | Operating hours of auxiliary heat generator 2 |
| `appliance_total_operating_hours` | Total operating hours | 303 | `UINT32` | 2 | read | 1 | h | Total operating hours of the appliance |

**Enumeration values**

`algorithm_type`

| Value | Technical name | Label (en) | Label (de) |
|---:|---|---|---|
| 0 | `both` | both | beide |
| 1 | `power` | power | Leistung |
| 2 | `temperature` | temperature | Temperatur |
| 3 | `none` | none | keine |

`heat_demand_type`

| Value | Technical name | Label (en) | Label (de) |
|---:|---|---|---|
| 0 | `none` | none | keine |
| 7 | `heating` | heating | Heizung |
| 8 | `cooling` | cooling | Kühlung |

`appliance_error_priority`

| Value | Technical name | Label (en) | Label (de) |
|---:|---|---|---|
| 0 | `lockout` | Lockout | Verriegelung |
| 3 | `blocking` | Blocking | Sperrung |
| 6 | `warning` | Warning | Warnung |
| 255 | `no_error` | No error | Kein Fehler |


**Bitfields**

`read_register()` returns the raw value as an integer; `decode_bitfield(register, value)` returns the active flag names. Pass `language=` to `decode_bitfield()` to select localized labels.

`producer_status`

| Bit | Technical name | Label (en) | Label (de) |
|---:|---|---|---|
| 0 | `direct_zones_allowed` | Direct zones allowed to run | Ungemischte Kreise freigegeben |
| 1 | `mixing_circuits_allowed` | Mixing circuits allowed to run | Mischerkreise freigegeben |
| 2 | `all_valves_open_pump_running` | All valves open/pump running within safety | Alle Ventile offen/Pumpe läuft innerhalb der Sicherheit |
| 3 | `manual_heat_demand_active` | Manual heat demand active | Manuelle Wärmeanforderung aktiv |
| 4 | `cooling_allowed` | Cooling allowed | Kühlen erlaubt |
| 5 | `dhw_circuits_allowed` | DHW circuits allowed to run | TWW-Kreise freigegeben |
| 6 | `heat_engine_active` | Heat engine active | Brennereinheit aktiv |
| 7 | `padding` | Padding | Padding |

`producer_request`

| Bit | Technical name | Label (en) | Label (de) |
|---:|---|---|---|
| 0 | `frost_protection` | Frost protection | Frostschutz |
| 1 | `frost_protection_pump_only` | Frost protection pump only | Frostschutz nur Pumpe |
| 2 | `chimney_sweep` | Chimney sweep | Schornsteinfeger |
| 3 | `maintenance_request` | Maintenance request | Wartungsanforderung |

`appliance_status_1`

| Bit | Technical name | Label (en) | Label (de) |
|---:|---|---|---|
| 0 | `flame` | Flame | Flamme |
| 1 | `heat_pump` | Heat pump | Wärmepumpe |
| 2 | `electric_backup` | Electric backup | Elektr. Zusatzerzeuger |
| 3 | `electric_backup_2` | Electric backup 2 | Elektr. Zusatzerzeuger 2 |
| 4 | `dhw_electric_backup` | DHW electric backup | TWW Elektr. Zusatzerzeuger |
| 5 | `maintenance_required` | Maintenance required | Wartung erforderlich |
| 6 | `reset_required` | Reset required | Reset erforderlich |
| 7 | `water_pressure_low` | Water pressure low | Wasserdruck gering |

`appliance_status_2`

| Bit | Technical name | Label (en) | Label (de) |
|---:|---|---|---|
| 0 | `pump` | Pump | Pumpe |
| 1 | `three_way_valve_open` | 3-way valve open | 3-Wege-Ventil offen |
| 2 | `three_way_valve` | 3-way valve | 3-Wege-Ventil |
| 3 | `three_way_valve_closed` | 3-way valve closed | 3-Wege-Ventil geschlossen |
| 4 | `dhw_active` | DHW active | TWW aktiv |
| 5 | `ch_active` | CH active | Heizung aktiv |
| 6 | `cooling_active` | Cooling active | Kühlung aktiv |


## Appliance

Temperatures, pressure, flow, power, status, counters and enable flags of the appliance. Part of `read_all_sensors()`.

| Name | Label | Address | Type | Words | Access | Gain | Unit | Description |
|---|---|---:|---|---:|---|---:|---|---|
| `outside_temperature` | Outside temperature | 384 | `INT16` | 1 | read | 0.01 | °C | Outside temperature measurement |
| `season_mode` | Season mode | 385 | `ENUM8` | 1 | read | 1 | – | Season-dependent mode |
| `summer_winter_threshold` | Summer/winter threshold | 386 | `UINT16` | 1 | read/write | 0.01 | °C | Outside temperature: upper limit for heating (30.5 = disabled) |
| `frost_min_outside_temp` | Frost protection outside temperature | 388 | `INT16` | 1 | read/write | 0.01 | °C | Outside temperature for frost protection activation |
| `force_summer_mode` | Force summer mode | 389 | `ENUM8` | 1 | read/write | 1 | – | Force summer mode |
| `appliance_flow_temperature` | Flow temperature (appliance) | 400 | `INT16` | 1 | read | 0.01 | °C | Flow temperature of the appliance |
| `appliance_return_temperature` | Return temperature (appliance) | 401 | `INT16` | 1 | read | 0.01 | °C | Return temperature of the appliance |
| `flue_gas_temperature` | Flue gas temperature | 402 | `INT16` | 1 | read | 0.01 | °C | Flue gas temperature |
| `heat_pump_flow_temperature` | Heat pump flow temperature | 403 | `INT16` | 1 | read | 0.01 | °C | Flow temperature of the heat pump |
| `heat_pump_return_temperature` | Heat pump return temperature | 404 | `INT16` | 1 | read | 0.01 | °C | Return temperature of the heat pump |
| `internal_setpoint` | Internal setpoint | 405 | `UINT16` | 1 | read | 0.01 | °C | Internal setpoint for domestic hot water preparation |
| `ch_setpoint` | Heating setpoint | 406 | `UINT16` | 1 | read | 0.01 | °C | Heating setpoint of the system |
| `water_pressure` | Water pressure | 409 | `UINT8` | 1 | read | 0.1 | bar | Current water pressure |
| `flow_rate` | Flow rate | 410 | `UINT16` | 1 | read | 0.01 | l/min | Flow rate |
| `appliance_status` | Appliance status | 411 | `ENUM8` | 1 | read | 1 | – | Appliance status |
| `appliance_sub_status` | Appliance sub-status | 412 | `ENUM8` | 1 | read | 1 | – | Appliance sub-status |
| `appliance_power_actual` | Actual power (appliance) | 413 | `UINT16` | 1 | read | 1 | % | Actually generated relative power |
| `ionisation_current` | Ionisation current | 415 | `UINT8` | 1 | read | 0.1 | µA | Measured flame (ionisation) current |
| `appliance_burner_starts` | Burner starts (appliance) | 419 | `UINT32` | 2 | read | 1 | – | Burner start counter |
| `appliance_burner_hours` | Burner hours (appliance) | 421 | `UINT32` | 2 | read | 1 | h | Burner hours counter |
| `ch_energy_consumption` | Heating energy consumption | 433 | `UINT32` | 2 | read | 1 | kWh | Total energy consumption for heating |
| `dhw_energy_consumption` | DHW energy consumption | 435 | `UINT32` | 2 | read | 1 | kWh | Total energy consumption for domestic hot water preparation |
| `cooling_energy_consumption` | Cooling energy consumption | 437 | `UINT32` | 2 | read | 1 | kWh | Total energy consumption for cooling |
| `ch_enabled` | Heating enabled | 500 | `ENUM8` | 1 | read/write | 1 | – | Heating enabled |
| `dhw_enabled` | DHW enabled | 501 | `ENUM8` | 1 | read/write | 1 | – | Domestic hot water preparation enabled |
| `cooling_enabled` | Cooling enabled | 502 | `ENUM8` | 1 | read/write | 1 | – | Cooling enabled |

**Enumeration values**

`season_mode`

| Value | Technical name | Label (en) | Label (de) |
|---:|---|---|---|
| 0 | `winter` | Winter | Winter |
| 1 | `winter_frost_protection` | Winter frost protection | Winter Frostschutz |
| 2 | `summer_neutral_range` | Summer neutral range | Sommer Neutralbereich |
| 3 | `summer` | Summer | Sommer |

`force_summer_mode`

| Value | Technical name | Label (en) | Label (de) |
|---:|---|---|---|
| 0 | `off` | Off | Aus |
| 1 | `on` | On | Ein |

`appliance_status`

| Value | Technical name | Label (en) | Label (de) |
|---:|---|---|---|
| 0 | `standby` | Standby | Standby |
| 1 | `heat_demand` | Heat Demand | Wärmeanforderung |
| 2 | `generator_start` | Generator start | Erzeugerstart |
| 3 | `generator_ch` | Generator CH | Erzeuger HZG |
| 4 | `generator_dhw` | Generator DHW | Erzeuger TWW |
| 5 | `generator_stop` | Generator stop | Erzeugerstopp |
| 6 | `pump_post_run` | Pump Post Run | Nachlauf Pumpe |
| 7 | `cooling_active` | Cooling Active | Kühlbetrieb |
| 8 | `controlled_stop` | Controlled Stop | Regelabschaltung |
| 9 | `blocking_mode` | Blocking Mode | Startverhinderung |
| 10 | `locking_mode` | Locking Mode | Verriegelungsmodus |
| 11 | `load_test_min` | Load test min | Lasttest min. |
| 12 | `load_test_ch_max` | Load test CH max | Lasttest HZG max. |
| 13 | `load_test_dhw_max` | Load test DHW max | Lasttest TWW max. |
| 15 | `manual_heat_demand` | Manual Heat Demand | Manuelle Wärmeanf. |
| 16 | `frost_protection` | Frost Protection | Kesselfrostschutz |
| 17 | `deaeration` | Deaeration | Entlüftung |
| 18 | `control_unit_cooling` | Control unit Cooling | Regelungseinh.Kühlen |
| 19 | `reset_in_progress` | Reset In Progress | Zurücksetzen läuft |
| 20 | `auto_filling` | Auto Filling | Autom. Befüllung |
| 21 | `halted` | Halted | Angehalten |
| 22 | `forced_calibration` | Forced calibration | Kalibrierung |
| 23 | `factory_test` | Factory test | Werkstest |
| 24 | `hydronic_balancing` | Hydronic balancing | Hydr. Abgleich |
| 200 | `device_mode` | Device Mode | Gerätemodus |
| 254 | `unknown` | Unknown | Unbekannt |

`appliance_sub_status`

| Value | Technical name | Label (en) | Label (de) |
|---:|---|---|---|
| 0 | `standby` | Standby | Standby |
| 1 | `anti_cycling` | AntiCycling | Pausenzeit |
| 2 | `close_hydraulic_valve` | CloseHydraulicValve | Schließe Hydr.Ventil |
| 3 | `close_pump` | ClosePump | Stop Pumpe |
| 4 | `waiting_for_start_cond` | WaitingForStartCond. | Warte auf Startfreig |
| 10 | `close_ext_gas_valve` | CloseExtGasValve | Ext.Gasvent.schließ |
| 11 | `start_to_glue_gas_valve` | StartToGlueGasValve | Start Brenner |
| 12 | `close_flue_gas_valve` | CloseFlueGasValve | Schließe Abgasvent. |
| 13 | `fan_to_prepurge` | FanToPrePurge | Vorbelüftung |
| 14 | `wait_for_release_signal` | WaitForReleaseSignal | Wartet Freigabesig. |
| 15 | `burner_on_command_to_su` | BurnerOnCommandToSu | BrennerEinBefehlAnSE |
| 16 | `vps_test` | VpsTest | VPS-Prüfung |
| 17 | `pre_ignition` | PreIgnition | Vorzündung |
| 18 | `ignition` | Ignition | Zündung |
| 19 | `flame_check` | FlameCheck | Sicherheitszeit |
| 20 | `interpurge` | Interpurge | Zwischenbelüftung |
| 21 | `generator_starting` | Generator starting | Erzeuger startet |
| 30 | `normal_int_setpoint` | Normal Int.Setpoint | Interner Sollwert |
| 31 | `limited_int_setpoint` | Limited Int.Setpoint | Begr. int. Sollwert |
| 32 | `normal_power_control` | NormalPowerControl | Leistungsgeregelt |
| 33 | `grad_level_1_power_ctrl` | GradLevel1PowerCtrl | GradStufe1Leist.-Reg |
| 34 | `grad_level_2_power_ctrl` | GradLevel2PowerCtrl | GradStufe2Leist.-Reg |
| 35 | `grad_level_3_power_ctrl` | GradLevel3PowerCtrl | GradStufe3Leist.-Reg |
| 36 | `protect_flame_pwr_ctrl` | ProtectFlamePwrCtrl | Flammsch.Leist.-Reg |
| 37 | `stabilization_time` | StabilizationTime | Stabilisierungszeit |
| 38 | `cold_start` | ColdStart | Kaltstart |
| 39 | `ch_resume` | ChResume | Heizung fortsetzen |
| 40 | `su_remove_burner` | SuRemoveBurner | Stop Brenner |
| 41 | `fan_to_postpurge` | FanToPostPurge | Gebläsenachlauf |
| 42 | `open_ext_flue_gas_valve` | OpenExtFlueGasValve | Ext.Abgasvent.öffnen |
| 43 | `stop_fan_to_flue_gv_rpm` | StopFanToFlueGVRpm | Stop Brenner |
| 44 | `stop_fan` | StopFan | Stop Gebläse |
| 45 | `limited_pwr_on_tflue_gas` | LimitedPwrOnTflueGas | Leist.begr.Abgastemp |
| 46 | `auto_filling_install` | AutoFillingInstall. | AutoBefüll.Install. |
| 47 | `auto_filling_top_up` | AutoFillingTopUp | Auto-Nachbefüllung |
| 48 | `reduced_set_point` | Reduced Set Point | Reduzierter Sollwert |
| 49 | `offset_adaption` | Offset adaption | Anpass. Verschiebung |
| 60 | `pump_post_running` | PumpPostRunning | Pumpennachlauf |
| 61 | `open_pump` | OpenPump | Start Pumpe |
| 62 | `open_hydraulic_valve` | OpenHydraulicValve | Hydr-Ventil öffnen |
| 63 | `start_anticycle_time` | Start anticycle time | Pausenzeit starten |
| 65 | `compressor_relieved` | Compressor relieved | Verdichter entlastet |
| 66 | `hp_tmax_backup_on` | HP Tmax backup on | WP Tmax Zusatz ein |
| 67 | `outdoor_limit_hp_off` | Outdoor limit HP off | Grenze AußenT WP aus |
| 68 | `hp_stop_by_hybrid` | HP stop by hybrid | WPStopp durch Hybrid |
| 69 | `defrost_with_hp` | Defrost with HP | Abtauen mit WP |
| 70 | `defrost_with_backup` | Defrost with backup | Abtauen mit ZusErz. |
| 71 | `defrost_hp_backup` | Defrost HP backup | Abtauen WP ZusErz. |
| 72 | `source_pump_backup` | Source pump backup | Quellenpumpe ZusErz. |
| 73 | `hp_flow_over_tmax` | HP flow over Tmax | WP Vorlauf über Tmax |
| 74 | `source_pump_post_run` | Source pump post run | Nachlauf QuellPumpe |
| 75 | `hp_off_high_humidity` | HP off high humidity | WP aus hohe Feuchte |
| 76 | `hp_off_water_flow` | HP off water flow | WP aus Durchfluss |
| 78 | `humidity_setpoint` | Humidity setpoint | Sollwert Luftfeuchte |
| 79 | `generators_relieved` | Generators relieved | Erzeuger entlastet |
| 80 | `hp_relieved_cooling` | HP relieved cooling | WP entlastet Kühlung |
| 81 | `hp_stop_outdoor_temp` | HP stop outdoor temp | WP Stopp Außentemp. |
| 82 | `hp_off_flow_tmax` | HP off flow Tmax | WP aus Vorlauf Tmax |
| 83 | `deair_pump_valve_ch` | Deair pump valve CH | Entl. Pump Vent. HZG |
| 84 | `deair_pump_valve_dhw` | Deair pump valve DHW | Entl. Pump Vent. TWW |
| 85 | `deair_valve_ch` | Deair valve CH | Entlüft. Ventil HZG |
| 86 | `deair_valve_dhw` | Deair valve DHW | Entlüft. Ventil TWW |
| 88 | `bl_backup_off` | BL backup off | BL Zusatzerz. aus |
| 89 | `bl_hp_off` | BL HP off | BL WP aus |
| 90 | `bl_hp_backup_off` | BL HP backup off | BL WP Zusatzerz. aus |
| 91 | `low_tariff` | Low tariff | Niedertarif |
| 92 | `pv_with_hp` | PV with HP | PV mit WP |
| 93 | `pv_hp_and_backup` | PV HP and backup | PV WP und Zusatzerz. |
| 94 | `smart_grid` | Smart Grid (SG) | Smart Grid (SG) |
| 95 | `waiting_for_waterpress` | WaitingForWaterpress | Warte a. Wasserdruck |
| 96 | `no_producer_available` | NoProducerAvailable | KeinErzeuger verfügb |
| 97 | `increased_min_power` | Increased min power | Min. Leistung erhöht |
| 98 | `decreased_max_power` | Decreased max power | Max.Leist.verringert |
| 102 | `free_cool_pump_off` | Free cool pump off | Fr.Kühlung Pumpe aus |
| 103 | `free_cool_pump_on` | Free cool pump on | Fr.Kühlung Pumpe ein |
| 104 | `source_pump_pre_run` | Source pump pre run | Vorlauf QuellPumpe |
| 105 | `calibration` | Calibration | Kalibrierung |
| 106 | `blocking_active` | Blocking active | Sperrung aktiv |
| 107 | `warm_up` | Warm up | Aufwärmen |
| 108 | `defrost_curative` | Defrost curative | Kurative Abtauung |
| 109 | `defrost_preventive` | Defrost preventive | Präventive Abtauung |
| 200 | `initialising_done` | Initialising Done | Initialisierung erl. |
| 201 | `initialising_csu` | Initialising Csu | Initialisierung CSU |
| 202 | `init_identifiers` | Init identifiers | Init. Identifikat. |
| 203 | `init_bl_parameter` | Init.BL.Parameter | Init.Sperr-Parameter |
| 204 | `init_safety_unit` | Init safety unit | Init. Sicherh.einr. |
| 205 | `init_blocking` | Init blocking | Init. Sperrung |
| 254 | `state_unknown` | StateUnknown | Status unbekannt |
| 255 | `su_out_of_resets_wait_1hr` | SuOutOfResetsWait1Hr | SuAuss.Rücks.Wart1h |

`ch_enabled`

| Value | Technical name | Label (en) | Label (de) |
|---:|---|---|---|
| 0 | `off` | Off | Aus |
| 1 | `on` | On | Ein |

`dhw_enabled`

| Value | Technical name | Label (en) | Label (de) |
|---:|---|---|---|
| 0 | `off` | Off | Aus |
| 1 | `on` | On | Ein |

`cooling_enabled`

| Value | Technical name | Label (en) | Label (de) |
|---:|---|---|---|
| 0 | `off` | Off | Aus |
| 1 | `active_cooling` | Active cooling on | Aktive Kühlung |
| 2 | `free_cooling` | Free cooling on | Freie Kühlung |


## Maintenance

Maintenance status, service counters and the first error instance. Part of `read_all_sensors()`.

| Name | Label | Address | Type | Words | Access | Gain | Unit | Description |
|---|---|---:|---|---:|---|---:|---|---|
| `service_required` | Service required | 512 | `ENUM8` | 1 | read | 1 | – | Maintenance required |
| `service_notification` | Service notification | 513 | `ENUM8` | 1 | read | 1 | – | Current or upcoming maintenance notification |
| `maintenance_service_burning_hours` | Service burning hours | 514 | `UINT16` | 1 | read | 2 | h | Burner hours since the last service |
| `service_operating_hours` | Service operating hours | 515 | `UINT16` | 1 | read | 2 | h | Operating hours since the last service |
| `service_burner_starts` | Service burner starts | 516 | `UINT32` | 2 | read | 1 | – | Number of heat generator starts since the last service |
| `appliance_on_error` | Appliance error present | 531 | `ENUM8` | 1 | read | 1 | – | Indicates whether an appliance error is present |
| `current_error_1` | Current error 1 | 532 | `UINT16` | 1 | read | 1 | – | Error code of instance 1 |
| `error_priority_1` | Error priority 1 | 533 | `ENUM8` | 1 | read | 1 | – | Error priority of instance 1 |
| `current_error_2` | Current error 2 | 534 | `UINT16` | 1 | read | 1 | – | Error code of instance 2 |
| `error_priority_2` | Error priority 2 | 535 | `ENUM8` | 1 | read | 1 | – | Error priority of instance 2 |
| `current_error_3` | Current error 3 | 536 | `UINT16` | 1 | read | 1 | – | Error code of instance 3 |
| `error_priority_3` | Error priority 3 | 537 | `ENUM8` | 1 | read | 1 | – | Error priority of instance 3 |
| `current_error_4` | Current error 4 | 538 | `UINT16` | 1 | read | 1 | – | Error code of instance 4 |
| `error_priority_4` | Error priority 4 | 539 | `ENUM8` | 1 | read | 1 | – | Error priority of instance 4 |
| `current_error_5` | Current error 5 | 540 | `UINT16` | 1 | read | 1 | – | Error code of instance 5 |
| `error_priority_5` | Error priority 5 | 541 | `ENUM8` | 1 | read | 1 | – | Error priority of instance 5 |
| `current_error_6` | Current error 6 | 542 | `UINT16` | 1 | read | 1 | – | Error code of instance 6 |
| `error_priority_6` | Error priority 6 | 543 | `ENUM8` | 1 | read | 1 | – | Error priority of instance 6 |
| `current_error_7` | Current error 7 | 544 | `UINT16` | 1 | read | 1 | – | Error code of instance 7 |
| `error_priority_7` | Error priority 7 | 545 | `ENUM8` | 1 | read | 1 | – | Error priority of instance 7 |
| `current_error_8` | Current error 8 | 546 | `UINT16` | 1 | read | 1 | – | Error code of instance 8 |
| `error_priority_8` | Error priority 8 | 547 | `ENUM8` | 1 | read | 1 | – | Error priority of instance 8 |
| `current_error_9` | Current error 9 | 548 | `UINT16` | 1 | read | 1 | – | Error code of instance 9 |
| `error_priority_9` | Error priority 9 | 549 | `ENUM8` | 1 | read | 1 | – | Error priority of instance 9 |
| `current_error_10` | Current error 10 | 550 | `UINT16` | 1 | read | 1 | – | Error code of instance 10 |
| `error_priority_10` | Error priority 10 | 551 | `ENUM8` | 1 | read | 1 | – | Error priority of instance 10 |

**Enumeration values**

`service_required`

| Value | Technical name | Label (en) | Label (de) |
|---:|---|---|---|
| 0 | `not_required` | No | Nein |
| 1 | `required` | Yes | Ja |

`service_notification`

| Value | Technical name | Label (en) | Label (de) |
|---:|---|---|---|
| 0 | `none` | No notification | Keine Meldung |
| 1 | `a` | A | A |
| 2 | `b` | B | B |
| 3 | `c` | C | C |
| 4 | `custom` | Custom | Benutzerdefiniert |
| 5 | `d` | D | D |

`appliance_on_error`

| Value | Technical name | Label (en) | Label (de) |
|---:|---|---|---|
| 0 | `no_error` | No | Nein |
| 1 | `error_present` | Yes | Ja |

`error_priority_1`

| Value | Technical name | Label (en) | Label (de) |
|---:|---|---|---|
| 0 | `lockout` | Lockout | Verriegelung |
| 3 | `blocking` | Blocking | Sperrung |
| 6 | `warning` | Warning | Warnung |
| 255 | `no_error` | No error | Kein Fehler |

`error_priority_2`

| Value | Technical name | Label (en) | Label (de) |
|---:|---|---|---|
| 0 | `lockout` | Lockout | Verriegelung |
| 3 | `blocking` | Blocking | Sperrung |
| 6 | `warning` | Warning | Warnung |
| 255 | `no_error` | No error | Kein Fehler |

`error_priority_3`

| Value | Technical name | Label (en) | Label (de) |
|---:|---|---|---|
| 0 | `lockout` | Lockout | Verriegelung |
| 3 | `blocking` | Blocking | Sperrung |
| 6 | `warning` | Warning | Warnung |
| 255 | `no_error` | No error | Kein Fehler |

`error_priority_4`

| Value | Technical name | Label (en) | Label (de) |
|---:|---|---|---|
| 0 | `lockout` | Lockout | Verriegelung |
| 3 | `blocking` | Blocking | Sperrung |
| 6 | `warning` | Warning | Warnung |
| 255 | `no_error` | No error | Kein Fehler |

`error_priority_5`

| Value | Technical name | Label (en) | Label (de) |
|---:|---|---|---|
| 0 | `lockout` | Lockout | Verriegelung |
| 3 | `blocking` | Blocking | Sperrung |
| 6 | `warning` | Warning | Warnung |
| 255 | `no_error` | No error | Kein Fehler |

`error_priority_6`

| Value | Technical name | Label (en) | Label (de) |
|---:|---|---|---|
| 0 | `lockout` | Lockout | Verriegelung |
| 3 | `blocking` | Blocking | Sperrung |
| 6 | `warning` | Warning | Warnung |
| 255 | `no_error` | No error | Kein Fehler |

`error_priority_7`

| Value | Technical name | Label (en) | Label (de) |
|---:|---|---|---|
| 0 | `lockout` | Lockout | Verriegelung |
| 3 | `blocking` | Blocking | Sperrung |
| 6 | `warning` | Warning | Warnung |
| 255 | `no_error` | No error | Kein Fehler |

`error_priority_8`

| Value | Technical name | Label (en) | Label (de) |
|---:|---|---|---|
| 0 | `lockout` | Lockout | Verriegelung |
| 3 | `blocking` | Blocking | Sperrung |
| 6 | `warning` | Warning | Warnung |
| 255 | `no_error` | No error | Kein Fehler |

`error_priority_9`

| Value | Technical name | Label (en) | Label (de) |
|---:|---|---|---|
| 0 | `lockout` | Lockout | Verriegelung |
| 3 | `blocking` | Blocking | Sperrung |
| 6 | `warning` | Warning | Warnung |
| 255 | `no_error` | No error | Kein Fehler |

`error_priority_10`

| Value | Technical name | Label (en) | Label (de) |
|---:|---|---|---|
| 0 | `lockout` | Lockout | Verriegelung |
| 3 | `blocking` | Blocking | Sperrung |
| 6 | `warning` | Warning | Warnung |
| 255 | `no_error` | No error | Kein Fehler |


## Zones / circuits (chapter 9)

The GTW-08 supports up to 12 circuits with an identical register layout. Each zone occupies 512 registers; zone *n* starts at `640 + (n - 1) * 512`. `read_zone(n)` returns the fields with the prefix `zone{n}_`. The table shows the template; the column “Zone 1 address” applies to `read_zone(1)`. The address for zone *n* is `640 + (n - 1) * 512 + offset`.

| Name | Label | Offset | Zone 1 address | Type | Words | Access | Gain | Unit | Description |
|---|---|---:|---:|---|---:|---|---:|---|---|
| `zone{n}_zone_type` | Zone type | 0 | 640 | `ENUM8` | 1 | read | 1 | – | Type of zone |
| `zone{n}_zone_function` | Zone function | 1 | 641 | `ENUM8` | 1 | read | 1 | – | Function of the zone |
| `zone{n}_zone_flow_setpoint` | Flow setpoint | 8 | 648 | `UINT16` | 1 | read/write | 0.01 | °C | Temperature setpoint for the zone |
| `zone{n}_zone_mode` | Zone mode | 9 | 649 | `ENUM8` | 1 | read/write | 1 | – | Mode of the zone |
| `zone{n}_zone_room_setpoint_1` | Room temperature setpoint 1 | 10 | 650 | `UINT16` | 1 | read/write | 0.1 | °C | Room temperature setpoint for user activity 1 |
| `zone{n}_zone_dhw_comfort_setpoint` | DHW comfort setpoint | 25 | 665 | `UINT16` | 1 | read/write | 0.01 | °C | Domestic hot water comfort temperature |
| `zone{n}_zone_dhw_reduced_setpoint` | DHW reduced setpoint | 26 | 666 | `UINT16` | 1 | read/write | 0.01 | °C | Reduced domestic hot water temperature |
| `zone{n}_flow_temperature` | Flow temperature | 460 | 1100 | `INT16` | 1 | read | 0.01 | °C | Measured flow temperature of the zone |
| `zone{n}_current_flow_setpoint` | Current flow setpoint | 461 | 1101 | `UINT16` | 1 | read | 0.01 | °C | Current flow temperature setpoint of the zone |
| `zone{n}_heating_demand` | Heating demand | 466 | 1106 | `ENUM8` | 1 | read | 1 | – | On/off heating demand for the zone |
| `zone{n}_current_activity` | Current activity | 467 | 1107 | `ENUM8` | 1 | read | 1 | – | Current activity of the zone |
| `zone{n}_current_operating_mode` | Current operating mode | 468 | 1108 | `ENUM8` | 1 | read | 1 | – | Current operating mode of the zone |
| `zone{n}_current_heating_mode` | Current heating mode | 469 | 1109 | `ENUM8` | 1 | read | 1 | – | Current operating mode of the zone |
| `zone{n}_pump_running` | Pump running | 470 | 1110 | `ENUM8` | 1 | read | 1 | – | Status of the pump of the zone |
| `zone{n}_pump_run_hours` | Pump run hours | 475 | 1115 | `UINT32` | 2 | read | 1 | h | Number of pump operating hours of the zone |
| `zone{n}_pump_starts` | Pump starts | 477 | 1117 | `UINT32` | 2 | read | 1 | – | Number of times the pump of the zone has started |

**Enumeration values**

`zone{n}_zone_type`

| Value | Technical name | Label (en) | Label (de) |
|---:|---|---|---|
| 0 | `not_present` | not present | nicht vorhanden |
| 1 | `heating_only` | heating only | nur HZG |
| 2 | `heating_cooling` | heating + cooling | HZG + Kühlung |
| 3 | `dhw` | DHW | TWW |
| 4 | `process_heat` | process heat | Prozesswärme |
| 5 | `swimming_pool` | swimming pool | Schwimmbad |
| 254 | `other` | other | Sonstige |

`zone{n}_zone_function`

| Value | Technical name | Label (en) | Label (de) |
|---:|---|---|---|
| 0 | `disabled` | disabled | deaktiviert |
| 1 | `unmixed` | unmixed | ungemischt |
| 2 | `mixing_circuit` | mixing circuit | Mischerkreis |
| 3 | `swimming_pool` | swimming pool | Schwimmbad |
| 4 | `high_temperature` | high temperature | Hochtemperatur |
| 5 | `fan_coil_unit` | fan coil unit | Gebläsekonvektor |
| 6 | `dhw_tank` | DHW tank | TWW-Speicher |
| 7 | `electric_dhw_tank` | electric DHW tank | Elektr. TWW-Speicher |
| 8 | `time_program` | time program | Zeitprogramm |
| 9 | `process_heat` | process heat | Prozesswärme |
| 10 | `dhw_stratification` | DHW stratification | TWW Schichten |
| 11 | `dhw_bic` | DHW BIC | TWW BIC |
| 12 | `commercial_dhw_tank` | commercial DHW tank | Gewerbl. WW-Speicher |
| 254 | `dhw_primary` | DHW primary | TWW primär |

`zone{n}_zone_mode`

| Value | Technical name | Label (en) | Label (de) |
|---:|---|---|---|
| 0 | `scheduling` | Scheduling | Zeitprogramm |
| 1 | `manual` | Manual | Manuell |
| 2 | `off` | Off | Aus |

`zone{n}_heating_demand`

| Value | Technical name | Label (en) | Label (de) |
|---:|---|---|---|
| 0 | `off` | Off | Aus |
| 1 | `on` | On | Ein |

`zone{n}_current_activity`

| Value | Technical name | Label (en) | Label (de) |
|---:|---|---|---|
| 0 | `off` | Off | Aus |
| 1 | `eco` | Eco | Eco |
| 2 | `comfort` | Comfort | Komfort |
| 3 | `anti_legionella` | Anti legionella | Anti-Legionellen |

`zone{n}_current_operating_mode`

| Value | Technical name | Label (en) | Label (de) |
|---:|---|---|---|
| 0 | `scheduling` | Scheduling | Zeitprogramm |
| 1 | `manual` | Manual | Manuell |
| 2 | `off` | Off | Aus |
| 3 | `temporary` | Temporary | Temporär |

`zone{n}_current_heating_mode`

| Value | Technical name | Label (en) | Label (de) |
|---:|---|---|---|
| 0 | `standby` | Standby | Standby |
| 1 | `heating` | Heating | Heizung |
| 2 | `cooling` | Cooling | Kühlen |

`zone{n}_pump_running`

| Value | Technical name | Label (en) | Label (de) |
|---:|---|---|---|
| 0 | `not_running` | No | Nein |
| 1 | `running` | Yes | Ja |


## Known limitations (as of 2026-12-18)

These points affect the interpretation of the tabulated values. Details are in [analysis.md](analysis.md).

- **`appliance_error` / `current_error_1`–`current_error_10`:** raw value `0xFFFF` is the documented invalid UINT16 sentinel and is returned as `None`; for these error-code registers it means “no error code”. Raw value `0xFFFE` (“device not available”) returns `DEVICE_NOT_AVAILABLE`; all other values are device-specific error codes.
- **`error_priority_1`–`error_priority_10`:** raw value `255` is mapped to `no_error` (en: “No error”, de: “Kein Fehler”). The original 2019 parameter list documents this value explicitly; the 2023 manual's error-priority table lists only 0, 3 and 6.
- **`main_controller_backup1_*` / `main_controller_backup2_*`:** these four counters come only from the 2019 parameter list and are not yet confirmed on a system with an installed backup heater. The gas-only live installation returns `0xFFFFFFFF`, handled as `INACTIVE`. Community feedback from an installation with an active auxiliary heater is requested.
- **INT8 (latent):** the decoder handles negative INT8 values incorrectly (e.g. 0xFF → 255 instead of −1). No register currently uses this type.
