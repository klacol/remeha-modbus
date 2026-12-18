# -*- coding: utf-8 -*-
"""Tests for remeha_modbus using mocked Modbus responses."""

import pytest
from unittest.mock import AsyncMock, MagicMock, patch

from remeha_modbus import DEVICE_NOT_AVAILABLE, INACTIVE
from remeha_modbus.client import RemehaModbusClient
from remeha_modbus.registers import (
    ALL_REGISTERS,
    APPLIANCE_REGISTERS,
    BOARD_INFO_REGISTERS_TEMPLATE,
    DEVICE_INFO_REGISTERS,
    MAIN_CONTROLLER_REGISTERS,
    MAINTENANCE_REGISTERS,
    SUPPORTED_LANGUAGES,
    SYSTEM_DISCOVERY_REGISTERS,
    ZONE_REGISTERS_TEMPLATE,
    BitDefinition,
    DataType,
    EnumValueDefinition,
    RegisterDefinition,
    AccessMode,
    INVALID_VALUES,
    decode_bitfield,
    get_board_registers,
    get_zone_registers,
    localized_text,
)


def _make_register(**kwargs):
    """Create a test register with default texts in every supported language."""
    defaults = {language: "Test text" for language in SUPPORTED_LANGUAGES}
    for field in ("label", "description"):
        value = kwargs.get(field)
        if value is None:
            kwargs[field] = dict(defaults)
        elif isinstance(value, str):
            kwargs[field] = {language: value for language in SUPPORTED_LANGUAGES}
    if kwargs.get("bit_definitions") is not None:
        kwargs["bit_definitions"] = {
            bit: (
                definition
                if isinstance(definition, BitDefinition)
                else BitDefinition(
                    name=definition,
                    label={language: definition for language in SUPPORTED_LANGUAGES},
                )
            )
            for bit, definition in kwargs["bit_definitions"].items()
        }
    return RegisterDefinition(**kwargs)


def _make_response(*registers):
    response = MagicMock()
    response.isError.return_value = False
    response.registers = list(registers)
    return response


@pytest.fixture
def client():
    """Create a RemehaModbusClient with mocked transport."""
    with patch("remeha_modbus.client.AsyncModbusTcpClient") as mock_cls:
        mock_instance = MagicMock()
        mock_instance.connected = True
        mock_instance.connect = AsyncMock(return_value=True)
        mock_instance.close = MagicMock()
        mock_cls.return_value = mock_instance
        c = RemehaModbusClient(
            host="192.168.1.100", port=502, slave_id=1, read_retry_delay=0
        )
        c._client = mock_instance
        yield c


class TestRegisterDefinitions:
    """Test register definition structure."""

    def test_all_registers_have_valid_data_type(self):
        all_regs = (
            SYSTEM_DISCOVERY_REGISTERS
            + MAIN_CONTROLLER_REGISTERS
            + APPLIANCE_REGISTERS
            + MAINTENANCE_REGISTERS
        )
        for reg in all_regs:
            assert isinstance(reg.data_type, DataType)
            assert isinstance(reg.access, AccessMode)

    def test_zone_registers_calculation(self):
        zone1 = get_zone_registers(1)
        zone2 = get_zone_registers(2)

        # Zone 1 starts at 640, zone 2 at 1152
        assert zone1[0].address == 640
        assert zone2[0].address == 1152

        # Names should include zone number
        assert "zone1_" in zone1[0].name
        assert "zone2_" in zone2[0].name

    def test_zone_number_validation(self):
        with pytest.raises(ValueError):
            get_zone_registers(0)
        with pytest.raises(ValueError):
            get_zone_registers(13)

    def test_invalid_values_defined(self):
        assert INVALID_VALUES[DataType.UINT16] == 0xFFFF
        assert INVALID_VALUES[DataType.INT16] == -32768

    def test_register_names_are_unique_across_all_registers(self):
        names = [reg.name for reg in ALL_REGISTERS]
        duplicates = sorted({name for name in names if names.count(name) > 1})
        assert duplicates == [], f"Duplicate register names found: {duplicates}"


class TestClientDecoding:
    """Test register value decoding."""

    def test_decode_uint16(self, client):
        reg = _make_register(
            address=410, name="flow_rate", description="Durchfluss",
            data_type=DataType.UINT16, access=AccessMode.READ,
            gain=0.01, unit="l/min",
        )
        # Raw value 350 => 3.50 l/min
        result = client._decode_registers([350], reg)
        assert result == 350

    def test_decode_int16_positive(self, client):
        reg = _make_register(
            address=400, name="flow_temp", description="Vorlauftemperatur",
            data_type=DataType.INT16, access=AccessMode.READ,
            gain=0.01, unit="°C",
        )
        # Raw 4500 => 45.00 °C
        result = client._decode_registers([4500], reg)
        assert result == 4500

    def test_decode_int16_negative(self, client):
        reg = _make_register(
            address=384, name="outside_temp", description="Außentemperatur",
            data_type=DataType.INT16, access=AccessMode.READ,
            gain=0.01, unit="°C",
        )
        # Raw 0xFFF6 = 65526 => should be -10
        result = client._decode_registers([0xFFF6], reg)
        assert result == -10

    def test_decode_uint32(self, client):
        reg = _make_register(
            address=288, name="burner_starts", description="Brennerstarts",
            data_type=DataType.UINT32, access=AccessMode.READ,
            register_count=2,
        )
        # High word: 0x0001, Low word: 0x86A0 => 100000
        result = client._decode_registers([0x0001, 0x86A0], reg)
        assert result == 100000

    def test_decode_uint8_from_register(self, client):
        reg = _make_register(
            address=272, name="power_actual", description="Ist-Leistung",
            data_type=DataType.UINT8, access=AccessMode.READ,
            gain=1.0, unit="%",
        )
        # Register value 0x0048 => UINT8 from LSB = 72
        result = client._decode_registers([0x0048], reg)
        assert result == 72

    def test_decode_enum8(self, client):
        reg = next(r for r in APPLIANCE_REGISTERS if r.name == "season_mode")
        result = client._decode_registers([0x0003], reg)
        assert result == 3  # decode returns raw, enum resolution happens in read_register

    @pytest.mark.parametrize(
        ("raw", "expected"),
        [
            (0x00FF, -1),
            (0x0080, -128),
            (0x017F, 127),
            (0xFFFF, -1),
            (0x0000, 0),
            (0x0100, 0),
        ],
    )
    def test_decode_int8_from_low_byte(self, client, raw, expected):
        reg = _make_register(
            address=1, name="signed_byte", description="Vorzeichenbehaftetes Byte",
            data_type=DataType.INT8, access=AccessMode.READ,
        )
        assert client._decode_registers([raw], reg) == expected

    @pytest.mark.asyncio
    async def test_read_int8_invalid_sentinel_returns_none(self, client):
        reg = _make_register(
            address=1, name="signed_byte", description="Vorzeichenbehaftetes Byte",
            data_type=DataType.INT8, access=AccessMode.READ,
        )
        response = _make_response(0x0080)
        client._client.read_holding_registers = AsyncMock(return_value=response)

        assert await client.read_register(reg) is None


