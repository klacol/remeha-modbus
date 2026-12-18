# -*- coding: utf-8 -*-
"""Modbus TCP client for Remeha GTW-08 gateway."""

import asyncio
import logging

from modbus_connection import (
    ModbusConnectionError,
    ModbusError,
    ModbusTcpParams,
    ModbusUnit,
)
from modbus_connection.pymodbus import PymodbusConnection

from .registers import (
    ALL_REGISTERS,
    APPLIANCE_REGISTERS,
    DEVICE_INFO_REGISTERS,
    INVALID_VALUES,
    MAIN_CONTROLLER_REGISTERS,
    MAINTENANCE_REGISTERS,
    SYSTEM_DISCOVERY_REGISTERS,
    AccessMode,
    DataType,
    RegisterDefinition,
    get_board_registers,
    get_zone_registers,
)

DEFAULT_PORT = 502
DEFAULT_DEVICE_ID = 100  # GTW-08 default rotary switch position
DEFAULT_READ_ATTEMPTS = 3
DEFAULT_READ_RETRY_DELAY = 0.2

logger = logging.getLogger(__name__)


class _NotSupported:
    """Sentinel indicating a register is not supported by the device."""
    def __repr__(self):
        return "NOT_SUPPORTED"


NOT_SUPPORTED = _NotSupported()


class _Inactive:
    """Sentinel indicating a register is inactive for the current device state."""
    def __repr__(self):
        return "INACTIVE"


INACTIVE = _Inactive()


class _DeviceNotAvailable:
    """Sentinel indicating a device-related value is not available."""
    def __repr__(self):
        return "DEVICE_NOT_AVAILABLE"


DEVICE_NOT_AVAILABLE = _DeviceNotAvailable()


