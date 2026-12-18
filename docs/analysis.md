# remeha_modbus analysis

**Status:** 2026-12-18 · **Project version:** 0.2.1 · **Baseline:** `main` @ `ee88dc2`

> **Note:** The register catalog has since been split into the package `remeha_modbus/registers/` (shared models and accessors plus one data module per chapter). The public import path `remeha_modbus.registers` is unchanged. Line references to `registers.py` below describe the state at the time of the original analysis.
>
> **Transport update:** Library 0.4.0 replaced the direct `pymodbus` transport with `modbus-connection` (pymodbus backend by default, optional caller-owned `ModbusUnit`). Dependency details below describe the earlier analysis baseline.

## 1. Summary

The library is a small, readable async wrapper around `pymodbus`: register catalog, value decoding, client and device identification. The existing tests pass (25 passed), but they cover only the happy paths of part of the API (61 % line coverage).

Main points:

- The declared `pymodbus` lower bound (`>=3.6`) does not match the `device_id` parameter used in the code; that parameter only exists since PyModbus 3.10. With 3.6–3.9, read/write calls fail. **Fixed:** requirement raised to `pymodbus>=3.16.3,<4`.
- Negative values for single-register fields (e.g. `temperature_setpoint`) cannot be written with `write_register`: `pymodbus` receives a negative integer and fails during encoding.
- `appliance_error_priority = 255` ("Kein Fehler") is defined as an enum value, but is caught earlier as an invalid value and returns `None`.
- INT8 decoding lost the sign. No INT8 register currently exists, so the bug was latent. **Fixed:** the low byte is masked before sign extension.
- The catalog covers only about one fifth of the word addresses documented in the parameter list. Whole chapters (cascade, buffer tank) and nearly all zone registers are missing; the README claim "Full register definitions" is not accurate.
- Error handling mixes communication errors, unsupported registers and invalid measurements; the semantics of `NOT_SUPPORTED` and `None` are inconsistent.
- Some scalings deviate from the rules in the parameter list or conflict with them and should be verified on the real heating system.

## 2. Current state

### 2.1 Modules

| File | Purpose |
|---|---|
| `remeha_modbus/registers.py` | Data model (`DataType`, `AccessMode`, `RegisterDefinition`), register catalog, `decode_bitfield`, `INVALID_VALUES`, generator functions for board and zone registers |
| `remeha_modbus/client.py` | `RemehaModbusClient` based on `AsyncModbusTcpClient`: read, write, decode, scale, read groups |
| `remeha_modbus/device_map.py` | Best-effort model hints from a complete board fingerprint (currently one entry: Remeha Quinta Ace 65 S-Control; model taken from the installation invoice) |
| `remeha_modbus/__init__.py` | Public exports: `RemehaModbusClient`, `NOT_SUPPORTED`, `RegisterDefinition`, `DataType`, `decode_bitfield` |
| `scripts/test_connection.py` | Manual test script against a gateway (hard-coded addresses) |
| `tests/test_remeha_modbus.py` | 25 mocked unit tests |
| `docs/` | GTW-08 parameter list (Markdown + PDF), bitfield concept, `TODO.md`, sensor and analysis docs |

Catalog scope:

- `ALL_REGISTERS`: 56 registers = 7 System Discovery, 16 Main Controller, 26 Appliance, 7 Maintenance.
- Additionally 2 device-info registers, one board template (5 fields, up to 10 boards) and one zone template (7 fields, up to 12 zones).
- 4 bitfield registers: `producer_status`, `producer_request`, `appliance_status_1`, `appliance_status_2`.
- Data types used: `UINT8`, `UINT16`, `UINT32`, `INT16`, `ENUM8`, `VISIBLE_STRING`. `INT8`, `INT32`, `BOOL8` and `OCTET_STRING` are defined but not assigned to any register.

### 2.2 Data flow in `read_register`

`client.py:64-96` runs the following steps in order:

1. `read_holding_registers(address=..., count=register.register_count, device_id=...)`
2. `_decode_registers`: big-endian assembly (first register = most significant), sign handling for INT16/INT32, for UINT8/ENUM8/BOOL8 only the least significant byte. `VISIBLE_STRING` is read as ASCII with `errors="replace"` and stripped of trailing null bytes/spaces.
3. Comparison against `INVALID_VALUES` **on the raw value**, before scaling.
4. Scaling with `gain`, rounded to 4 decimal places.
5. Enum resolution if `enum_values` are set; otherwise the numeric value is returned.

Modbus errors (`ModbusException` or `result.isError()`) are raised as `ConnectionError`. The group functions `read_appliance`, `read_main_controller`, `read_maintenance`, `read_system_discovery`, `read_zone` call `_read_register_group` and turn every `ConnectionError` into `NOT_SUPPORTED`. `read_all_sensors` does the same but stores `None`. In both cases one single Modbus request is sent per register (no batching).

### 2.3 Tests and tooling

Run with Python 3.14.11 and `pymodbus` 3.16.3 (pytest 9.2.0, pytest-asyncio 1.5.0):

```
.venv\Scripts\python.exe -m pytest tests -q --cov=remeha_modbus --cov-report=term-missing
25 passed
```

| Module | Statements | not executed | Coverage |
|---|---:|---:|---:|
| `remeha_modbus/__init__.py` | 3 | 0 | 100 % |
| `remeha_modbus/client.py` | 121 | 57 | 53 % |
| `remeha_modbus/device_map.py` | 13 | 13 | 0 % |
| `remeha_modbus/registers.py` | 63 | 8 | 87 % |
| **Total** | **200** | **78** | **61 %** |

Not covered in particular:

- `connect`, `disconnect`, `connected`, all Modbus error paths;
- all group functions (`read_appliance`, `read_main_controller`, `read_maintenance`, `read_system_discovery`, `read_zone`, `read_all_sensors`);
- `read_device_info` including the board loop and `get_board_registers`;
- `_encode_value` and the multi-register write path;
- decoding of `VISIBLE_STRING`, negative `INT32`, `INT8`/`BOOL8`;
- the whole `device_map.py`.

There is no CI configuration, no linter/type checker and no lock file. `pytest-asyncio` reports the missing `asyncio_default_fixture_loop_scope` setting.

### 2.4 Comparison with the parameter list

Word addresses from the Markdown parameter tables (reserved ranges excluded) were compared with the addresses in the library. Multi-word values count for every address they occupy; for chapter 9 the zone template was compared with zone 1. The numbers are therefore an approximation, not a count of logical parameters.

| Chapter | documented addresses | covered | missing |
|---|---:|---:|---:|
| 4 GTW-08 device information | 11 | 11 | 0 |
| 5 System discovery | 72 | 67 | 5 |
| 6 Main controller monitoring | 33 | 18 | 15 |
| 7 Appliance | 49 | 31 | 18 |
| 8 Maintenance | 27 | 7 | 20 |
| 9 Zones (zone 1, template) | 362 | 7 | 355 |
| 10 Cascade | 55 | 0 | 55 |
| 11 Buffer tank | 107 | 0 | 107 |
| **Total** | **716** | **141** | **575** |

This is **141 of 716 addresses (about 20 %)**. Excluding zones it is 134 of 354 (about 38 %); for zones it is 7 of 362 (about 2 %).

Major gaps:

- **Zones:** only `zone_type`, `zone_function`, `zone_flow_setpoint`, `zone_mode`, `zone_room_setpoint_1`, `zone_dhw_comfort_setpoint`, `zone_dhw_reduced_setpoint` (offsets 0, 1, 8, 9, 10, 25, 26). Missing are, among others, all runtime sensors (flow temperature, room temperature, pump state, requests), all further setpoints, time programs and counters.
- **Cascade:** not present at all (addresses 7000–7007, 7100–7146).
- **Buffer tank:** not present at all (addresses 7500–7606).
- **Maintenance:** error instances 2–10 (534–551) and the service burner-start counter at 516 are now mapped; address 517 is undocumented and not used.
- **Main controller:** the service burner-start counter is now mapped at 293–294 (`UINT32`, live 45427, the same value as `service_burner_starts` at 516). The four backup-heater counters at 295–302 are provisionally mapped from the 2019 parameter list; the live gas-only installation returns `0xFFFFFFFF`, handled as `INACTIVE`. Their semantics and scaling still need confirmation from a system with an active backup heater. Timestamps 350–352 are still missing. Total operating hours are now mapped at 303–304 (`UINT32`, live raw `46605`).
- **Appliance:** neutral band (387), cooling setpoints (407–408), power setpoint (414), internal heat demand (416–418), further counters (423–432), `cooling_forced` (503).
- **System discovery:** number of disabled zones, heating/cooling zones, process heat, swimming pool and other zones (190, 192, 194–196).

The full evaluation for item 7 will follow separately; this table provides the framework only.

## 3. Findings

### 3.1 Bugs with functional or data impact

#### A1 – `pymodbus` lower bound is too low (high)