class TestClientReadRegister:
    """Test full read_register flow with mocked Modbus responses."""

    @pytest.mark.asyncio
    async def test_read_temperature(self, client):
        mock_response = MagicMock()
        mock_response.isError.return_value = False
        mock_response.registers = [4500]  # 45.00 °C
        client._client.read_holding_registers = AsyncMock(return_value=mock_response)

        reg = _make_register(
            address=400, name="flow_temperature", description="Vorlauftemperatur",
            data_type=DataType.INT16, access=AccessMode.READ,
            gain=0.01, unit="°C",
        )
        result = await client.read_register(reg)
        assert result == 45.0

    @pytest.mark.asyncio
    async def test_read_negative_temperature(self, client):
        mock_response = MagicMock()
        mock_response.isError.return_value = False
        mock_response.registers = [0xFF9C]  # -100 raw => -1.00 °C
        client._client.read_holding_registers = AsyncMock(return_value=mock_response)

        reg = _make_register(
            address=384, name="outside_temperature", description="Außentemperatur",
            data_type=DataType.INT16, access=AccessMode.READ,
            gain=0.01, unit="°C",
        )
        result = await client.read_register(reg)
        assert result == -1.0

    @pytest.mark.asyncio
    async def test_read_invalid_value_returns_none(self, client):
        mock_response = MagicMock()
        mock_response.isError.return_value = False
        mock_response.registers = [0x8000]  # INT16 invalid sentinel
        client._client.read_holding_registers = AsyncMock(return_value=mock_response)

        reg = _make_register(
            address=384, name="outside_temperature", description="Außentemperatur",
            data_type=DataType.INT16, access=AccessMode.READ,
            gain=0.01, unit="°C",
        )
        result = await client.read_register(reg)
        assert result is None

    @pytest.mark.asyncio
    async def test_read_enum_value(self, client):
        mock_response = MagicMock()
        mock_response.isError.return_value = False
        mock_response.registers = [0x0001]  # service_required = "required"
        client._client.read_holding_registers = AsyncMock(return_value=mock_response)

        reg = next(r for r in MAINTENANCE_REGISTERS if r.name == "service_required")
        result = await client.read_register(reg)
        assert result == "required"
        assert reg.enum_label_for(result, "de") == "Ja"

    @pytest.mark.asyncio
    async def test_defined_enum_0xff_takes_precedence_over_invalid_sentinel(self, client):
        mock_response = MagicMock()
        mock_response.isError.return_value = False
        mock_response.registers = [255]
        client._client.read_holding_registers = AsyncMock(return_value=mock_response)

        reg = next(
            r for r in MAIN_CONTROLLER_REGISTERS if r.name == "appliance_error_priority"
        )
        assert await client.read_register(reg) == "no_error"
        assert reg.enum_label_for("no_error", "en") == "No error"
        assert reg.enum_label_for("no_error", "de") == "Kein Fehler"

    @pytest.mark.asyncio
    async def test_undefined_enum_0xff_still_returns_none(self, client):
        mock_response = MagicMock()
        mock_response.isError.return_value = False
        mock_response.registers = [255]
        client._client.read_holding_registers = AsyncMock(return_value=mock_response)

        reg = next(r for r in APPLIANCE_REGISTERS if r.name == "force_summer_mode")
        assert await client.read_register(reg) is None

    @pytest.mark.asyncio
    async def test_read_uint32_counter(self, client):
        mock_response = MagicMock()
        mock_response.isError.return_value = False
        mock_response.registers = [0x0000, 0x2710]  # 10000
        client._client.read_holding_registers = AsyncMock(return_value=mock_response)

        reg = _make_register(
            address=288, name="burner_starts", description="Brennerstarts",
            data_type=DataType.UINT32, access=AccessMode.READ,
            register_count=2,
        )
        result = await client.read_register(reg)
        assert result == 10000

    @pytest.mark.asyncio
    async def test_read_water_pressure(self, client):
        mock_response = MagicMock()
        mock_response.isError.return_value = False
        mock_response.registers = [0x0012]  # 18 raw => 1.8 bar
        client._client.read_holding_registers = AsyncMock(return_value=mock_response)

        reg = _make_register(
            address=409, name="water_pressure", description="Wasserdruck",
            data_type=DataType.UINT8, access=AccessMode.READ,
            gain=0.1, unit="bar",
        )
        result = await client.read_register(reg)
        assert result == 1.8


