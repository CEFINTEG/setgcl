#
# -*- mode: python; coding: utf-8 -*-
# SPDX-License-Identifier: BSD-2-Clause
#
# Copyright (c) 2026 National Institute of Advanced Industrial Science and Technology (AIST)
# This file is distributed under the two-clause BSD license.
# For the full text of the license, see the LICENSE file in the project root directory.
# このファイルは2条項BSDライセンスの下で配布されています。
# ライセンス全文はプロジェクト直下の LICENSE を参照してください。
#
# OpenAI's ChatGPT partially generated this code.
# Author has modified some parts.
# OpenAIのChatGPTがこのコードの一部を生成しました。
# 著者が修正している部分があります。

"""setgcl.configurationの設定読込および検証処理を試験する。"""

from __future__ import annotations

from typing import Any, Dict, Sequence

import json
import pathlib

import pytest

from setgcl import configuration
from setgcl.model import (
    DeviceProfile,
    InterfaceConfig,
    InterfaceGroupConfig,
    QueueConfig,
    ResolvedConfig,
    UserConfig,
)


VALID_PROFILE: Dict[str, Any] = {
    "version": 1,
    "device": {
        "name": "intel-i225-lm",
        "vendor": "Intel Corporation",
        "model": "Ethernet Controller I225-LM",
    },
    "taprio": {
        "num_tc": 4,
        "map": [3, 3, 3, 3, 2, 1, 0, 0, 3, 3, 3, 3, 3, 3, 3, 3],
        "queues": [
            {"count": 1, "offset": 0},
            {"count": 1, "offset": 1},
            {"count": 1, "offset": 2},
            {"count": 1, "offset": 3},
        ],
        "flags": 2,
    },
    "stab": {
        "mtu": 2048,
        "tsize": 128,
        "overhead": 24,
        "linklayer": "ethernet",
    },
}


def _write_yaml(path: pathlib.Path, text: str) -> None:
    """試験用YAMLファイルをUTF-8で作成する。

    Args:
        path (pathlib.Path): 作成するファイルパスである。
        text (str): 書き込むYAML文字列である。

    Examples:
        >>> # pytestのtmp_pathを必要とするため関数単体の実行例は省略する。
    """
    _written_size: int = path.write_text(text, encoding="utf-8")


def _valid_user_settings() -> Dict[str, Any]:
    """意味検証に使用できる最小利用者設定を生成する。

    Returns:
        Dict[str, Any]: Version 1の最小利用者設定である。

    Examples:
        >>> _valid_user_settings()["interface_groups"][0]["interfaces"][0]["name"]
        'tsnnic0'
    """
    settings: Dict[str, Any] = {
        "version": 1,
        "interface_groups": [
            {
                "name": "group-a",
                "interfaces": [
                    {"name": "tsnnic0"},
                ],
            }
        ],
    }
    return settings


def _profile_copy() -> Dict[str, Any]:
    """試験ごとに独立したNICデバイスプロファイルを生成する。

    Returns:
        Dict[str, Any]: 変更可能なprofile複製である。

    Examples:
        >>> _profile_copy()["taprio"]["num_tc"]
        4
    """
    profile: Dict[str, Any] = json.loads(json.dumps(VALID_PROFILE))
    return profile


def _device_profile(name: str = "intel-i225-lm") -> DeviceProfile:
    """指定名を持つ試験用DeviceProfileを生成する。

    Args:
        name (str): profile識別名である。

    Returns:
        DeviceProfile: 検証済み試験用profileである。

    Examples:
        >>> _device_profile("test-profile").device.name
        'test-profile'
    """
    settings: Dict[str, Any] = _profile_copy()
    device: Dict[str, Any] = settings["device"]
    device["name"] = name
    profile: DeviceProfile = configuration.create_device_profile(settings)
    return profile