- `pyproject.toml:20` declared `pymodbus>=3.6`.
- `client.py:73, 116, 124` use the keyword `device_id=`.
- According to the [API changes](https://pymodbus.readthedocs.io/en/latest/source/api_changes.html#api-changes-3-10-0), PyModbus replaced `slave=` with `device_id=` only in **3.10.0**. With 3.6–3.9 the call is therefore invalid and raises a `TypeError`.
- With the currently installed version 3.16.3 it works.
- **Fixed:** `pyproject.toml` now requires `pymodbus>=3.16.3,<4` (latest stable version on PyPI, with an upper bound for the unreleased v4 break).

Recommendation: raise the lower bound to `>=3.10` (or add a compatibility layer) and also add an upper bound or a test against the next major version.

#### A2 – Negative values cannot be written to single registers (high)

`client.py:106-118`: with `gain != 1.0`, the raw value is computed as a negative integer. With `register_count == 1` this integer is passed directly to `pymodbus.write_register(value=...)`. PyModbus encodes it with `struct.pack(">H", value)` – for e.g. `-100` this fails with `struct.error: 'H' format requires 0 <= number <= 65535`. The library does not even translate this error into a `ConnectionError`.

Affected are the read/write INT16 registers `temperature_setpoint` (257) and `frost_min_outside_temp` (388) as soon as the value becomes negative. The multi-register path (`_encode_value`) masks correctly and is not affected. There is no test for negative write values.

Recommendation: mask single registers with `raw_value & 0xFFFF`, validate inputs for type and allowed range, and test negative limits.

#### A3 – Enum value 255 is swallowed by the invalid sentinel (medium)

`registers.py:145` defines `255: "Kein Fehler"` for `appliance_error_priority`. `registers.py:605` includes `ENUM8: 0xFF` in `INVALID_VALUES`, however, and `client.py:83-94` checks the sentinel **before** enum resolution. Result: `255` returns `None` instead of `"Kein Fehler"`.

The parameter list names invalid values only for integer types (section 3.3), not for ENUM8. ENUM8 should therefore not be considered "invalid" across the board – or the handling has to be register-specific. It should also be clarified whether other enums might use `255` as a valid value.

#### A4 – INT8 decoding loses the sign (medium, latent)

**Fixed:** `_decode_registers` now masks INT8 to the low byte before sign-extending it. Raw `0x00FF` decodes to −1, `0x0080` to −128 (and therefore triggers the invalid sentinel), and `0x017F` to 127. Regression tests cover these cases. No register currently uses INT8.

`client.py:217-227`: the sign conversion for INT8/INT16 runs before masking to the low byte. Example: raw value `0x00FF` yields `255` instead of `-1`; `0x0080` yields `128` instead of `-128`, so the invalid sentinel `-128` never triggers either. No INT8 register is currently defined, but the bug can become active when new registers are added. `BOOL8` is likewise only handled as "mask the byte"; dedicated tests are missing.

### 3.2 Domain checks (to be verified against the heating system)

- **Room temperature setpoint (fixed):** `zone_room_setpoint_1` (zone 1: address 650) was originally defined with `gain=0.01`. Section 3.2.1 of the parameter list requires `gain=0.1` for all room/air temperatures except outside temperatures. Live data confirmed the scaling error (raw 160 → 16.0 °C, raw 220 → 22.0 °C). **Fixed:** `gain` is now `0.1` in `remeha_modbus/registers/zones.py`; regression tests cover both raw values.
- **Relative power (fixed for appliance):** Reviewing the newer GTW-08 documentation showed that `appliance_power_actual` (413, AM024) is an integer percentage from 0–100, not a value in 0.1 % steps. Live data supported this: raw values 0 and 48 were observed while firing; at 0.1 gain that would be 4.8 %, below the minimum modulation of the installed boiler, while 48 % is plausible. **Fixed:** `gain` changed from `0.1` to `1.0`. The main-controller register `main_controller_power_actual` (272) is also documented with 1 % resolution and remains at `gain=1.0`; the older conflicting entries are superseded by the 2023 manual.
- **Ionisation current (fixed):** `ionisation_current` (415, GM008) is documented with a resolution of 0.1 µA and a range of 0–25 µA. Live values around raw 61 therefore correspond to 6.1 µA, not 61 µA. **Fixed:** `gain` changed from `1.0` to `0.1`. The newer manual's English row for 415 mistakenly carries the description of the neighboring register (heat generator starts), but the old parameter name `varHeIonisationCurrent`, the unit, range and display code identify the ionisation current.
- **Service hour counters (fixed):** The newer GTW-08 manual specifies a resolution of 2 hours for `maintenance_service_burning_hours` (514) and `service_operating_hours` (515). **Fixed:** both now use `gain=2.0`. `main_controller_service_burning_hours` (292) shares the same legacy data-point name `varApCtrServiceBurningHours` with 514, reported the same live raw value, and was given the same factor even though the 2023 manual no longer lists 292.
- **Zone runtime values (added):** The zone template now includes the measured flow temperature, current flow setpoint, heating demand, current activity, current operating mode, current heating mode, pump running status, pump run hours and pump starts for every zone. Both temperature registers use the documented 0.01 °C resolution; live flow-setpoint raw values 4200 and 6050 decode to 42.0 °C and 60.5 °C. The zone flow temperature is not available on the live installation: zone 1 returned raw `0xFFFF` (INT16 −1, treated as `INACTIVE`), zone 2 the documented INT16 invalid sentinel `0x8000` (returned as `None`). Current operating mode follows the 2023 manual (scheduling, manual, off, temporary). The existing writable `zone_mode` at address 649 was aligned to the same manual: `scheduling`, `manual`, `off` replace the older `time_program`, `manual`, `frost_protection` names; the unrelated `zone_function` value `time_program` is unchanged. The 2023 manual gives 1-hour resolution and unit counts for the pump counters. Zone 1 reported the invalid sentinel values for pump status and pump counters, so these are handled as `INACTIVE`. The room-temperature registers `TRoom` and `RoomTemperatureMeasured` were deliberately not added: in the live installation the room sensor belongs to the eTwist mounted in the boiler room, not to a representative living space.
- **Error instances (extended):** `current_error_2`–`current_error_10` and `error_priority_2`–`error_priority_10` are now mapped at addresses 534–551 with the same semantics as instance 1. The earlier raw snapshot of 531–551 showed `0xFFFF` (no error) for every code and `255` (no error) for every priority. The `255 → no_error` mapping is documented in the original 2019 parameter list; the newer 2023 manual lists only 0, 3 and 6 in its error-priority table.
- **Error description:** the parameter list names `0xFFFFFF` as "kein Fehler" for `appliance_error`, but the data type is UNSIGNED16. The library consequently uses 0xFFFF; the documentation is probably wrong here.
- **`producer_status` bitfield (fixed):** The 2019 parameter list and the 2023 GTW-08 manual assign different meanings to the bits of register 275. Live data resolved this in favour of the newer documentation: with the flame off the register was 35 (bits 0, 1, 5), and with the flame on it was 99 (additional bit 6). Bit 6 is “Heat Engine active” in the 2023 manual. The bit names and labels were updated accordingly.
- The remaining checked addresses, data types, access modes and word counts of the implemented registers match the parameter list. The other three bitfield definitions follow the 2019 list (German description, English flag names).

### 3.3 Robustness and API

- **Read validation and retries (added):** `read_register()` now validates successful responses for the expected register count (`register.register_count`) and against the register definition. A wrong response length raises `ConnectionError` after `read_attempts` attempts (default 3, with `read_retry_delay` default 0.2 s). Undefined values for an ENUM8 table (e.g. `unknown(82)` for `heating_demand`) and set bits outside `bit_definitions` trigger the same retries, after which the last decoded value is returned. Transport errors are left to pymodbus retries. A plausible but wrong numeric value cannot be detected from one response.
- **Mixed error semantics (medium):** `_read_register_group` (`client.py:179-194`) catches **every** `ConnectionError` and stores `NOT_SUPPORTED`. Thus a timeout, broken connection, wrong device ID and an unsupported register are all the same to the caller. In addition, the meaning is inverted relative to the naming: `None` means the invalid measurement (shown as "[not supported]" by the test script), `NOT_SUPPORTED` means a read error (shown as "[read error]" by the test script). `read_all_sensors`, by contrast, maps errors to `None` – the same value as an invalid measurement. The HA integration relies on both signals. Proposal: treat only real Modbus exception codes (e.g. "Illegal Data Address") as unsupported, raise communication errors or report them separately, and document the semantics.
- **`read_device_info` is fragile (medium):** `client.py:152` reads the non-existent key `number_of_devices_from_discovery` (variable unused). Lines 154-156 obtain the count via `read_system_discovery`; if `number_of_devices` returns the `NOT_SUPPORTED` sentinel, it is truthy and `min(int(num_boards), 10)` raises `TypeError` (verified with a mock). For `None` or `0`, board 1 is still read because of `or 1`. In addition, the whole discovery block is read and seven individual requests are discarded later. Only the counter needed should be read, and the error case handled cleanly.
- **No batching (performance):** `read_all_sensors` sends 56 individual requests for the 56 registers, although the GTW-08 supports up to 40 registers per read. With a typical HA poll interval – and even more so once the missing zone registers are added – this is unnecessarily slow and does not provide a consistent snapshot. Batch blocks of contiguous addresses and map them back afterwards.
- **No response length check:** `_decode_registers` indexes `result.registers[...]` without checking. A too-short response would raise `IndexError` instead of a meaningful exception (low).
- **Template copies:** `get_board_registers` and `get_zone_registers` do not copy `bit_definitions`. Board/zone templates currently have no bitfields, but this is easy to trip over during extensions (low, maintainability).
- **Write API:** besides A2, there is no value validation at all (range, data type); enum names are not accepted, only numbers. Not central to current tasks, but worth adding for a public library.
- **Bitfields:** `read_register` still returns the raw integer for bitfield registers; the caller has to decode explicitly with `decode_bitfield`. This is a legitimate design choice but easy to miss and not explained in the README.
- **Data gaps:** `OCTET_STRING` has no decoder; `REAL32` and date/time from section 3.1 are missing as data types. Not harmful for the existing registers, but relevant for item 7.

### 3.4 Test tool `scripts/test_connection.py`

Important preparatory work for item 2:

- `test_ping` uses `ping -c N -W S` (`scripts/test_connection.py:78`). That is Linux/BSD syntax; on Windows it is `-n`/`-w`. The script therefore does not work unchanged on this Windows workstation.
- Gateway, router, port and device ID are hard-coded; no CLI or environment variables. It aborts immediately if the ping to the router or gateway fails (ICMP may be blocked independently of Modbus).
- It reads only Device Info, System Discovery, Main Controller and Appliance. Maintenance, zones and error details are missing.
- Only already decoded/scaled values are printed. Checking sensor correctness (item 6) and scaling requires raw values as well, ideally in a machine-readable format (JSON/CSV).
- Errors within a section are caught and printed only; the script continues.

Recommendation for item 2: make host/port/device ID configurable, use a platform-neutral ping or make ping optional, and add read-only raw-data capture with JSON output before testing writes.

### 3.5 Documentation

- `README.md:14` advertises "Full register definitions"; in fact about 20 % of the documented addresses are covered (see 2.4).
- `README.md:56` uses `data['flow_temperature']`; the field is actually called `appliance_flow_temperature` (KeyError in the example).
- `docs/bitfield-support.md` uses German plain-text labels in its examples ("Flamme, Heizung aktiv"); the implementation uses English identifiers (`flame`, `ch_active`). The document is therefore no longer fully aligned with the code.
- The README lists the address ranges very coarsely (e.g. "Zones 640–6783"), which hides the fact that only 7 zone registers exist.
- Notes on the error semantics of `None`/`NOT_SUPPORTED`, the bitfield special case and the limited write support are missing.

## 4. Recommended approach

1. **Establish compatibility first:** `pymodbus>=3.16.3,<4` is set; what remains is reproducible dependency management (item 4, uv). Tests against the current version are green.
2. **Add regression tests for A2–A4 and the error-semantics/`read_device_info` findings, then fix them.** The identified bugs are small and easy to test.
3. **Prepare test runs against the heating system:** make the script configurable and Windows-compatible, initially read-only and capturing raw values. Use the data to clarify the scaling questions from 3.2 (especially `zone_room_setpoint_1`) and confirm the enum/sentinel cases in practice. Write tests only after that and only with a documented fallback.
4. **Then extend the catalog** (item 7): first the runtime sensors of the zones (temperatures, states), then cascade and buffer tank as well as missing counters; each with tests and documentation.
5. **Increase test coverage** (item 5): target at least the uncovered group functions and error paths; otherwise the coverage number means little.

## 5. Addendum: status of pymodbus 4 (researched on 2026-12-18)

- **Not released yet.** The latest stable version on PyPI and the latest GitHub tag is `3.16.3` (released 2026-12-04). `pip index versions --pre pymodbus` also knows no 4.x version; the PyPI metadata contain no 4.x release and `/pypi/pymodbus/4.0.0/json` returns 404.
- The linked page is the documentation of the **dev state**: `latest` on Read the Docs shows `PyModbus 4.0.0dev18`; `stable` shows `3.16.3` and already includes the upgrade page too. The upgrade page itself says it will be amended when further API changes are merged.
- Release notes for 3.16.3: "last release before a major rewrite of the PDU classes as well as a making the sync clients using async internally".
- Content of the upgrade guide: removal of the old datastores `ModbusSequentialDataBlock`, `ModbusSparseDataBlock` and `ModbusSimulatorContext` in favour of `SimData`/`SimDevice` (server/simulator). The API changes page still lists the upcoming changes under 3.17.0 (including PDU refactor, sync client internally async, strict typing).
- **Impact on remeha_modbus:** We use only the async TCP client (`AsyncModbusTcpClient`, `ModbusException`, `read_holding_registers`, `write_register`, `write_registers`, `connect`, `close`, `connected`) and no datastore, server or simulator classes. In the dev source, `AsyncModbusTcpClient` and the mentioned mixin methods are still present; `read_holding_registers`/`write_register`/`write_registers` still take `device_id` as a keyword parameter. The upgrade guide therefore probably does not affect us directly. However, it has not yet been tested against the dev state.
- **Decision:** `pymodbus>=3.16.3,<4` is set. Without an upper bound, pip would automatically switch to the untested break after a 4.0 release. An upgrade to the dev state (`4.0.0dev18`) is not sensible for this project.