class TestSemanticReadRetries:
    """Retry only semantically invalid enum or bitfield responses."""

    @pytest.mark.asyncio
    async def test_short_response_is_reread(self, client):
        reg = next(
            r for r in MAIN_CONTROLLER_REGISTERS if r.name == "main_controller_burner_starts"
        )
        client._client.read_holding_registers = AsyncMock(
            side_effect=[
                _make_response(0x0001),
                _make_response(0x0000, 0x2710),
            ]
        )

        assert await client.read_register(reg) == 10000
        assert client._client.read_holding_registers.await_count == 2

    @pytest.mark.asyncio
    async def test_too_long_response_is_reread(self, client):
        reg = next(
            r for r in MAIN_CONTROLLER_REGISTERS if r.name == "main_controller_burner_starts"
        )
        client._client.read_holding_registers = AsyncMock(
            side_effect=[
                _make_response(0x0001, 0x0002, 0x0003),
                _make_response(0x0000, 0x2710),
            ]
        )

        assert await client.read_register(reg) == 10000
        assert client._client.read_holding_registers.await_count == 2

    @pytest.mark.asyncio
    async def test_persistently_wrong_length_raises_connection_error(self, client):
        reg = next(
            r for r in MAIN_CONTROLLER_REGISTERS if r.name == "main_controller_burner_starts"
        )
        client._client.read_holding_registers = AsyncMock(
            return_value=_make_response(0x0001)
        )

        with pytest.raises(ConnectionError, match="expected 2 register"):
            await client.read_register(reg)
        assert client._client.read_holding_registers.await_count == 3

    @pytest.mark.asyncio
    async def test_invalid_enum_value_is_reread(self, client):
        reg = next(r for r in get_zone_registers(2) if r.name == "zone2_heating_demand")
        client._client.read_holding_registers = AsyncMock(
            side_effect=[_make_response(82), _make_response(1)]
        )

        assert await client.read_register(reg) == "on"
        assert client._client.read_holding_registers.await_count == 2

    @pytest.mark.asyncio
    async def test_persistently_invalid_enum_returns_unknown_after_all_attempts(self, client):
        reg = next(r for r in get_zone_registers(2) if r.name == "zone2_heating_demand")
        client._client.read_holding_registers = AsyncMock(
            return_value=_make_response(82)
        )

        assert await client.read_register(reg) == "unknown(82)"
        assert client._client.read_holding_registers.await_count == 3

    @pytest.mark.asyncio
    async def test_invalid_bitfield_value_is_reread(self, client):
        reg = next(
            r for r in MAIN_CONTROLLER_REGISTERS if r.name == "appliance_status_1"
        )
        client._client.read_holding_registers = AsyncMock(
            side_effect=[_make_response(5490), _make_response(33)]
        )

        assert await client.read_register(reg) == 33
        assert client._client.read_holding_registers.await_count == 2

    @pytest.mark.asyncio
    async def test_persistently_invalid_bitfield_returns_raw_after_all_attempts(self, client):
        reg = next(
            r for r in MAIN_CONTROLLER_REGISTERS if r.name == "appliance_status_1"
        )
        client._client.read_holding_registers = AsyncMock(
            return_value=_make_response(5490)
        )

        assert await client.read_register(reg) == 5490
        assert client._client.read_holding_registers.await_count == 3

    @pytest.mark.asyncio
    async def test_valid_value_is_read_once(self, client):
        reg = next(
            r for r in MAIN_CONTROLLER_REGISTERS if r.name == "appliance_status_1"
        )
        client._client.read_holding_registers = AsyncMock(
            return_value=_make_response(33)
        )

        assert await client.read_register(reg) == 33
        assert client._client.read_holding_registers.await_count == 1

    @pytest.mark.asyncio
    async def test_inactive_value_is_not_treated_as_semantic_error(self, client):
        reg = next(r for r in APPLIANCE_REGISTERS if r.name == "cooling_enabled")
        client._client.read_holding_registers = AsyncMock(
            return_value=_make_response(0xFF)
        )

        assert await client.read_register(reg) is INACTIVE
        assert client._client.read_holding_registers.await_count == 1

    @pytest.mark.asyncio
    async def test_attempts_can_be_limited(self, client):
        client.read_attempts = 1
        reg = next(r for r in get_zone_registers(2) if r.name == "zone2_heating_demand")
        client._client.read_holding_registers = AsyncMock(
            return_value=_make_response(82)
        )

        assert await client.read_register(reg) == "unknown(82)"
        assert client._client.read_holding_registers.await_count == 1

    def test_read_retry_options_are_validated(self):
        with patch("remeha_modbus.client.AsyncModbusTcpClient"):
            with pytest.raises(ValueError, match="read_attempts"):
                RemehaModbusClient("host", read_attempts=0)
            with pytest.raises(ValueError, match="read_retry_delay"):
                RemehaModbusClient("host", read_retry_delay=-1)


class TestClientWriteRegister:
    """Test write operations."""

    @pytest.mark.asyncio
    async def test_write_temperature_setpoint(self, client):
        mock_response = MagicMock()
        mock_response.isError.return_value = False
        client._client.write_register = AsyncMock(return_value=mock_response)

        reg = _make_register(
            address=257, name="temperature_setpoint", description="Temperatursollwert",
            data_type=DataType.INT16, access=AccessMode.READ_WRITE,
            gain=0.01, unit="°C",
        )
        # Write 55.0 °C => raw value 5500
        await client.write_register(reg, 55.0)

        client._client.write_register.assert_called_once_with(
            address=257, value=5500, device_id=1,
        )

    @pytest.mark.asyncio
    async def test_write_read_only_raises(self, client):
        reg = _make_register(
            address=400, name="flow_temperature", description="Vorlauftemperatur",
            data_type=DataType.INT16, access=AccessMode.READ,
            gain=0.01, unit="°C",
        )
        with pytest.raises(ValueError, match="read-only"):
            await client.write_register(reg, 50.0)

    @pytest.mark.asyncio
    async def test_write_enum_value(self, client):
        mock_response = MagicMock()
        mock_response.isError.return_value = False
        client._client.write_register = AsyncMock(return_value=mock_response)

        reg = next(r for r in APPLIANCE_REGISTERS if r.name == "ch_enabled")
        await client.write_register(reg, 1)

        client._client.write_register.assert_called_once_with(
            address=500, value=1, device_id=1,
        )


class TestDecodeBitfield:
    """Test bitfield decoding."""

    def test_single_bit_set(self):
        from remeha_modbus.registers import decode_bitfield
        reg = _make_register(
            address=279, name="appliance_status_1", description="Gerätestatus 1",
            data_type=DataType.UINT16, access=AccessMode.READ,
            bit_definitions={0: "flame", 1: "heat_pump", 5: "maintenance_required"},
        )
        assert decode_bitfield(reg, 1) == "flame"

    def test_multiple_bits_set(self):
        from remeha_modbus.registers import decode_bitfield
        reg = _make_register(
            address=279, name="appliance_status_1", description="Gerätestatus 1",
            data_type=DataType.UINT16, access=AccessMode.READ,
            bit_definitions={0: "flame", 5: "maintenance_required"},
        )
        # 33 = 0b00100001 => Bit0 + Bit5
        assert decode_bitfield(reg, 33) == "flame, maintenance_required"

    def test_no_bits_set(self):
        from remeha_modbus.registers import decode_bitfield
        reg = _make_register(
            address=276, name="producer_request", description="Erzeuger-Anforderung",
            data_type=DataType.UINT8, access=AccessMode.READ,
            bit_definitions={0: "frost_protection", 1: "frost_protection_pump_only"},
        )
        assert decode_bitfield(reg, 0) == ""

    def test_undefined_bit_shows_bit_number(self):
        from remeha_modbus.registers import decode_bitfield
        reg = _make_register(
            address=279, name="appliance_status_1", description="Gerätestatus 1",
            data_type=DataType.UINT16, access=AccessMode.READ,
            bit_definitions={0: "flame"},
        )
        # 3 = 0b11 => Bit0 defined, Bit1 undefined
        assert decode_bitfield(reg, 3) == "flame, Bit1"

    def test_no_bit_definitions_returns_empty(self):
        from remeha_modbus.registers import decode_bitfield
        reg = _make_register(
            address=272, name="power_actual", description="Ist-Leistung",
            data_type=DataType.UINT8, access=AccessMode.READ,
        )
        assert decode_bitfield(reg, 42) == ""


