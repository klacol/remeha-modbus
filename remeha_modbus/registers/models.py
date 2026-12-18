# -*- coding: utf-8 -*-
"""Core data models, localization helpers and value decoding for register definitions."""

from collections.abc import Mapping
from dataclasses import dataclass
from enum import Enum, IntEnum


class DataType(Enum):
    """Supported data types on the Remeha L-Bus."""
    UINT8 = "uint8"
    UINT16 = "uint16"
    UINT32 = "uint32"
    INT8 = "int8"
    INT16 = "int16"
    INT32 = "int32"
    ENUM8 = "enum8"
    BOOL8 = "b8"
    VISIBLE_STRING = "visible_string"
    OCTET_STRING = "octet_string"


class AccessMode(Enum):
    """Register access mode."""
    READ = "read"
    READ_WRITE = "read_write"


SUPPORTED_LANGUAGES: tuple[str, ...] = ("en", "de")


DEFAULT_LANGUAGE = "en"


LocalizedText = dict[str, str]


def localized_text(text: Mapping[str, str], language: str = DEFAULT_LANGUAGE) -> str:
    """Return a localized text, falling back to the base language or English.

    Locale tags such as ``de-DE`` or ``de_DE`` are matched by their base language.
    """
    normalized = (language or DEFAULT_LANGUAGE).lower().replace("_", "-")
    for candidate in (normalized, normalized.split("-", 1)[0], DEFAULT_LANGUAGE):
        if candidate in text:
            return text[candidate]
    raise KeyError(
        f"No localized text for language {language!r}; "
        f"default language {DEFAULT_LANGUAGE!r} is missing"
    )


def _text(en: str, de: str) -> LocalizedText:
    """Build the translation mapping for an English/German text."""
    return {"en": en, "de": de}


@dataclass(frozen=True)
class EnumValueDefinition:
    """One enum value: a stable technical name and localized display labels."""

    name: str
    label: LocalizedText


def _enum(name: str, en: str, de: str) -> EnumValueDefinition:
    """Build an enum value definition with a stable name and its labels."""
    return EnumValueDefinition(name=name, label=_text(en, de))


@dataclass(frozen=True)
class BitDefinition:
    """One bitfield flag: a stable technical name and localized display labels."""

    name: str
    label: LocalizedText


def _bit(name: str, en: str, de: str) -> BitDefinition:
    """Build a bitfield flag definition with a stable name and its labels."""
    return BitDefinition(name=name, label=_text(en, de))


def _validate_localized_text(owner: str, field: str, texts: LocalizedText) -> None:
    """Validate a localized text mapping for all supported languages."""
    if not isinstance(texts, Mapping):
        raise TypeError(f"{owner}: {field} must be a mapping of language to text")
    missing = [lang for lang in SUPPORTED_LANGUAGES if not texts.get(lang)]
    if missing:
        raise ValueError(f"{owner}: {field} is missing for {', '.join(missing)}")