def _set_path_value(
    settings: Dict[str, Any],
    path: Sequence[Any],
    value: Any,
) -> None:
    """辞書とリストからなる試験設定の指定位置を更新する。

    Args:
        settings (Dict[str, Any]): 更新対象の設定である。
        path (Sequence[Any]): 文字列キーと整数indexからなる更新位置である。
        value (Any): 設定する値である。

    Examples:
        >>> settings = {"a": [{"b": 1}]}
        >>> _set_path_value(settings, ("a", 0, "b"), 2)
        >>> settings["a"][0]["b"]
        2
    """
    current: Any = settings
    part: Any
    for part in path[:-1]:
        if isinstance(part, int):
            assert isinstance(current, list)
            current = current[part]
        else:
            assert isinstance(current, dict)
            current = current[part]
    last_part: Any = path[-1]
    if isinstance(last_part, int):
        assert isinstance(current, list)
        current[last_part] = value
    else:
        assert isinstance(current, dict)
        current[last_part] = value


def test_schema_resources_are_valid_draft7() -> None:
    """2種類のSchema資源がDraft 7として読み込めることを確認する。"""
    user_schema: Dict[str, Any] = configuration.load_user_configuration_schema()
    profile_schema: Dict[str, Any] = configuration.load_device_profile_schema()
    assert user_schema["$schema"] == "http://json-schema.org/draft-07/schema#"
    assert profile_schema["$schema"] == "http://json-schema.org/draft-07/schema#"


def test_load_minimal_user_configuration(tmp_path: pathlib.Path) -> None:
    """必須項目だけの利用者設定をSchema検証できることを確認する。"""
    path: pathlib.Path = tmp_path / "setgcl.yaml"
    _write_yaml(
        path,
        "version: 1\n"
        "interface_groups:\n"
        "  - name: group-a\n"
        "    interfaces:\n"
        "      - name: tsnnic0\n",
    )
    settings: Dict[str, Any] = configuration.load_and_validate_user_configuration(
        str(path)
    )
    assert settings["interface_groups"][0]["interfaces"][0]["name"] == "tsnnic0"


def test_schema_error_reports_unknown_property_location(
    tmp_path: pathlib.Path,
) -> None:
    """未知項目のSchema違反にYAML行番号が含まれることを確認する。"""
    path: pathlib.Path = tmp_path / "setgcl.yaml"
    _write_yaml(
        path,
        "version: 1\n"
        "interface_groups:\n"
        "  - name: group-a\n"
        "    interfaces:\n"
        "      - name: tsnnic0\n"
        "    unknown_value: 1\n",
    )
    with pytest.raises(configuration.ConfigurationError) as exc_info:
        configuration.load_and_validate_user_configuration(str(path))
    message: str = str(exc_info.value)
    assert f"{path}:6:5" in message
    assert "unknown_value" in message


def test_multiple_yaml_documents_are_rejected(tmp_path: pathlib.Path) -> None:
    """1ファイルに複数YAML文書がある場合に拒否することを確認する。"""
    path: pathlib.Path = tmp_path / "setgcl.yaml"
    _write_yaml(path, "version: 1\n---\nversion: 1\n")
    with pytest.raises(configuration.ConfigurationError, match="exactly one"):
        configuration.load_configuration_document(str(path))


def test_yaml_11_boolean_literal_is_rejected(tmp_path: pathlib.Path) -> None:
    """YAML 1.1拡張真偽値表記を拒否することを確認する。"""
    path: pathlib.Path = tmp_path / "setgcl.yaml"
    _write_yaml(
        path,
        "version: on\n"
        "interface_groups:\n"
        "  - name: group-a\n"
        "    interfaces:\n"
        "      - name: tsnnic0\n",
    )
    with pytest.raises(configuration.ConfigurationError, match="true or false"):
        configuration.load_configuration_document(str(path))


def test_group_defaults_are_applied_independently() -> None:
    """各グループへ既定値を個別適用しschedule全体を置換することを確認する。"""
    settings: Dict[str, Any] = configuration.create_user_effective_settings(
        {
            "version": 1,
            "interface_groups": [
                {
                    "name": "group-a",
                    "interfaces": [{"name": "tsnnic0"}],
                    "taprio": {
                        "schedule": [
                            {
                                "open_traffic_classes": [],
                                "interval_ns": 100,
                            }
                        ]
                    },
                },
                {
                    "name": "group-b",
                    "interfaces": [{"name": "tsnnic1"}],
                    "execution": {"max_attempts": 5},
                },
            ],
        }
    )
    groups: list[Dict[str, Any]] = settings["interface_groups"]
    assert groups[0]["taprio"]["schedule"] == [
        {"open_traffic_classes": [], "interval_ns": 100}
    ]
    assert groups[0]["execution"]["max_attempts"] == 3
    assert len(groups[1]["taprio"]["schedule"]) == 3
    assert groups[1]["execution"]["max_attempts"] == 5