class TestLocalization:
    """Test the bilingual register metadata."""

    def test_supported_languages(self):
        assert SUPPORTED_LANGUAGES == ("en", "de")

    def test_every_register_has_label_and_description_in_all_languages(self):
        registers = [
            *DEVICE_INFO_REGISTERS,
            *ALL_REGISTERS,
            *BOARD_INFO_REGISTERS_TEMPLATE,
            *ZONE_REGISTERS_TEMPLATE,
        ]
        for reg in registers:
            for language in SUPPORTED_LANGUAGES:
                assert reg.label.get(language), f"{reg.name}: missing label ({language})"
                assert reg.description.get(language), (
                    f"{reg.name}: missing description ({language})"
                )

    def test_technical_names_are_stable_identifiers(self):
        registers = [
            *DEVICE_INFO_REGISTERS,
            *ALL_REGISTERS,
            *BOARD_INFO_REGISTERS_TEMPLATE,
            *ZONE_REGISTERS_TEMPLATE,
        ]
        for reg in registers:
            assert reg.name.isidentifier()
            assert reg.name == reg.name.lower()

    def test_localized_text_and_locale_fallbacks(self):
        text = {"en": "Flow temperature", "de": "Vorlauftemperatur"}
        assert localized_text(text) == "Flow temperature"
        assert localized_text(text, "de") == "Vorlauftemperatur"
        assert localized_text(text, "de-DE") == "Vorlauftemperatur"
        assert localized_text(text, "de_DE") == "Vorlauftemperatur"
        assert localized_text(text, "fr") == "Flow temperature"

    def test_label_and_description_helpers(self):
        reg = next(r for r in APPLIANCE_REGISTERS if r.name == "outside_temperature")
        assert reg.label_for("en") == "Outside temperature"
        assert reg.label_for("de") == "Außentemperatur"
        assert reg.description_for("en") == "Outside temperature measurement"
        assert reg.description_for("de") == "Außentemperaturmessung"

    def test_missing_translation_is_rejected(self):
        with pytest.raises(ValueError, match="missing for de"):
            RegisterDefinition(
                address=1,
                name="test_register",
                label={"en": "Test register"},
                description={"en": "Test", "de": "Test"},
                data_type=DataType.UINT16,
                access=AccessMode.READ,
            )

    def test_template_instances_carry_both_languages(self):
        zone = next(r for r in get_zone_registers(2) if r.name == "zone2_zone_mode")
        assert zone.label_for("en") == "Zone mode"
        assert zone.label_for("de") == "Kreismodus"
        assert zone.description_for("en") == "Zone 2: Mode of the zone"
        assert zone.description_for("de") == "Zone 2: Modus des Kreises"

        board = next(r for r in get_board_registers(3) if r.name == "board3_article_number")
        assert board.label_for("en") == "Article number"
        assert board.label_for("de") == "Artikelnummer"
        assert board.description_for("en") == "Article number (instance 3)"
        assert board.description_for("de") == "Artikelnummer (Instanz 3)"


class TestEnumDefinitions:
    """Test stable enum technical names and localized enum labels."""

    def test_every_enum_value_has_name_and_all_languages(self):
        registers = [
            *DEVICE_INFO_REGISTERS,
            *ALL_REGISTERS,
            *BOARD_INFO_REGISTERS_TEMPLATE,
            *ZONE_REGISTERS_TEMPLATE,
        ]
        for reg in registers:
            names = set()
            for raw_value, enum_value in (reg.enum_values or {}).items():
                assert isinstance(enum_value, EnumValueDefinition)
                assert enum_value.name.isidentifier()
                assert enum_value.name == enum_value.name.lower()
                assert enum_value.name not in names, (
                    f"{reg.name}: duplicate enum name {enum_value.name!r}"
                )
                names.add(enum_value.name)
                for language in SUPPORTED_LANGUAGES:
                    assert enum_value.label.get(language), (
                        f"{reg.name}[{raw_value}]: missing enum label ({language})"
                    )

    def test_enum_technical_names_are_stable(self):
        reg = next(r for r in MAIN_CONTROLLER_REGISTERS if r.name == "algorithm_type")
        assert {
            raw_value: enum_value.name
            for raw_value, enum_value in reg.enum_values.items()
        } == {
            0: "both",
            1: "power",
            2: "temperature",
            3: "none",
        }
        service = next(
            r for r in MAINTENANCE_REGISTERS if r.name == "service_required"
        )
        assert service.enum_name_for(0) == "not_required"
        assert service.enum_name_for(1) == "required"

    def test_enum_label_for(self):
        reg = next(r for r in MAIN_CONTROLLER_REGISTERS if r.name == "algorithm_type")
        assert reg.enum_label_for(0) == "both"
        assert reg.enum_label_for(0, "de") == "beide"
        assert reg.enum_label_for(0, "de-DE") == "beide"
        assert reg.enum_label_for(0, "fr") == "both"
        assert reg.enum_label_for("power", "de") == "Leistung"
        assert reg.enum_label_for(99, "de") == "unknown(99)"

    def test_enum_name_and_raw_value_lookup(self):
        reg = next(r for r in MAIN_CONTROLLER_REGISTERS if r.name == "algorithm_type")
        assert reg.enum_name_for(1) == "power"
        assert reg.enum_value_for_name("power") == 1
        assert reg.enum_name_for(99) is None
        assert reg.enum_value_for_name("unknown") is None

    def test_service_notification_zero_is_no_notification(self):
        reg = next(
            r for r in MAINTENANCE_REGISTERS if r.name == "service_notification"
        )
        assert reg.enum_name_for(0) == "none"
        assert reg.enum_label_for(0, "en") == "No notification"
        assert reg.enum_label_for(0, "de") == "Keine Meldung"
        assert reg.enum_value_for_name("none") == 0
        assert reg.enum_name_for(5) == "d"
        assert reg.enum_label_for(5, "en") == "D"
        assert reg.enum_label_for(5, "de") == "D"
        assert set(reg.enum_values) == {0, 1, 2, 3, 4, 5}

    def test_error_priority_1_255_is_no_error(self):
        reg = next(r for r in MAINTENANCE_REGISTERS if r.name == "error_priority_1")
        assert reg.enum_name_for(255) == "no_error"
        assert reg.enum_label_for(255, "en") == "No error"
        assert reg.enum_label_for(255, "de") == "Kein Fehler"
        assert reg.enum_value_for_name("no_error") == 255

    def test_appliance_status_codes(self):
        reg = next(r for r in APPLIANCE_REGISTERS if r.name == "appliance_status")
        assert set(reg.enum_values) == {
            0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13,
            15, 16, 17, 18, 19, 20, 21, 22, 23, 24, 200, 254,
        }
        assert reg.enum_name_for(3) == "generator_ch"
        assert reg.enum_label_for(3, "en") == "Generator CH"
        assert reg.enum_label_for(3, "de") == "Erzeuger HZG"
        assert reg.enum_name_for(8) == "controlled_stop"
        assert reg.enum_label_for(8, "en") == "Controlled Stop"
        assert reg.enum_label_for(8, "de") == "Regelabschaltung"
        assert reg.enum_name_for(254) == "unknown"
        assert reg.enum_name_for(14) is None

    def test_appliance_sub_status_codes(self):
        reg = next(
            r for r in APPLIANCE_REGISTERS if r.name == "appliance_sub_status"
        )
        assert len(reg.enum_values) == 89
        assert reg.enum_name_for(1) == "anti_cycling"
        assert reg.enum_label_for(1, "en") == "AntiCycling"
        assert reg.enum_label_for(1, "de") == "Pausenzeit"
        assert reg.enum_name_for(2) == "close_hydraulic_valve"
        assert reg.enum_name_for(3) == "close_pump"
        assert reg.enum_name_for(30) == "normal_int_setpoint"
        assert reg.enum_label_for(30, "en") == "Normal Int.Setpoint"
        assert reg.enum_label_for(30, "de") == "Interner Sollwert"
        assert reg.enum_name_for(37) == "stabilization_time"
        assert reg.enum_label_for(37, "de") == "Stabilisierungszeit"
        assert reg.enum_name_for(254) == "state_unknown"
        assert reg.enum_name_for(255) == "su_out_of_resets_wait_1hr"
        assert reg.enum_name_for(5) is None

    @pytest.mark.asyncio
    async def test_read_register_returns_technical_enum_name(self, client):
        mock_response = MagicMock()
        mock_response.isError.return_value = False
        client._client.read_holding_registers = AsyncMock(return_value=mock_response)

        reg = next(r for r in MAIN_CONTROLLER_REGISTERS if r.name == "algorithm_type")
        mock_response.registers = [1]
        assert await client.read_register(reg) == "power"
        assert reg.enum_label_for("power", "de") == "Leistung"

        mock_response.registers = [99]
        assert await client.read_register(reg) == "unknown(99)"

    @pytest.mark.asyncio
    async def test_group_reads_return_technical_enum_names(self, client):
        def zero_response(address, count=1, device_id=1, **_kwargs):
            response = MagicMock()
            response.isError.return_value = False
            response.registers = [0] * count
            return response

        client._client.read_holding_registers = AsyncMock(side_effect=zero_response)

        assert (await client.read_main_controller())["algorithm_type"] == "both"
        assert (await client.read_appliance())["force_summer_mode"] == "off"
        assert (await client.read_maintenance())["service_required"] == "not_required"
        assert (await client.read_system_discovery())["cascade_active"] == "not_cascaded"
        zone = await client.read_zone(1)
        assert zone["zone1_zone_type"] == "not_present"
        all_data = await client.read_all_sensors()
        assert all_data["algorithm_type"] == "both"
        device_info = await client.read_device_info()
        assert "board_1" in device_info

    @pytest.mark.asyncio
    async def test_write_enum_by_technical_name(self, client):
        mock_response = MagicMock()
        mock_response.isError.return_value = False
        client._client.write_register = AsyncMock(return_value=mock_response)

        reg = next(r for r in APPLIANCE_REGISTERS if r.name == "ch_enabled")
        await client.write_register(reg, "on")
        client._client.write_register.assert_called_once_with(
            address=500, value=1, device_id=1,
        )

    @pytest.mark.asyncio
    async def test_write_enum_unknown_name_raises(self, client):
        reg = next(r for r in APPLIANCE_REGISTERS if r.name == "ch_enabled")
        with pytest.raises(ValueError, match="Unknown enum value"):
            await client.write_register(reg, "maybe")