@dataclass
class RegisterDefinition:
    """Definition of a single Modbus register or register group.

    ``name`` is the stable technical identifier and is never translated.
    ``label`` is the short display name and ``description`` the longer
    explanation; both are mappings from language code to text.
    ``inactive_values`` lists additional decoded raw values that mark a reading
    as inactive for this register only, before scaling is applied.
    ``device_not_available_values`` lists decoded raw values that mark a
    device-related reading as not available.
    """
    address: int
    name: str
    label: LocalizedText
    description: LocalizedText
    data_type: DataType
    access: AccessMode
    gain: float = 1.0        # Multiplier to convert raw value to real value
    unit: str = ""
    register_count: int = 1  # Number of 16-bit registers this value spans
    enum_values: dict[int, EnumValueDefinition] | None = None  # For ENUM8 types
    bit_definitions: dict[int, BitDefinition] | None = None  # For bitfield types
    inactive_values: tuple[int, ...] = ()  # Additional decoded raw inactive values
    device_not_available_values: tuple[int, ...] = ()

    def __post_init__(self) -> None:
        if not isinstance(self.inactive_values, tuple):
            raise TypeError(
                f"{self.name}: inactive_values must be a tuple of decoded raw integers"
            )
        if not isinstance(self.device_not_available_values, tuple):
            raise TypeError(
                f"{self.name}: device_not_available_values must be a tuple of "
                "decoded raw integers"
            )
        for field_name in ("label", "description"):
            _validate_localized_text(
                self.name, field_name, getattr(self, field_name)
            )
        if self.enum_values is not None:
            seen_names: set[str] = set()
            for raw_value, enum_value in self.enum_values.items():
                if not isinstance(enum_value, EnumValueDefinition):
                    raise TypeError(
                        f"{self.name}: enum value {raw_value} must be an "
                        "EnumValueDefinition"
                    )
                if not enum_value.name.isidentifier() or enum_value.name != enum_value.name.lower():
                    raise ValueError(
                        f"{self.name}: enum value {raw_value} needs a lowercase "
                        f"technical identifier, got {enum_value.name!r}"
                    )
                if enum_value.name in seen_names:
                    raise ValueError(
                        f"{self.name}: duplicate enum technical name "
                        f"{enum_value.name!r}"
                    )
                seen_names.add(enum_value.name)
                _validate_localized_text(
                    self.name, f"enum value {raw_value} label", enum_value.label
                )
        if self.bit_definitions is not None:
            seen_bit_names: set[str] = set()
            for bit, bit_value in self.bit_definitions.items():
                if not isinstance(bit_value, BitDefinition):
                    raise TypeError(
                        f"{self.name}: bit {bit} must be a BitDefinition"
                    )
                if (
                    not bit_value.name.isidentifier()
                    or bit_value.name != bit_value.name.lower()
                ):
                    raise ValueError(
                        f"{self.name}: bit {bit} needs a lowercase technical "
                        f"identifier, got {bit_value.name!r}"
                    )
                if bit_value.name in seen_bit_names:
                    raise ValueError(
                        f"{self.name}: duplicate bit technical name "
                        f"{bit_value.name!r}"
                    )
                seen_bit_names.add(bit_value.name)
                _validate_localized_text(
                    self.name, f"bit {bit} label", bit_value.label
                )

    def label_for(self, language: str = DEFAULT_LANGUAGE) -> str:
        """Return the short display name in ``language``."""
        return localized_text(self.label, language)

    def description_for(self, language: str = DEFAULT_LANGUAGE) -> str:
        """Return the description in ``language``."""
        return localized_text(self.description, language)

    def enum_name_for(self, value: int) -> str | None:
        """Return the stable technical enum name for a raw value."""
        if self.enum_values is None:
            return None
        enum_value = self.enum_values.get(value)
        return enum_value.name if enum_value is not None else None

    def enum_value_for_name(self, name: str) -> int | None:
        """Return the raw value for a stable technical enum name."""
        if self.enum_values is None:
            return None
        for raw_value, enum_value in self.enum_values.items():
            if enum_value.name == name:
                return raw_value
        return None

    def enum_label_for(
        self,
        value: int | str,
        language: str = DEFAULT_LANGUAGE,
    ) -> str:
        """Return the localized label of an enum value or technical name."""
        enum_value = None
        if self.enum_values is not None:
            if isinstance(value, str):
                enum_value = next(
                    (e for e in self.enum_values.values() if e.name == value), None
                )
            else:
                enum_value = self.enum_values.get(value)
        if enum_value is None:
            return f"unknown({value})"
        return localized_text(enum_value.label, language)


def decode_bitfield(
    register: RegisterDefinition,
    value: int,
    language: str | None = None,
) -> str:
    """Decode a bitfield value to a comma-separated string of active flags.

    Without ``language`` the stable technical flag names are returned. With a
    language, the localized display labels are returned instead.
    """
    if register.bit_definitions is None:
        return ""
    active = []
    for bit in range(16):
        if value & (1 << bit):
            definition = register.bit_definitions.get(bit)
            if definition is None:
                active.append(f"Bit{bit}")
            elif language is None:
                active.append(definition.name)
            else:
                active.append(localized_text(definition.label, language))
    return ", ".join(active)


INVALID_VALUES = {
    DataType.UINT8: 0xFF,
    DataType.UINT16: 0xFFFF,
    DataType.UINT32: 0xFFFFFFFF,
    DataType.INT8: -128,
    DataType.INT16: -32768,
    DataType.INT32: -2147483648,
    DataType.ENUM8: 0xFF,
}
