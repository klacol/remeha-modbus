# remeha_modbus

[![PyPI version](https://img.shields.io/pypi/v/remeha-modbus)](https://pypi.org/project/remeha-modbus/)
[![Python](https://img.shields.io/pypi/pyversions/remeha-modbus)](https://pypi.org/project/remeha-modbus/)
[![License: MIT](https://img.shields.io/pypi/l/remeha-modbus)](https://pypi.org/project/remeha-modbus/)

Python library for accessing Remeha heating systems via Modbus TCP (GTW-08 gateway).

Designed to be used standalone or as the backend for a Home Assistant custom integration.

## Features

- Backend-neutral async Modbus transport based on [modbus-connection](https://home-assistant-libs.github.io/modbus-connection/)
  with the pymodbus backend by default
- Full register definitions from the [GTW-08 parameter list](docs/Modbus%20GTW-08%20-%20Liste%20der%20Parameter%207740782-01%2026072019.pdf)
- Automatic value scaling (gain) and signed integer handling
- Invalid value detection (returns `None` for disconnected sensors)
- Support for all 12 heating zones
- Read/Write access for configurable parameters
- Bilingual register metadata: English and German `label` and `description` texts

## Supported Registers

A complete overview of all sensors and registers, including data types, scaling, units, enum values and bitfields: [Sensors and registers overview](docs/sensors.md).

| Chapter | Description | Addresses |
|---------|-------------|-----------|
| System Discovery | Device info, zone count | 128 - 200 |
| Main Controller | Setpoints, temperatures, status | 256 - 352 |
| Appliance | Temperatures, pressures, counters | 384 - 503 |
| Maintenance | Service info, error codes | 512 - 551 |
| Zones (1-12) | Per-zone temps, setpoints, programs | 640 - 6783 |

## Installation

Requires Python 3.12 or newer.

```bash
pip install remeha-modbus
```

Or for development:

```bash
git clone https://github.com/klacol/remeha-modbus.git
cd remeha-modbus
pip install -e ".[dev]"
```

## Usage

```python
import asyncio
from remeha_modbus import RemehaModbusClient

async def main():
    client = RemehaModbusClient(host="192.168.1.100", port=502, slave_id=1)
    await client.connect()

    # Read all appliance sensors
    data = await client.read_appliance()
    print(f"Vorlauftemperatur: {data['flow_temperature']} °C")
    print(f"Wasserdruck: {data['water_pressure']} bar")

    # Read a specific zone
    zone1 = await client.read_zone(1)
    print(f"Zone 1 Modus: {zone1['zone1_zone_mode']}")

    await client.disconnect()

asyncio.run(main())
```

### Using a shared Modbus unit

An existing `ModbusUnit` can be passed instead of a host and port. This is how
the Home Assistant integration uses the connection shared by Home Assistant's
built-in Modbus integration:

```python
from remeha_modbus import RemehaModbusClient

client = RemehaModbusClient.from_unit(unit, read_retry_delay=0.2)
data = await client.read_appliance()
```

The caller owns a borrowed unit. `connect()` is a no-op returning `True` and
`disconnect()` does not close the shared connection. The first request opens
the connection on demand. Standalone users can continue to pass `host`, `port`
and `slave_id`; in that case the client owns and closes its
`PymodbusConnection`.

## Localized register metadata

Every `RegisterDefinition` has a stable technical `name` plus a `label` and a `description` in each supported language (`en`, `de`):

```python
from remeha_modbus import SUPPORTED_LANGUAGES, localized_text
from remeha_modbus.registers import APPLIANCE_REGISTERS

reg = next(r for r in APPLIANCE_REGISTERS if r.name == "outside_temperature")

print(reg.name)                         # outside_temperature
print(reg.label_for("en"))              # Outside temperature
print(reg.label_for("de"))              # Außentemperatur
print(reg.description_for("de-DE"))     # Außentemperaturmessung
print(localized_text(reg.label, "de"))  # Außentemperatur
```

`label_for()` and `description_for()` accept locale tags such as `de-DE` and fall back to English for unsupported languages. The full bilingual register list is generated into [docs/sensors.md](docs/sensors.md).

Enum values have a stable technical `name` for programmatic decisions plus localized display labels. `enum_values` maps each raw value to an `EnumValueDefinition`:

```python
from remeha_modbus.registers import MAIN_CONTROLLER_REGISTERS

algorithm = next(r for r in MAIN_CONTROLLER_REGISTERS if r.name == "algorithm_type")
print(algorithm.enum_values[0].name)           # both
print(algorithm.enum_name_for(0))              # both
print(algorithm.enum_value_for_name("power"))  # 1
print(algorithm.enum_label_for(0, "en"))       # both
print(algorithm.enum_label_for("power", "de")) # Leistung

# read_register() and the group readers return the technical name, e.g. "power"
value = await client.read_register(algorithm)
label = algorithm.enum_label_for(value, "de")  # display only
```

`read_register()`, the group readers, `read_zone()` and `read_all_sensors()` return enum values as language-independent technical names, so comparisons do not depend on the UI language. `write_register()` also accepts a technical enum name for writable enum registers.

Bitfield flags use the same pattern: `bit_definitions[bit]` is a `BitDefinition` with a stable `name` and localized `label`. `decode_bitfield()` returns technical flag names by default; pass a `language` argument to get localized display labels:

```python
from remeha_modbus import decode_bitfield

status = next(
    r for r in MAIN_CONTROLLER_REGISTERS if r.name == "appliance_status_1"
)
print(decode_bitfield(status, 1))         # flame
print(decode_bitfield(status, 1, "de"))   # Flamme
```

## Read validation and retries

After a successful Modbus response, `read_register()` checks that it contains the expected number of registers and validates the decoded value against the register definition. A wrong response length, an ENUM8 value outside its `enum_values` table, or a bitfield with undefined bits set is treated as an error and read again. The number of attempts and the pause between them are configurable:

```python
client = RemehaModbusClient(
    host="192.168.1.100",
    read_attempts=3,       # total attempts for invalid responses
    read_retry_delay=0.2,  # seconds between attempts
)
```

If all attempts return a wrong response length, a `ConnectionError` is raised. If all attempts remain semantically invalid, the last decoded value is returned (for example `unknown(82)`). Inactive/invalid sentinel values are not retried. This check cannot detect a plausible but wrong numeric value; transport-level errors and reconnects are handled by `modbus-connection` and its backend.

## Testing

```bash
pytest tests/ -v
```

Tests use mocked Modbus responses so no hardware is needed.

## Live validation and feedback

The register definitions are based on the official GTW-08 documentation, but we cannot confirm every sensor, scaling, enum value or special value through live testing. Our live tests are currently limited to a single appliance installation and its firmware version, so we cannot verify the model name from the available Modbus data alone. Other appliances, installations and firmware versions may behave differently.

### Live-tested configurations

| Appliance | Controller / firmware | Gateway / firmware | Last tested |
|---|---|---|---|
| Remeha Quinta Ace 65 S-Control (65 kW) | CU-GH08: 267, SCB-10_D: 259 | GTW-08: 256 | 2026-12-18 |

Feedback from other devices and firmware versions is highly appreciated. Please report observations such as raw values versus displayed values, register behavior, or documentation discrepancies via [GitHub Issues](https://github.com/klacol/remeha-modbus/issues), including the appliance model, GTW-08 and appliance firmware versions where available.

## Hardware Setup

Requires a **Remeha GTW-08** Modbus gateway connected to the heating system's L-Bus. The gateway provides Modbus TCP access over Ethernet.

- Set the Modbus address via the GTW-08 rotary switch
- Default port: 502
- Supported baud rates: 9600, 19200, 38400, 57600

## Reference

- [Sensors and registers overview](docs/sensors.md)
- [Modbus Parameter Documentation (Markdown)](docs/Modbus%20GTW-08%20-%20Liste%20der%20Parameter%207740782-01%2026072019.md)
- [Original PDF](docs/Modbus%20GTW-08%20-%20Liste%20der%20Parameter%207740782-01%2026072019.pdf)
- [GTW-08 Installation Guide (Home Assistant Community)](https://community.home-assistant.io/t/configuring-modbus-integration-for-remeha-qinta-ace-gas-heating-device/336268)