class TestBitDefinitions:
    """Test stable bitfield flag names and localized labels."""

    def test_every_bit_has_name_and_all_languages(self):
        registers = [
            *DEVICE_INFO_REGISTERS,
            *ALL_REGISTERS,
            *BOARD_INFO_REGISTERS_TEMPLATE,
            *ZONE_REGISTERS_TEMPLATE,
        ]
        for reg in registers:
            names = set()
            for bit, bit_value in (reg.bit_definitions or {}).items():
                assert isinstance(bit_value, BitDefinition)
                assert bit_value.name.isidentifier()
                assert bit_value.name == bit_value.name.lower()
                assert bit_value.name not in names, (
                    f"{reg.name}: duplicate bit name {bit_value.name!r}"
                )
                names.add(bit_value.name)
                for language in SUPPORTED_LANGUAGES:
                    assert bit_value.label.get(language), (
                        f"{reg.name}[{bit}]: missing bit label ({language})"
                    )

    def test_bit_name_and_localized_label(self):
        reg = next(
            r for r in MAIN_CONTROLLER_REGISTERS if r.name == "appliance_status_1"
        )
        assert reg.bit_definitions[0].name == "flame"
        assert reg.bit_definitions[0].label == {"en": "Flame", "de": "Flamme"}

    def test_producer_status_uses_newer_manual_bit_meanings(self):
        reg = next(
            r for r in MAIN_CONTROLLER_REGISTERS if r.name == "producer_status"
        )
        assert {bit: value.name for bit, value in reg.bit_definitions.items()} == {
            0: "direct_zones_allowed",
            1: "mixing_circuits_allowed",
            2: "all_valves_open_pump_running",
            3: "manual_heat_demand_active",
            4: "cooling_allowed",
            5: "dhw_circuits_allowed",
            6: "heat_engine_active",
            7: "padding",
        }
        assert decode_bitfield(reg, 35) == (
            "direct_zones_allowed, mixing_circuits_allowed, dhw_circuits_allowed"
        )
        assert decode_bitfield(reg, 99) == (
            "direct_zones_allowed, mixing_circuits_allowed, "
            "dhw_circuits_allowed, heat_engine_active"
        )
        assert reg.bit_definitions[6].label == {
            "en": "Heat engine active",
            "de": "Brennereinheit aktiv",
        }
        assert decode_bitfield(reg, 35, "de") == (
            "Ungemischte Kreise freigegeben, Mischerkreise freigegeben, "
            "TWW-Kreise freigegeben"
        )

    def test_decode_bitfield_returns_technical_names_by_default(self):
        reg = next(
            r for r in MAIN_CONTROLLER_REGISTERS if r.name == "appliance_status_1"
        )
        assert decode_bitfield(reg, 1) == "flame"
        assert decode_bitfield(reg, 3) == "flame, heat_pump"

    def test_decode_bitfield_localized_labels(self):
        reg = next(
            r for r in MAIN_CONTROLLER_REGISTERS if r.name == "appliance_status_1"
        )
        assert decode_bitfield(reg, 1, "en") == "Flame"
        assert decode_bitfield(reg, 1, "de") == "Flamme"
        assert decode_bitfield(reg, 1, "de-DE") == "Flamme"
        assert decode_bitfield(reg, 1, "fr") == "Flame"
        assert decode_bitfield(reg, 0, "de") == ""


