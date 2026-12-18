"""Tests for the observation-based appliance model hints."""

from copy import deepcopy

from remeha_modbus.device_map import KNOWN_DEVICES, identify_device


def _device_info():
    return {
        "manufacturer_code": "00040",
        "device_type_gtw08": 7688,
        "board_1": {
            "board1_device_type": 8,
            "board1_software_version": 267,
            "board1_config_table_version": 6,
            "board1_hardware_version": None,
            "board1_article_number": None,
        },
        "board_2": {
            "board2_device_type": 5123,
            "board2_software_version": 284,
            "board2_config_table_version": 0,
            "board2_hardware_version": 5,
            "board2_article_number": None,
        },
        "board_3": {
            "board3_device_type": 6410,
            "board3_software_version": 259,
            "board3_config_table_version": 1,
            "board3_hardware_version": 257,
            "board3_article_number": 7724481,
        },
        "board_4": {
            "board4_device_type": 7688,
            "board4_software_version": 256,
            "board4_config_table_version": 0,
            "board4_hardware_version": 1028,
            "board4_article_number": 7651932,
        },
    }


def test_complete_observed_fingerprint_matches_quinta_ace_65():
    assert KNOWN_DEVICES[0].model == "Remeha Quinta Ace 65 S-Control"
    assert identify_device(_device_info()) == "Remeha Quinta Ace 65 S-Control"


def test_gateway_device_type_alone_does_not_identify_an_appliance():
    assert identify_device({"device_type_gtw08": 7688}) is None
    info = _device_info()
    info["board_2"]["board2_software_version"] = 999
    assert identify_device(info) is None


def test_changed_board_software_version_breaks_the_fingerprint():
    info = _device_info()
    info["board_1"]["board1_software_version"] = 268
    assert identify_device(info) is None


def test_changed_board_configuration_table_version_breaks_the_fingerprint():
    info = _device_info()
    info["board_3"]["board3_config_table_version"] = 2
    assert identify_device(info) is None


def test_incomplete_or_missing_device_info_returns_no_match():
    info = deepcopy(_device_info())
    del info["board_4"]
    assert identify_device(info) is None
    assert identify_device({}) is None

    info = deepcopy(_device_info())
    del info["board_2"]["board2_config_table_version"]
    assert identify_device(info) is None