def test_create_user_config_uses_group_defaults() -> None:
    """最小利用者設定からグループ単位の既定GCLと実行条件を生成することを確認する。"""
    config: UserConfig = configuration.create_user_config(_valid_user_settings())
    group: InterfaceGroupConfig = config.interface_groups[0]
    assert group.interfaces[0].name == "tsnnic0"
    assert group.interfaces[0].device_profile is None
    assert group.taprio.base_time_ns == 0
    assert len(group.taprio.schedule) == 3
    assert group.execution.command_timeout_seconds == 5.0
    assert group.execution.max_attempts == 3
    assert group.execution.retry_interval_seconds == 1.0


@pytest.mark.parametrize(
    ("field_path", "invalid_value", "message"),
    [
        (("version",), 2, "version must be 1"),
        (("interface_groups",), [], "interface_groups must contain at least one"),
        (
            ("interface_groups", 0, "name"),
            "",
            "interface_groups.0.name must be a non-empty string",
        ),
        (
            ("interface_groups", 0, "interfaces"),
            [],
            "interfaces must contain at least one",
        ),
        (
            ("interface_groups", 0, "interfaces", 0, "name"),
            "",
            "interfaces.0.name must be a non-empty string",
        ),
        (
            ("interface_groups", 0, "taprio", "base_time_ns"),
            -1,
            "base_time_ns must be at least 0",
        ),
        (
            ("interface_groups", 0, "taprio", "base_time_ns"),
            configuration.TAPRIO_BASE_TIME_MAX_NS + 1,
            "base_time_ns must be at most",
        ),
        (
            ("interface_groups", 0, "taprio", "schedule"),
            [],
            "schedule must contain at least one",
        ),
        (
            (
                "interface_groups",
                0,
                "taprio",
                "schedule",
                0,
                "open_traffic_classes",
            ),
            [0, 0],
            "must not contain duplicates",
        ),
        (
            (
                "interface_groups",
                0,
                "taprio",
                "schedule",
                0,
                "open_traffic_classes",
            ),
            [-1],
            "greater than or equal to 0",
        ),
        (
            ("interface_groups", 0, "taprio", "schedule", 0, "interval_ns"),
            0,
            "interval_ns must be at least 1",
        ),
        (
            ("interface_groups", 0, "taprio", "schedule", 0, "interval_ns"),
            configuration.TAPRIO_INTERVAL_MAX_NS + 1,
            "interval_ns must be at most",
        ),
        (
            ("interface_groups", 0, "execution", "command_timeout_seconds"),
            0.0,
            "command_timeout_seconds must be greater than 0",
        ),
        (
            ("interface_groups", 0, "execution", "max_attempts"),
            0,
            "max_attempts must be at least 1",
        ),
        (
            ("interface_groups", 0, "execution", "retry_interval_seconds"),
            -0.1,
            "retry_interval_seconds must be at least 0",
        ),
        (
            ("interface_groups", 0, "execution", "max_attempts"),
            True,
            "max_attempts must be an integer",
        ),
    ],
)
def test_user_semantic_validation_rejects_invalid_values(
    field_path: Sequence[Any],
    invalid_value: Any,
    message: str,
) -> None:
    """利用者設定の各意味制約違反を拒否することを確認する。"""
    settings: Dict[str, Any] = configuration.create_user_effective_settings(
        _valid_user_settings()
    )
    _set_path_value(settings, field_path, invalid_value)
    with pytest.raises(configuration.ConfigurationError, match=message):
        configuration.validate_user_effective_settings(settings)