class TestPackageLayout:
    """Test the public package facade after splitting the register catalog."""

    def test_register_package_reexports_its_public_api(self):
        import remeha_modbus.registers as registers

        for name in registers.__all__:
            assert hasattr(registers, name), f"missing re-export: {name}"

    def test_register_submodules_are_importable(self):
        from remeha_modbus.registers import (
            accessors,
            appliance,
            boards,
            device_info,
            main_controller,
            maintenance,
            models,
            system_discovery,
            zones,
        )

        assert models.RegisterDefinition is RegisterDefinition
        assert appliance.APPLIANCE_REGISTERS is APPLIANCE_REGISTERS
        assert main_controller.MAIN_CONTROLLER_REGISTERS is MAIN_CONTROLLER_REGISTERS
        assert maintenance.MAINTENANCE_REGISTERS is MAINTENANCE_REGISTERS
        assert device_info.DEVICE_INFO_REGISTERS is DEVICE_INFO_REGISTERS
        assert system_discovery.SYSTEM_DISCOVERY_REGISTERS is SYSTEM_DISCOVERY_REGISTERS
        assert boards.BOARD_INFO_REGISTERS_TEMPLATE is BOARD_INFO_REGISTERS_TEMPLATE
        assert zones.ZONE_REGISTERS_TEMPLATE is ZONE_REGISTERS_TEMPLATE
        assert accessors.get_board_registers is get_board_registers
        assert accessors.get_zone_registers is get_zone_registers


class TestZoneRoomSetpointScaling:
    """Regression tests for the room temperature setpoint scaling."""

    @pytest.mark.asyncio
    @pytest.mark.parametrize(
        ("zone_number", "address", "raw_value", "expected"),
        [
            (1, 650, 160, 16.0),
            (2, 1162, 220, 22.0),
        ],
    )
    async def test_zone_room_setpoint_scales_by_tenths(
        self,
        client,
        zone_number,
        address,
        raw_value,
        expected,
    ):
        reg = next(
            r
            for r in get_zone_registers(zone_number)
            if r.name == f"zone{zone_number}_zone_room_setpoint_1"
        )
        assert reg.address == address
        assert reg.gain == 0.1

        mock_response = MagicMock()
        mock_response.isError.return_value = False
        mock_response.registers = [raw_value]
        client._client.read_holding_registers = AsyncMock(return_value=mock_response)

        assert await client.read_register(reg) == expected

    def test_other_zone_temperature_gains_are_unchanged(self):
        zones = get_zone_registers(1)
        flow_setpoint = next(r for r in zones if r.name == "zone1_zone_flow_setpoint")
        dhw_comfort = next(
            r for r in zones if r.name == "zone1_zone_dhw_comfort_setpoint"
        )
        assert flow_setpoint.gain == 0.01
        assert dhw_comfort.gain == 0.01


class TestZoneRuntimeRegisters:
    """Tests for the newly mapped zone runtime values."""

    def test_zone_mode_matches_current_manual(self):
        reg = next(r for r in get_zone_registers(1) if r.name == "zone1_zone_mode")
        assert reg.address == 649
        assert {v: e.name for v, e in reg.enum_values.items()} == {
            0: "scheduling",
            1: "manual",
            2: "off",
        }
        assert reg.enum_label_for(0, "en") == "Scheduling"
        assert reg.enum_label_for(0, "de") == "Zeitprogramm"
        assert reg.enum_label_for(2, "en") == "Off"
        assert reg.enum_label_for(2, "de") == "Aus"
        # zone_function also has a time-program value; it is unrelated here.
        function = next(r for r in get_zone_registers(1) if r.name == "zone1_zone_function")
        assert function.enum_name_for(8) == "time_program"

    def test_runtime_addresses_and_scaling(self):
        zone1 = {r.name: r for r in get_zone_registers(1)}
        zone2 = {r.name: r for r in get_zone_registers(2)}

        assert zone1["zone1_flow_temperature"].address == 1100
        assert zone1["zone1_current_flow_setpoint"].address == 1101
        assert zone1["zone1_heating_demand"].address == 1106
        assert zone1["zone1_current_activity"].address == 1107
        assert zone1["zone1_current_operating_mode"].address == 1108
        assert zone1["zone1_current_heating_mode"].address == 1109
        assert zone1["zone1_pump_running"].address == 1110
        assert zone1["zone1_pump_run_hours"].address == 1115
        assert zone1["zone1_pump_starts"].address == 1117

        assert zone2["zone2_pump_running"].address == 1622
        assert zone2["zone2_pump_run_hours"].address == 1627
        assert zone2["zone2_pump_starts"].address == 1629
        assert zone2["zone2_flow_temperature"].address == 1612
        assert zone2["zone2_current_flow_setpoint"].address == 1613
        assert zone2["zone2_current_operating_mode"].address == 1620

        flow_temperature = zone1["zone1_flow_temperature"]
        assert flow_temperature.data_type == DataType.INT16
        assert flow_temperature.gain == 0.01
        assert flow_temperature.unit == "°C"
        assert flow_temperature.inactive_values == (-1,)
        flow_setpoint = zone1["zone1_current_flow_setpoint"]
        assert flow_setpoint.gain == 0.01
        assert flow_setpoint.unit == "°C"
        hours = zone2["zone2_pump_run_hours"]
        assert hours.register_count == 2
        assert hours.gain == 1.0
        assert hours.unit == "h"
        assert zone2["zone2_pump_starts"].register_count == 2
        assert zone2["zone2_pump_starts"].gain == 1.0
        assert zone2["zone2_pump_starts"].unit == ""

    @pytest.mark.asyncio
    @pytest.mark.parametrize(
        ("zone_number", "raw_value", "expected"),
        [
            (1, 0xFFFF, INACTIVE),  # INT16 -1
            (2, 0x8000, None),      # documented INT16 invalid sentinel
            (2, 4200, 42.0),
        ],
    )
    async def test_flow_temperature_handles_sentinels_and_scaling(
        self, client, zone_number, raw_value, expected
    ):
        reg = next(
            r
            for r in get_zone_registers(zone_number)
            if r.name == f"zone{zone_number}_flow_temperature"
        )
        mock_response = MagicMock()
        mock_response.isError.return_value = False
        mock_response.registers = [raw_value]
        client._client.read_holding_registers = AsyncMock(return_value=mock_response)

        result = await client.read_register(reg)
        if expected is None:
            assert result is None
        elif expected is INACTIVE:
            assert result is INACTIVE
        else:
            assert result == expected

    def test_runtime_enum_meanings(self):
        zone1 = {r.name: r for r in get_zone_registers(1)}
        activity = zone1["zone1_current_activity"]
        assert activity.enum_name_for(0) == "off"
        assert activity.enum_name_for(1) == "eco"
        assert activity.enum_name_for(2) == "comfort"
        assert activity.enum_name_for(3) == "anti_legionella"
        assert activity.enum_label_for(2, "de") == "Komfort"
        assert activity.enum_label_for(3, "de") == "Anti-Legionellen"

        operating_mode = zone1["zone1_current_operating_mode"]
        assert operating_mode.enum_name_for(0) == "scheduling"
        assert operating_mode.enum_name_for(1) == "manual"
        assert operating_mode.enum_name_for(2) == "off"
        assert operating_mode.enum_name_for(3) == "temporary"
        assert operating_mode.enum_label_for(0, "de") == "Zeitprogramm"
        assert operating_mode.enum_label_for(3, "de") == "Temporär"

        mode = zone1["zone1_current_heating_mode"]
        assert mode.enum_name_for(0) == "standby"
        assert mode.enum_name_for(1) == "heating"
        assert mode.enum_name_for(2) == "cooling"

    @pytest.mark.asyncio
    @pytest.mark.parametrize(
        ("zone_number", "raw_value", "expected"),
        [(1, 4200, 42.0), (2, 6050, 60.5)],
    )
    async def test_current_flow_setpoint_scaling(
        self, client, zone_number, raw_value, expected
    ):
        reg = next(
            r
            for r in get_zone_registers(zone_number)
            if r.name == f"zone{zone_number}_current_flow_setpoint"
        )
        mock_response = MagicMock()
        mock_response.isError.return_value = False
        mock_response.registers = [raw_value]
        client._client.read_holding_registers = AsyncMock(return_value=mock_response)

        assert await client.read_register(reg) == expected

    def test_absent_zone1_pump_values_are_marked_inactive(self):
        zone1 = {r.name: r for r in get_zone_registers(1)}
        assert zone1["zone1_pump_running"].inactive_values == (0xFF,)
        assert zone1["zone1_pump_run_hours"].inactive_values == (0xFFFFFFFF,)
        assert zone1["zone1_pump_starts"].inactive_values == (0xFFFFFFFF,)

    @pytest.mark.asyncio
    async def test_zone1_absent_pump_reads_as_inactive(self, client):
        reg = next(
            r for r in get_zone_registers(1) if r.name == "zone1_pump_run_hours"
        )
        mock_response = MagicMock()
        mock_response.isError.return_value = False
        mock_response.registers = [0xFFFF, 0xFFFF]
        client._client.read_holding_registers = AsyncMock(return_value=mock_response)

        assert await client.read_register(reg) is INACTIVE


