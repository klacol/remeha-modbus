# remeha_modbus

"""Python library for accessing Remeha heating systems via Modbus TCP (GTW-08 gateway)."""

from .registers import (
    DEFAULT_LANGUAGE,
    SUPPORTED_LANGUAGES,
    BitDefinition,
    DataType,
    EnumValueDefinition,
    RegisterDefinition,
    decode_bitfield,
    localized_text,
)
from .client import DEVICE_NOT_AVAILABLE, INACTIVE, NOT_SUPPORTED, RemehaModbusClient

__all__ = [
    "DEFAULT_LANGUAGE",
    "DEVICE_NOT_AVAILABLE",
    "INACTIVE",
    "NOT_SUPPORTED",
    "SUPPORTED_LANGUAGES",
    "BitDefinition",
    "DataType",
    "EnumValueDefinition",
    "RegisterDefinition",
    "RemehaModbusClient",
    "decode_bitfield",
    "localized_text",
]