def test_user_semantic_validation_accepts_taprio_numeric_field_limits() -> None:
    """base-timeとintervalのTAPRIO属性上限値を利用者設定として受理することを確認する。"""
    settings: Dict[str, Any] = configuration.create_user_effective_settings(
        _valid_user_settings()
    )
    taprio: Dict[str, Any] = settings["interface_groups"][0]["taprio"]
    taprio["base_time_ns"] = configuration.TAPRIO_BASE_TIME_MAX_NS
    taprio["schedule"] = [
        {
            "open_traffic_classes": [0],
            "interval_ns": configuration.TAPRIO_INTERVAL_MAX_NS,
        }
    ]
    configuration.validate_user_effective_settings(settings)


def test_duplicate_interface_group_names_are_rejected() -> None:
    """インターフェースグループ名の重複を拒否することを確認する。"""
    settings: Dict[str, Any] = _valid_user_settings()
    settings["interface_groups"].append(
        {"name": "group-a", "interfaces": [{"name": "tsnnic1"}]}
    )
    effective: Dict[str, Any] = configuration.create_user_effective_settings(settings)
    with pytest.raises(configuration.ConfigurationError, match="duplicates interface group"):
        configuration.validate_user_effective_settings(effective)


def test_duplicate_interface_names_across_groups_are_rejected() -> None:
    """異なるグループ間を含むNIC名の重複を拒否することを確認する。"""
    settings: Dict[str, Any] = _valid_user_settings()
    settings["interface_groups"].append(
        {"name": "group-b", "interfaces": [{"name": "tsnnic0"}]}
    )
    effective: Dict[str, Any] = configuration.create_user_effective_settings(settings)
    with pytest.raises(configuration.ConfigurationError, match="duplicates interface name"):
        configuration.validate_user_effective_settings(effective)


def test_device_profile_and_file_are_mutually_exclusive() -> None:
    """同一NICで標準profileとprofileファイルの同時指定を拒否することを確認する。"""
    settings: Dict[str, Any] = _valid_user_settings()
    interface: Dict[str, Any] = settings["interface_groups"][0]["interfaces"][0]
    interface["device_profile"] = "intel-i225-lm"
    interface["device_profile_file"] = "/tmp/custom.yaml"
    effective: Dict[str, Any] = configuration.create_user_effective_settings(settings)
    with pytest.raises(configuration.ConfigurationError, match="must not specify both"):
        configuration.validate_user_effective_settings(effective)


def test_empty_device_profile_name_is_rejected() -> None:
    """空の標準profile名を拒否することを確認する。"""
    settings: Dict[str, Any] = _valid_user_settings()
    interface: Dict[str, Any] = settings["interface_groups"][0]["interfaces"][0]
    interface["device_profile"] = ""
    effective: Dict[str, Any] = configuration.create_user_effective_settings(settings)
    with pytest.raises(configuration.ConfigurationError, match="device_profile must be"):
        configuration.validate_user_effective_settings(effective)


def test_device_profile_schema_requires_complete_profile(
    tmp_path: pathlib.Path,
) -> None:
    """NICデバイスプロファイルの必須構造欠落をSchemaで拒否することを確認する。"""
    path: pathlib.Path = tmp_path / "profile.yaml"
    _write_yaml(path, "version: 1\ndevice: {}\n")
    with pytest.raises(configuration.ConfigurationError) as exc_info:
        configuration.load_and_validate_device_profile(str(path))
    message: str = str(exc_info.value)
    assert "taprio" in message
    assert "stab" in message


def test_create_device_profile() -> None:
    """完全なprofileを不変DeviceProfileへ変換できることを確認する。"""
    profile: DeviceProfile = configuration.create_device_profile(_profile_copy())
    assert profile.device.name == "intel-i225-lm"
    assert profile.taprio.priority_map[5] == 1
    assert profile.taprio.queues[3].offset == 3
    assert profile.stab.overhead == 24