class RemehaModbusClient:
    """Client to communicate with a Remeha heating system via Modbus TCP (GTW-08)."""

    def __init__(
        self,
        host: str,
        port: int = DEFAULT_PORT,
        slave_id: int = DEFAULT_DEVICE_ID,
        read_attempts: int = DEFAULT_READ_ATTEMPTS,
        read_retry_delay: float = DEFAULT_READ_RETRY_DELAY,
    ):
        """Initialize the client.

        Args:
            host: IP address or hostname of the GTW-08 gateway.
            port: Modbus TCP port (default 502).
            slave_id: Modbus device address (set via GTW-08 rotary switch).
            read_attempts: Attempts for responses with a wrong register count
                or values that violate the register's enum or bitfield
                definition (default 3).
            read_retry_delay: Seconds to wait before re-reading an invalid
                response (default 0.2).
        """
        if read_attempts < 1:
            raise ValueError("read_attempts must be at least 1")
        if read_retry_delay < 0:
            raise ValueError("read_retry_delay must not be negative")
        self.host = host
        self.port = port
        self.device_id = slave_id
        self.read_attempts = read_attempts
        self.read_retry_delay = read_retry_delay
        self._connection = PymodbusConnection(ModbusTcpParams(host=host, port=port))
        self._unit = self._connection.for_unit(slave_id)

    @classmethod
    def from_unit(
        cls,
        unit: ModbusUnit,
        *,
        read_attempts: int = DEFAULT_READ_ATTEMPTS,
        read_retry_delay: float = DEFAULT_READ_RETRY_DELAY,
    ) -> "RemehaModbusClient":
        """Create a client backed by a caller-owned Modbus unit.

        This is intended for integrations that obtain a shared unit from Home
        Assistant's Modbus integration. The caller owns the connection; this
        client neither opens nor closes it.
        """
        if read_attempts < 1:
            raise ValueError("read_attempts must be at least 1")
        if read_retry_delay < 0:
            raise ValueError("read_retry_delay must not be negative")
        client = cls.__new__(cls)
        client.host = None
        client.port = None
        client.device_id = None
        client.read_attempts = read_attempts
        client.read_retry_delay = read_retry_delay
        client._connection = None
        client._unit = unit
        return client

    async def connect(self) -> bool:
        """Connect to the GTW-08 gateway.

        Returns False if an owned connection cannot be opened. For a unit
        supplied through :meth:`from_unit`, this is a no-op returning True:
        the first request opens the caller-owned connection on demand.
        """
        if self._connection is None:
            return True
        try:
            await self._connection.connect()
        except ModbusConnectionError as e:
            logger.debug("Could not connect to %s:%s: %s", self.host, self.port, e)
            return False
        return True

    async def disconnect(self) -> None:
        """Close an owned connection.

        A unit supplied through :meth:`from_unit` remains open because its
        owner controls the shared connection.
        """
        if self._connection is not None:
            await self._connection.close()

    @property
    def connected(self) -> bool:
        """Return True if connected."""
        return bool(self._unit.connected)

    async def read_register(self, register: RegisterDefinition) -> int | float | str | None:
        """Read a single register definition and return the decoded value.

        Returns None if the value is the 'invalid' sentinel for its data type.
        Enum values are returned as stable technical names (e.g. ``"both"``),
        independent of the display language.

        A response with an unexpected register count, a response that decodes
        to an undefined enum value, or one that sets undefined bitfield flags
        is re-read up to ``read_attempts`` times. A wrong response length is
        raised as ``ConnectionError`` after the last attempt. For semantic
        value errors the last decoded value is returned after the last
        attempt. Transport errors are not retried here; the modbus-connection
        backend handles its own retries. Backend errors are raised as
        ``ConnectionError``.
        """
        for attempt in range(1, self.read_attempts + 1):
            try:
                registers = await self._unit.read_holding_registers(
                    register.address, register.register_count
                )
            except ModbusError as e:
                raise ConnectionError(
                    f"Modbus read failed at address {register.address}: {e}"
                ) from e

            if len(registers) != register.register_count:
                message = (
                    f"Unexpected response length for {register.name} at address "
                    f"{register.address}: expected {register.register_count} "
                    f"register(s), got {len(registers)}"
                )
                if attempt < self.read_attempts:
                    logger.debug(
                        "%s (attempt %d/%d); retrying",
                        message,
                        attempt,
                        self.read_attempts,
                    )
                    await asyncio.sleep(self.read_retry_delay)
                    continue
                raise ConnectionError(message)

            raw_value = self._decode_registers(registers, register)
            value, semantic_valid = self._decode_register_value(register, raw_value)
            if semantic_valid:
                return value

            if attempt < self.read_attempts:
                logger.debug(
                    "Semantically invalid value %r for %s (attempt %d/%d); retrying",
                    value,
                    register.name,
                    attempt,
                    self.read_attempts,
                )
                await asyncio.sleep(self.read_retry_delay)

        logger.warning(
            "Semantically invalid value %r for %s after %d attempts",
            value,
            register.name,
            self.read_attempts,
        )
        return value

    def _decode_register_value(
        self,
        register: RegisterDefinition,
        raw_value: int | str,
    ) -> tuple[object, bool]:
        """Decode one raw value and report whether it satisfies its definition."""
        # Explicitly defined enum values take precedence over the generic
        # invalid-value sentinel (e.g. 0xFF means "no error" for some enums).
        if register.data_type == DataType.ENUM8 and register.enum_values:
            enum_name = register.enum_name_for(raw_value)
            if enum_name is not None:
                return enum_name, True

        # Register-specific inactive values (e.g. -1 for absent heat pump sensors)
        if raw_value in register.inactive_values:
            return INACTIVE, True

        # Device-specific unavailability (e.g. 0xFFFE in an error-code register)
        if raw_value in register.device_not_available_values:
            return DEVICE_NOT_AVAILABLE, True

        # Check for invalid sentinel value
        invalid = INVALID_VALUES.get(register.data_type)
        if invalid is not None and raw_value == invalid:
            return None, True

        if isinstance(raw_value, int) and register.bit_definitions:
            defined_bits = sum(1 << bit for bit in register.bit_definitions)
            if raw_value & ~defined_bits:
                return raw_value, False

        # Apply gain/scaling
        if register.gain != 1.0 and isinstance(raw_value, (int, float)):
            return round(raw_value * register.gain, 4), True

        # Resolve enum
        if register.data_type == DataType.ENUM8 and register.enum_values:
            return f"unknown({raw_value})", False

        return raw_value, True

    async def write_register(
        self,
        register: RegisterDefinition,
        value: int | float | str,
    ) -> None:
        """Write a value to a register.

        The value should be in real units (gain is applied in reverse).
        For enums, a stable technical enum name is accepted as well.
        """
        if register.access != AccessMode.READ_WRITE:
            raise ValueError(f"Register {register.name} is read-only")

        if isinstance(value, str):
            if register.enum_values is None:
                raise ValueError(
                    f"Register {register.name} has no enum values"
                )
            raw_value = register.enum_value_for_name(value)
            if raw_value is None:
                valid = ", ".join(e.name for e in register.enum_values.values())
                raise ValueError(
                    f"Unknown enum value {value!r} for {register.name}; "
                    f"valid names: {valid}"
                )
        # Reverse gain to get raw value
        elif register.gain != 1.0:
            raw_value = int(round(value / register.gain))
        else:
            raw_value = int(value)

        try:
            if register.register_count == 1:
                await self._unit.write_register(register.address, raw_value)
            else:
                # Split into multiple 16-bit registers (big-endian)
                registers = self._encode_value(raw_value, register.register_count)
                await self._unit.write_registers(register.address, registers)
        except ModbusError as e:
            raise ConnectionError(f"Modbus write failed at address {register.address}: {e}") from e

    async def read_all_sensors(self) -> dict[str, int | float | str | None]:
        """Read all standard sensor registers and return as a dict."""
        data = {}
        for register in ALL_REGISTERS:
            try:
                value = await self.read_register(register)
                data[register.name] = value
            except ConnectionError:
                data[register.name] = None
        return data

    async def read_appliance(self) -> dict[str, int | float | str | None]:
        """Read appliance (Gerät) registers."""
        return await self._read_register_group(APPLIANCE_REGISTERS)

    async def read_device_info(self) -> dict[str, int | float | str | None]:
        """Read GTW-08 device info and board details."""
        data = await self._read_register_group(DEVICE_INFO_REGISTERS)
        # Read board info for each detected board
        num_devices = data.get("number_of_devices_from_discovery")
        # Read board 1 always, then up to number_of_devices
        discovery = await self._read_register_group(SYSTEM_DISCOVERY_REGISTERS)
        num_boards = discovery.get("number_of_devices") or 1
        for i in range(1, min(int(num_boards), 10) + 1):
            board_regs = get_board_registers(i)
            board_data = await self._read_register_group(board_regs)
            data[f"board_{i}"] = board_data
        return data

    async def read_main_controller(self) -> dict[str, int | float | str | None]:
        """Read main controller monitoring registers."""
        return await self._read_register_group(MAIN_CONTROLLER_REGISTERS)

    async def read_maintenance(self) -> dict[str, int | float | str | None]:
        """Read maintenance registers."""
        return await self._read_register_group(MAINTENANCE_REGISTERS)

    async def read_system_discovery(self) -> dict[str, int | float | str | None]:
        """Read system discovery registers."""
        return await self._read_register_group(SYSTEM_DISCOVERY_REGISTERS)

    async def read_zone(self, zone_number: int) -> dict[str, int | float | str | None]:
        """Read all registers for a specific zone (1-12)."""
        zone_regs = get_zone_registers(zone_number)
        return await self._read_register_group(zone_regs)

    async def _read_register_group(self, registers: list[RegisterDefinition]) -> dict:
        """Read a group of registers.

        Returns a dict with:
        - decoded value for successful reads
        - None for invalid/not-available sentinel values
        - NOT_SUPPORTED for registers the device doesn't support
        """
        data = {}
        for register in registers:
            try:
                value = await self.read_register(register)
                data[register.name] = value
            except ConnectionError:
                data[register.name] = NOT_SUPPORTED
        return data

    def _decode_registers(self, registers: list[int], definition: RegisterDefinition) -> int | str:
        """Decode raw 16-bit register values to a single value based on data type."""
        # VISIBLE_STRING: decode as ASCII from register bytes
        if definition.data_type == DataType.VISIBLE_STRING:
            raw_bytes = b""
            for reg in registers:
                raw_bytes += reg.to_bytes(2, byteorder="big")
            return raw_bytes.decode("ascii", errors="replace").rstrip("\x00 ")

        if definition.register_count == 1:
            raw = registers[0]
        elif definition.register_count == 2:
            # 32-bit: first register is high word, second is low word
            raw = (registers[0] << 16) | registers[1]
        else:
            # Multi-register large value
            raw = 0
            for reg in registers:
                raw = (raw << 16) | reg
            return raw

        # INT8 and the unsigned 8-bit types are stored in the low byte of
        # a 16-bit register. Mask before sign-extending INT8.
        if definition.data_type in (DataType.UINT8, DataType.ENUM8, DataType.BOOL8, DataType.INT8):
            raw = raw & 0xFF

        # Handle signed types
        if definition.data_type == DataType.INT8:
            if raw >= 0x80:
                raw -= 0x100
        elif definition.data_type == DataType.INT16:
            if raw >= 0x8000:
                raw -= 0x10000
        elif definition.data_type == DataType.INT32:
            if raw >= 0x80000000:
                raw -= 0x100000000

        return raw

    @staticmethod
    def _encode_value(value: int, register_count: int) -> list[int]:
        """Encode a value into a list of 16-bit register values (big-endian)."""
        registers = []
        for i in range(register_count - 1, -1, -1):
            registers.insert(0, (value >> (i * 16)) & 0xFFFF)
        return registers