class TestAppliancePowerScaling:
    """Regression tests for the relative appliance power scaling."""

    @pytest.mark.asyncio
    async def test_appliance_power_actual_is_integer_percent(self, client):
        reg = next(
            r for r in APPLIANCE_REGISTERS if r.name == "appliance_power_actual"
        )
        assert reg.gain == 1.0
        assert reg.unit == "%"

        mock_response = MagicMock()
        mock_response.isError.return_value = False
        mock_response.registers = [48]
        client._client.read_holding_registers = AsyncMock(return_value=mock_response)

        assert await client.read_register(reg) == 48


class TestIonisationCurrentScaling:
    """Regression tests for the ionisation current scaling."""

    @pytest.mark.asyncio
    @pytest.mark.parametrize(
        ("raw_value", "expected"),
        [(0, 0.0), (61, 6.1), (250, 25.0)],
    )
    async def test_ionisation_current_uses_tenths_of_a_microamp(
        self, client, raw_value, expected
    ):
        reg = next(r for r in APPLIANCE_REGISTERS if r.name == "ionisation_current")
        assert reg.gain == 0.1
        assert reg.unit == "µA"

        mock_response = MagicMock()
        mock_response.isError.return_value = False
        mock_response.registers = [raw_value]
        client._client.read_holding_registers = AsyncMock(return_value=mock_response)

        assert await client.read_register(reg) == expected


class TestServiceHourScaling:
    """Regression tests for the two-hour resolution of service hour counters."""

    @pytest.mark.asyncio
    @pytest.mark.parametrize(
        ("registers", "name", "raw_value", "expected"),
        [
            (MAIN_CONTROLLER_REGISTERS, "main_controller_service_burning_hours", 7438, 14876.0),
            (MAINTENANCE_REGISTERS, "maintenance_service_burning_hours", 7438, 14876.0),
            (MAINTENANCE_REGISTERS, "service_operating_hours", 17229, 34458.0),
            (MAINTENANCE_REGISTERS, "service_operating_hours", 65534, 131068.0),
        ],
    )
    async def test_service_hours_use_two_hour_steps(
        self, client, registers, name, raw_value, expected
    ):
        reg = next(r for r in registers if r.name == name)
        assert reg.gain == 2.0
        assert reg.unit == "h"

        mock_response = MagicMock()
        mock_response.isError.return_value = False
        mock_response.registers = [raw_value]
        client._client.read_holding_registers = AsyncMock(return_value=mock_response)

        assert await client.read_register(reg) == expected


class TestBackupHeaterCounters:
    """Provisional definitions for the legacy auxiliary-heater counters."""

    @pytest.mark.parametrize(
        ("name", "address", "unit"),
        [
            ("main_controller_backup1_starts", 295, ""),
            ("main_controller_backup1_hours", 297, "h"),
            ("main_controller_backup2_starts", 299, ""),
            ("main_controller_backup2_hours", 301, "h"),
        ],
    )
    def test_backup_counter_definitions(self, name, address, unit):
        reg = next(r for r in MAIN_CONTROLLER_REGISTERS if r.name == name)
        assert reg.address == address
        assert reg.data_type == DataType.UINT32
        assert reg.register_count == 2
        assert reg.gain == 1.0
        assert reg.unit == unit
        assert reg.inactive_values == (0xFFFFFFFF,)

    @pytest.mark.asyncio
    @pytest.mark.parametrize(
        "name",
        [
            "main_controller_backup1_starts",
            "main_controller_backup1_hours",
            "main_controller_backup2_starts",
            "main_controller_backup2_hours",
        ],
    )
    async def test_backup_counters_report_inactive_sentinel(self, client, name):
        reg = next(r for r in MAIN_CONTROLLER_REGISTERS if r.name == name)
        mock_response = MagicMock()
        mock_response.isError.return_value = False
        mock_response.registers = [0xFFFF, 0xFFFF]
        client._client.read_holding_registers = AsyncMock(return_value=mock_response)

        assert await client.read_register(reg) is INACTIVE


class TestMainControllerServiceBurnerStarts:
    """Test the service burner-start counter in the main-controller block."""

    @pytest.mark.asyncio
    async def test_main_controller_service_burner_starts(self, client):
        reg = next(
            r
            for r in MAIN_CONTROLLER_REGISTERS
            if r.name == "main_controller_service_burner_starts"
        )
        assert reg.address == 293
        assert reg.data_type == DataType.UINT32
        assert reg.register_count == 2
        assert reg.gain == 1.0
        assert reg.unit == ""

        mock_response = MagicMock()
        mock_response.isError.return_value = False
        mock_response.registers = [0x0000, 0xB173]
        client._client.read_holding_registers = AsyncMock(return_value=mock_response)

        assert await client.read_register(reg) == 45427


