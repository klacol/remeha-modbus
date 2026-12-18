# -*- coding: utf-8 -*-
"""Register definitions for the GTW-08 device information (chapter 4)."""

from .models import AccessMode, DataType, RegisterDefinition, _text


DEVICE_INFO_REGISTERS = [
    RegisterDefinition(
        address=1, name="manufacturer_code",
        label=_text("Manufacturer code", "Herstellercode"),
        description=_text("Manufacturer code (VAT code) of the device", "Herstellercode (USt-Code) des Gerätes"),
        data_type=DataType.VISIBLE_STRING, access=AccessMode.READ,
        register_count=10,
    ),
    RegisterDefinition(
        address=11, name="device_type_gtw08",
        label=_text("GTW-08 device type", "Gerätetyp GTW-08"),
        description=_text("Device type of the GTW-08 gateway", "Gerätetyp GTW-08"),
        data_type=DataType.UINT16, access=AccessMode.READ,
    ),
]