@pytest.mark.parametrize(
    ("field_path", "invalid_value", "message"),
    [
        (("version",), 2, "version must be 1"),
        (
            ("taprio", "num_tc"),
            0,
            "num_tc must be between 1 and 16",
        ),
        (
            ("taprio", "map"),
            [0] * 15,
            "map must contain exactly 16",
        ),
        (
            ("taprio", "map"),
            [4] * 16,
            "map values must be between",
        ),
        (
            ("taprio", "queues"),
            [{"count": 1, "offset": 0}],
            "entry count must match",
        ),
        (
            ("taprio", "queues"),
            [
                {"count": 2, "offset": 0},
                {"count": 1, "offset": 1},
                {"count": 1, "offset": 2},
                {"count": 1, "offset": 3},
            ],
            "ranges must not overlap",
        ),
        (("taprio", "flags"), 0, "flags must be 2"),
        (("stab", "mtu"), 0, "mtu must be at least 1"),
        (("stab", "tsize"), 0, "tsize must be at least 1"),
        (("stab", "linklayer"), "atm", "linklayer must be ethernet"),
    ],
)
def test_device_profile_semantic_validation_rejects_invalid_values(
    field_path: Sequence[Any],
    invalid_value: Any,
    message: str,
) -> None:
    """NICデバイスプロファイルの各意味制約違反を拒否することを確認する。"""
    profile: Dict[str, Any] = _profile_copy()
    _set_path_value(profile, field_path, invalid_value)
    with pytest.raises(configuration.ConfigurationError, match=message):
        configuration.validate_device_profile_settings(profile)


def test_select_interface_configs_preserves_configuration_order() -> None:
    """全NIC選択時にグループ順とNIC記載順を維持することを確認する。"""
    settings: Dict[str, Any] = {
        "version": 1,
        "interface_groups": [
            {
                "name": "group-a",
                "interfaces": [{"name": "tsnnic0"}, {"name": "tsnnic1"}],
            },
            {
                "name": "group-b",
                "interfaces": [{"name": "tsnnic2"}],
            },
        ],
    }
    user: UserConfig = configuration.create_user_config(settings)
    selected: tuple[tuple[InterfaceGroupConfig, InterfaceConfig], ...] = (
        configuration.select_interface_configs(user, None)
    )
    assert [interface.name for _, interface in selected] == [
        "tsnnic0",
        "tsnnic1",
        "tsnnic2",
    ]


def test_select_interface_configs_selects_one_interface() -> None:
    """NIC名指定時に対象NICだけを選択することを確認する。"""
    user: UserConfig = configuration.create_user_config(_valid_user_settings())
    selected: tuple[tuple[InterfaceGroupConfig, InterfaceConfig], ...] = (
        configuration.select_interface_configs(user, "tsnnic0")
    )
    assert len(selected) == 1
    assert selected[0][1].name == "tsnnic0"


def test_select_interface_configs_rejects_unknown_interface() -> None:
    """設定に存在しないNIC名指定を拒否することを確認する。"""
    user: UserConfig = configuration.create_user_config(_valid_user_settings())
    with pytest.raises(configuration.ConfigurationError, match="is not defined"):
        configuration.select_interface_configs(user, "tsnnic9")