class TestTotalOperatingHours:
    """Test total appliance operating-hour counter."""

    @pytest.mark.asyncio
    async def test_total_operating_hours(self, client):
        reg = next(
            r
            for r in MAIN_CONTROLLER_REGISTERS
            if r.name == "appliance_total_operating_hours"
        )
        assert reg.address == 303
        assert reg.data_type == DataType.UINT32
        assert reg.register_count == 2
        assert reg.gain == 1.0
        assert reg.unit == "h"

        mock_response = MagicMock()
        mock_response.isError.return_value = False
        mock_response.registers = [0x0000, 0xB60D]
        client._client.read_holding_registers = AsyncMock(return_value=mock_response)

        assert await client.read_register(reg) == 46605


class TestServiceBurnerStarts:
    """Test the UINT32 counter for burner starts since last service."""

    @pytest.mark.asyncio
    async def test_service_burner_starts(self, client):
        reg = next(
            r for r in MAINTENANCE_REGISTERS if r.name == "service_burner_starts"
        )
        assert reg.address == 516
        assert reg.data_type == DataType.UINT32
        assert reg.register_count == 2
        assert reg.gain == 1.0
        assert reg.unit == ""

        mock_response = MagicMock()
        mock_response.isError.return_value = False
        mock_response.registers = [0x0000, 0xB173]
        client._client.read_holding_registers = AsyncMock(return_value=mock_response)

        assert await client.read_register(reg) == 45427


class TestRegisterSpecificInactiveValues:
    """Regression tests for additional register-specific inactive raw values."""

    @pytest.mark.asyncio
    @pytest.mark.parametrize(
        "name",
        ["heat_pump_flow_temperature", "heat_pump_return_temperature"],
    )
    async def test_heat_pump_temperatures_treat_minus_one_as_inactive(self, client, name):
        reg = next(r for r in APPLIANCE_REGISTERS if r.name == name)
        assert reg.inactive_values == (-1,)

        mock_response = MagicMock()
        mock_response.isError.return_value = False
        mock_response.registers = [0xFFFF]  # decodes to -1 for INT16
        client._client.read_holding_registers = AsyncMock(return_value=mock_response)

        assert await client.read_register(reg) is INACTIVE

    @pytest.mark.asyncio
    async def test_flow_rate_treats_uint16_max_as_inactive(self, client):
        reg = next(r for r in APPLIANCE_REGISTERS if r.name == "flow_rate")
        assert reg.inactive_values == (0xFFFF,)

        mock_response = MagicMock()
        mock_response.isError.return_value = False
        mock_response.registers = [0xFFFF]
        client._client.read_holding_registers = AsyncMock(return_value=mock_response)

        assert await client.read_register(reg) is INACTIVE

    @pytest.mark.asyncio
    async def test_cooling_enabled_treats_0xff_as_inactive(self, client):
        reg = next(r for r in APPLIANCE_REGISTERS if r.name == "cooling_enabled")
        assert reg.inactive_values == (0xFF,)

        mock_response = MagicMock()
        mock_response.isError.return_value = False
        client._client.read_holding_registers = AsyncMock(return_value=mock_response)

        mock_response.registers = [0xFF]
        assert await client.read_register(reg) is INACTIVE
        mock_response.registers = [0]
        assert await client.read_register(reg) == "off"

    @pytest.mark.asyncio
    async def test_cooling_energy_consumption_treats_uint32_max_as_inactive(self, client):
        reg = next(
            r for r in APPLIANCE_REGISTERS if r.name == "cooling_energy_consumption"
        )
        assert reg.inactive_values == (0xFFFFFFFF,)

        mock_response = MagicMock()
        mock_response.isError.return_value = False
        client._client.read_holding_registers = AsyncMock(return_value=mock_response)

        mock_response.registers = [0xFFFF, 0xFFFF]
        assert await client.read_register(reg) is INACTIVE
        mock_response.registers = [0, 0]
        assert await client.read_register(reg) == 0

    @pytest.mark.asyncio
    async def test_minus_one_remains_valid_for_outside_temperature(self, client):
        reg = next(r for r in APPLIANCE_REGISTERS if r.name == "outside_temperature")
        assert reg.inactive_values == ()

        mock_response = MagicMock()
        mock_response.isError.return_value = False
        mock_response.registers = [0xFFFF]  # -1 -> -0.01 °C at gain 0.01
        client._client.read_holding_registers = AsyncMock(return_value=mock_response)

        assert await client.read_register(reg) == -0.01

    def test_inactive_values_must_be_a_tuple(self):
        with pytest.raises(TypeError, match="inactive_values"):
            _make_register(
                address=1,
                name="test_register",
                data_type=DataType.INT16,
                access=AccessMode.READ,
                inactive_values=[-1],
            )


class TestDeviceNotAvailableValues:
    """Regression tests for device-specific error-code states."""

    @pytest.mark.asyncio
    @pytest.mark.parametrize(
        ("registers", "name"),
        [
            (MAIN_CONTROLLER_REGISTERS, "appliance_error"),
            (MAINTENANCE_REGISTERS, "current_error_1"),
        ],
    )
    async def test_fffe_returns_device_not_available_sentinel(
        self, client, registers, name
    ):
        reg = next(r for r in registers if r.name == name)
        assert reg.device_not_available_values == (0xFFFE,)

        mock_response = MagicMock()
        mock_response.isError.return_value = False
        client._client.read_holding_registers = AsyncMock(return_value=mock_response)

        mock_response.registers = [0xFFFE]
        assert await client.read_register(reg) is DEVICE_NOT_AVAILABLE
        assert repr(DEVICE_NOT_AVAILABLE) == "DEVICE_NOT_AVAILABLE"

        # Existing semantics remain unchanged.
        mock_response.registers = [0xFFFF]
        assert await client.read_register(reg) is None
        mock_response.registers = [0x1234]
        assert await client.read_register(reg) == 0x1234

    def test_device_not_available_values_must_be_a_tuple(self):
        with pytest.raises(TypeError, match="device_not_available_values"):
            _make_register(
                address=1,
                name="test_register",
                data_type=DataType.UINT16,
                access=AccessMode.READ,
                device_not_available_values=[0xFFFE],
            )


class TestMaintenanceErrorInstances:
    """Coverage for all ten error-code instances."""

    @pytest.mark.parametrize("instance", range(1, 11))
    def test_error_instance_addresses_and_types(self, instance):
        by_name = {r.name: r for r in MAINTENANCE_REGISTERS}
        code = by_name[f"current_error_{instance}"]
        priority = by_name[f"error_priority_{instance}"]
        expected_address = 532 + (instance - 1) * 2

        assert code.address == expected_address
        assert priority.address == expected_address + 1
        assert code.data_type == DataType.UINT16
        assert priority.data_type == DataType.ENUM8
        assert code.device_not_available_values == (0xFFFE,)
        assert priority.enum_name_for(0) == "lockout"
        assert priority.enum_name_for(3) == "blocking"
        assert priority.enum_name_for(6) == "warning"
        assert priority.enum_name_for(255) == "no_error"
        assert code.label_for("de") == f"Fehlercode {instance}"
        assert priority.label_for("en") == f"Error priority {instance}"
