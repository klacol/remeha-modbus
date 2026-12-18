"""Tests for the modbus-connection transport adapter."""

from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from modbus_connection import ModbusConnectionError, ModbusTcpParams

from remeha_modbus.client import RemehaModbusClient
from remeha_modbus.registers import (
    ALL_REGISTERS,
    MAIN_CONTROLLER_REGISTERS,
    AccessMode,
    DataType,
)


@pytest.fixture
def standalone_client():
    """Create a standalone client with a mocked modbus-connection backend."""
    with patch("remeha_modbus.client.PymodbusConnection") as connection_cls:
        connection = connection_cls.return_value
        unit = connection.for_unit.return_value
        connection.connect = AsyncMock(return_value=None)
        connection.close = AsyncMock(return_value=None)
        unit.connected = True
        client = RemehaModbusClient(
            host="192.0.2.10",
            port=1502,
            slave_id=42,
            read_retry_delay=0,
        )
        yield client, connection_cls, connection, unit


def test_standalone_constructor_uses_modbus_connection(standalone_client):
    """The standalone facade opens a PymodbusConnection and gets its unit."""
    client, connection_cls, connection, unit = standalone_client
    connection_cls.assert_called_once()
    params = connection_cls.call_args.args[0]
    assert isinstance(params, ModbusTcpParams)
    assert params.host == "192.0.2.10"
    assert params.port == 1502
    connection.for_unit.assert_called_once_with(42)
    assert client._connection is connection
    assert client._unit is unit


async def test_standalone_connect_and_disconnect(standalone_client):
    """Connection lifecycle delegates to modbus-connection."""
    client, _, connection, unit = standalone_client
    assert client.connected is True
    assert await client.connect() is True
    connection.connect.assert_awaited_once_with()

    await client.disconnect()
    connection.close.assert_awaited_once_with()


async def test_standalone_connect_failure_returns_false(standalone_client):
    """A connection error is reported like pymodbus' bool return value."""
    client, _, connection, _ = standalone_client
    connection.connect = AsyncMock(side_effect=ModbusConnectionError("no link"))
    assert await client.connect() is False


async def test_backend_read_error_becomes_connection_error(standalone_client):
    """Backend failures keep the client's public ConnectionError contract."""
    client, _, _, unit = standalone_client
    register = next(r for r in ALL_REGISTERS if r.name == "outside_temperature")
    unit.read_holding_registers = AsyncMock(
        side_effect=ModbusConnectionError("no link")
    )

    with pytest.raises(ConnectionError, match=f"address {register.address}"):
        await client.read_register(register)


async def test_backend_write_error_becomes_connection_error(standalone_client):
    """Write failures are translated from the backend exception hierarchy."""
    client, _, _, unit = standalone_client
    register = next(
        r
        for r in ALL_REGISTERS
        if r.access is AccessMode.READ_WRITE
        and r.register_count == 1
        and r.data_type is DataType.INT16
    )
    unit.write_register = AsyncMock(
        side_effect=ModbusConnectionError("no link")
    )

    with pytest.raises(ConnectionError, match=f"address {register.address}"):
        await client.write_register(register, 20.0)


def test_from_unit_does_not_create_a_connection():
    """A caller-owned unit never creates or owns another connection."""
    unit = MagicMock()
    with patch("remeha_modbus.client.PymodbusConnection") as connection_cls:
        client = RemehaModbusClient.from_unit(unit, read_retry_delay=0)
        connection_cls.assert_not_called()

    assert client._connection is None
    assert client._unit is unit
    assert client.host is None
    assert client.port is None
    assert client.device_id is None


async def test_from_unit_uses_shared_unit_without_closing_it():
    """Borrowed units are read and written directly; their owner manages them."""
    unit = MagicMock()
    unit.connected = True
    unit.read_holding_registers = AsyncMock(return_value=[4500])
    unit.write_register = AsyncMock(return_value=None)
    client = RemehaModbusClient.from_unit(unit, read_retry_delay=0)
    register = next(r for r in ALL_REGISTERS if r.name == "outside_temperature")
    writable = next(
        r
        for r in MAIN_CONTROLLER_REGISTERS
        if r.access is AccessMode.READ_WRITE and r.register_count == 1
    )

    assert await client.connect() is True
    assert await client.read_register(register) == 45.0
    unit.read_holding_registers.assert_awaited_once_with(register.address, 1)
    await client.write_register(writable, 0)
    unit.write_register.assert_awaited_once()

    await client.disconnect()
    unit.disconnect.assert_not_called()