def test_resolve_device_profile_uses_named_profile(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """device_profile指定時に標準profile読込を使用することを確認する。"""
    expected: DeviceProfile = _device_profile("named-profile")
    requested: list[str] = []

    def fake_load_builtin(profile_name: str) -> DeviceProfile:
        """試験用標準profileを返す。"""
        requested.append(profile_name)
        return expected

    monkeypatch.setattr(configuration, "load_builtin_device_profile", fake_load_builtin)
    interface: InterfaceConfig = InterfaceConfig("tsnnic0", "named-profile", None)
    actual: DeviceProfile = configuration.resolve_device_profile(interface)
    assert actual is expected
    assert requested == ["named-profile"]


def test_resolve_device_profile_uses_profile_file(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """device_profile_file指定時に利用者profileファイル読込を使用することを確認する。"""
    expected: DeviceProfile = _device_profile("file-profile")
    requested: list[str] = []

    def fake_load_file(path_value: str) -> DeviceProfile:
        """試験用profileファイルを返す。"""
        requested.append(path_value)
        return expected

    monkeypatch.setattr(configuration, "load_device_profile_file", fake_load_file)
    interface: InterfaceConfig = InterfaceConfig(
        "tsnnic0",
        None,
        "/etc/setgcl/device-profiles/custom.yaml",
    )
    actual: DeviceProfile = configuration.resolve_device_profile(interface)
    assert actual is expected
    assert requested == ["/etc/setgcl/device-profiles/custom.yaml"]


def test_resolve_device_profile_uses_default_profile(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """profile未指定時にintel-i225-lmを使用することを確認する。"""
    expected: DeviceProfile = _device_profile("intel-i225-lm")
    requested: list[str] = []

    def fake_load_builtin(profile_name: str) -> DeviceProfile:
        """試験用標準profileを返す。"""
        requested.append(profile_name)
        return expected

    monkeypatch.setattr(configuration, "load_builtin_device_profile", fake_load_builtin)
    interface: InterfaceConfig = InterfaceConfig("tsnnic0", None, None)
    actual: DeviceProfile = configuration.resolve_device_profile(interface)
    assert actual is expected
    assert requested == ["intel-i225-lm"]


def test_configuration_compatibility_rejects_cycle_time_above_kernel_limit() -> None:
    """Linux TAPRIOが許容するcycle-time上限超過を相関検証で拒否することを確認する。"""
    user: UserConfig = configuration.create_user_config(
        {
            "version": 1,
            "interface_groups": [
                {
                    "name": "group-a",
                    "interfaces": [{"name": "tsnnic0"}],
                    "taprio": {
                        "schedule": [
                            {
                                "open_traffic_classes": [0],
                                "interval_ns": configuration.TAPRIO_CYCLE_TIME_MAX_NS,
                            },
                            {
                                "open_traffic_classes": [0],
                                "interval_ns": 1,
                            },
                        ]
                    },
                }
            ],
        }
    )
    group: InterfaceGroupConfig = user.interface_groups[0]
    profile: DeviceProfile = configuration.create_device_profile(_profile_copy())
    with pytest.raises(configuration.ConfigurationError, match="cycle-time must be at most"):
        configuration.validate_configuration_compatibility(group, profile)


def test_configuration_compatibility_accepts_cycle_time_at_kernel_limit() -> None:
    """cycle-timeがLinux TAPRIO上限値と一致する設定を受理することを確認する。"""
    user: UserConfig = configuration.create_user_config(
        {
            "version": 1,
            "interface_groups": [
                {
                    "name": "group-a",
                    "interfaces": [{"name": "tsnnic0"}],
                    "taprio": {
                        "schedule": [
                            {
                                "open_traffic_classes": [0],
                                "interval_ns": configuration.TAPRIO_CYCLE_TIME_MAX_NS,
                            }
                        ]
                    },
                }
            ],
        }
    )
    group: InterfaceGroupConfig = user.interface_groups[0]
    profile: DeviceProfile = configuration.create_device_profile(_profile_copy())
    configuration.validate_configuration_compatibility(group, profile)


def test_configuration_compatibility_rejects_out_of_range_traffic_class() -> None:
    """profileのTraffic Class範囲外GCLを相関検証で拒否することを確認する。"""
    user: UserConfig = configuration.create_user_config(
        {
            "version": 1,
            "interface_groups": [
                {
                    "name": "group-a",
                    "interfaces": [{"name": "tsnnic0"}],
                    "taprio": {
                        "schedule": [
                            {
                                "open_traffic_classes": [4],
                                "interval_ns": 100,
                            }
                        ]
                    },
                }
            ],
        }
    )
    group: InterfaceGroupConfig = user.interface_groups[0]
    profile: DeviceProfile = configuration.create_device_profile(_profile_copy())
    with pytest.raises(configuration.ConfigurationError, match="Traffic Class 4"):
        configuration.validate_configuration_compatibility(group, profile)


def test_create_resolved_config_calculates_gate_masks_and_cycle_time() -> None:
    """gate maskとcycle-timeを仕様どおり算術計算することを確認する。"""
    user: UserConfig = configuration.create_user_config(_valid_user_settings())
    group: InterfaceGroupConfig = user.interface_groups[0]
    interface: InterfaceConfig = group.interfaces[0]
    profile: DeviceProfile = configuration.create_device_profile(_profile_copy())
    resolved: ResolvedConfig = configuration.create_resolved_config(
        group,
        interface,
        profile,
    )
    assert resolved.interface == "tsnnic0"
    assert [entry.gate_mask for entry in resolved.taprio.schedule] == [3, 13, 9]
    assert resolved.taprio.cycle_time_ns == 1000000


def test_create_resolved_configs_uses_each_interface_profile_in_order(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """複数NICを記載順にprofile解決してResolvedConfigへ変換することを確認する。"""
    settings: Dict[str, Any] = {
        "version": 1,
        "interface_groups": [
            {
                "name": "group-a",
                "interfaces": [
                    {"name": "tsnnic0", "device_profile": "profile-a"},
                    {
                        "name": "tsnnic1",
                        "device_profile_file": "/tmp/profile-b.yaml",
                    },
                ],
            }
        ],
    }
    user: UserConfig = configuration.create_user_config(settings)

    def fake_resolve(interface_config: InterfaceConfig) -> DeviceProfile:
        """NIC名に対応する試験用profileを返す。"""
        return _device_profile(f"profile-for-{interface_config.name}")

    monkeypatch.setattr(configuration, "resolve_device_profile", fake_resolve)
    resolved: tuple[ResolvedConfig, ...] = configuration.create_resolved_configs(
        user,
        None,
    )
    assert [config.interface for config in resolved] == ["tsnnic0", "tsnnic1"]
    assert [config.device.name for config in resolved] == [
        "profile-for-tsnnic0",
        "profile-for-tsnnic1",
    ]


def test_unknown_builtin_profile_name_is_rejected() -> None:
    """未知の標準profile名を利用者設定異常として拒否することを確認する。"""
    with pytest.raises(configuration.ConfigurationError, match="Unknown built-in"):
        configuration.get_builtin_device_profile_path("unknown-profile")


def test_builtin_profile_content_error_is_resource_error(
    tmp_path: pathlib.Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """既知標準profileの内容不正を資源異常へ変換することを確認する。"""
    path: pathlib.Path = tmp_path / "intel-i225-lm.yaml"
    _write_yaml(path, "version: 1\n")
    monkeypatch.setattr(
        configuration,
        "get_builtin_device_profile_path",
        lambda profile_name: path,
    )
    with pytest.raises(configuration.DeviceProfileResourceError):
        configuration.load_builtin_device_profile("intel-i225-lm")


def test_distributed_user_configuration_example_is_valid() -> None:
    """配布する最小利用者設定例がSchemaと意味検証を通過することを確認する。"""
    project_root: pathlib.Path = pathlib.Path(__file__).resolve().parents[2]
    example_path: pathlib.Path = project_root / "config" / "setgcl.yaml.example"
    settings: Dict[str, Any] = configuration.load_and_validate_user_configuration(
        str(example_path)
    )
    config: UserConfig = configuration.create_user_config(settings)
    assert config.interface_groups[0].interfaces[0].name == "tsnnic0"


def test_standard_i225_lm_device_profile_matches_specification() -> None:
    """標準I225-LM profileがSchemaと構成仕様の値を満たすことを確認する。"""
    project_root: pathlib.Path = pathlib.Path(__file__).resolve().parents[2]
    profile_path: pathlib.Path = (
        project_root
        / "src"
        / "setgcl"
        / "device_profiles"
        / "intel-i225-lm.yaml"
    )
    settings: Dict[str, Any] = configuration.load_and_validate_device_profile(
        str(profile_path)
    )
    profile: DeviceProfile = configuration.create_device_profile(settings)
    assert profile.device.name == "intel-i225-lm"
    assert profile.device.vendor == "Intel Corporation"
    assert profile.device.model == "Ethernet Controller I225-LM"
    assert profile.taprio.num_tc == 4
    assert profile.taprio.priority_map == (
        3, 3, 3, 3, 2, 1, 0, 0, 3, 3, 3, 3, 3, 3, 3, 3
    )
    expected_queues: tuple[QueueConfig, ...] = (
        QueueConfig(1, 0),
        QueueConfig(1, 1),
        QueueConfig(1, 2),
        QueueConfig(1, 3),
    )
    assert profile.taprio.queues == expected_queues
    assert profile.taprio.flags == 2
    assert profile.stab.mtu == 2048
    assert profile.stab.tsize == 128
    assert profile.stab.overhead == 24
    assert profile.stab.linklayer == "ethernet"
