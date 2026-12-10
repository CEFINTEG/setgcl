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

"""setgcl.cliのコマンドライン制御処理を試験する。"""

from __future__ import annotations

from typing import List, Optional, Sequence, Tuple

import argparse
import logging
import subprocess

import pytest

from setgcl import cli
from setgcl import configuration
from setgcl import setgcl as setgcl_engine
from setgcl.model import (
    DeviceIdentity,
    ExecutionConfig,
    QueueConfig,
    ResolvedConfig,
    ResolvedScheduleEntry,
    ResolvedTaprioConfig,
    StabProfile,
)


def _resolved_config(interface: str) -> ResolvedConfig:
    """指定NIC名を持つ試験用ResolvedConfigを生成する。

    Args:
        interface (str): 対象NIC名である。

    Returns:
        ResolvedConfig: CLI制御試験用の実行設定である。

    Examples:
        >>> _resolved_config("tsnnic0").interface
        'tsnnic0'
    """
    config: ResolvedConfig = ResolvedConfig(
        interface=interface,
        device=DeviceIdentity("test", "Test", "Test NIC"),
        taprio=ResolvedTaprioConfig(
            base_time_ns=0,
            cycle_time_ns=1000,
            num_tc=1,
            priority_map=(0,) * 16,
            queues=(QueueConfig(1, 0),),
            schedule=(ResolvedScheduleEntry((0,), 1, 1000),),
            flags=2,
        ),
        stab=StabProfile(2048, 128, 24, "ethernet"),
        execution=ExecutionConfig(5.0, 3, 1.0),
    )
    return config


def test_exit_code_values_match_external_specification() -> None:
    """ExitCodeが外部機能仕様で定義した終了コードと一致することを確認する。"""
    expected: dict[cli.ExitCode, int] = {
        cli.ExitCode.SUCCESS: 0,
        cli.ExitCode.CONFIGURATION_ERROR: 10,
        cli.ExitCode.INTERFACE_NOT_FOUND: 11,
        cli.ExitCode.TC_COMMAND_EXECUTION_ERROR: 20,
        cli.ExitCode.TC_COMMAND_FAILED: 21,
        cli.ExitCode.TC_COMMAND_TIMEOUT: 22,
        cli.ExitCode.INTERNAL_ERROR: 99,
        cli.ExitCode.INTERRUPTED: 130,
    }
    actual: dict[cli.ExitCode, int] = {
        exit_code: int(exit_code)
        for exit_code in cli.ExitCode
    }
    assert actual == expected


def test_build_parser_defaults_to_all_interfaces() -> None:
    """--interface省略時に全NIC選択を表すNoneとなることを確認する。"""
    parser: argparse.ArgumentParser = cli.build_parser()
    args: argparse.Namespace = parser.parse_args(["--config", "setgcl.yaml"])
    assert parser.prog == "setgcl"
    assert args.config == "setgcl.yaml"
    assert args.interface is None
    assert args.verbose is False


def test_build_parser_accepts_single_interface_and_verbose() -> None:
    """--interfaceと--verboseを同時に指定できることを確認する。"""
    parser: argparse.ArgumentParser = cli.build_parser()
    args: argparse.Namespace = parser.parse_args(
        ["--config", "setgcl.yaml", "--interface", "tsnnic1", "--verbose"]
    )
    assert args.interface == "tsnnic1"
    assert args.verbose is True


def test_build_parser_requires_config() -> None:
    """--config省略をargparseの異常として拒否することを確認する。"""
    parser: argparse.ArgumentParser = cli.build_parser()
    with pytest.raises(SystemExit) as exc_info:
        parser.parse_args([])
    assert exc_info.value.code == 2


def test_check_all_interfaces_completes_before_apply(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """全NICの存在確認をGCL適用開始前に完了することを確認する。"""
    configs: Tuple[ResolvedConfig, ...] = (
        _resolved_config("tsnnic0"),
        _resolved_config("tsnnic1"),
    )
    events: List[str] = []

    def check_interface(interface: str) -> None:
        """確認順序を記録する試験用NIC存在確認処理である。"""
        events.append(f"check:{interface}")

    def apply_gcl(
        config: ResolvedConfig,
    ) -> subprocess.CompletedProcess[str]:
        """適用順序を記録する試験用GCL適用処理である。"""
        events.append(f"apply:{config.interface}")
        result: subprocess.CompletedProcess[str] = subprocess.CompletedProcess(
            ("tc",),
            0,
            "",
            "",
        )
        return result

    monkeypatch.setattr(setgcl_engine, "check_interface_exists", check_interface)
    monkeypatch.setattr(setgcl_engine, "apply_gcl", apply_gcl)
    cli._check_all_interfaces(configs)
    cli._apply_all_configs(configs)
    assert events == [
        "check:tsnnic0",
        "check:tsnnic1",
        "apply:tsnnic0",
        "apply:tsnnic1",
    ]


def test_main_does_not_apply_when_precheck_fails(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """1 NICでも事前存在確認に失敗した場合にGCLを適用しないことを確認する。"""
    configs: Tuple[ResolvedConfig, ...] = (
        _resolved_config("tsnnic0"),
        _resolved_config("tsnnic1"),
    )
    applied: List[str] = []

    def load_configs(
        config_path: str,
        interface_name: Optional[str],
    ) -> Tuple[ResolvedConfig, ...]:
        """試験用実行設定を返す。"""
        return configs

    def check_interface(interface: str) -> None:
        """2番目のNICで不存在を通知する。"""
        if interface == "tsnnic1":
            raise setgcl_engine.InterfaceNotFoundError("missing tsnnic1")

    def apply_gcl(
        config: ResolvedConfig,
    ) -> subprocess.CompletedProcess[str]:
        """適用されたNIC名を記録する試験用処理である。"""
        applied.append(config.interface)
        result: subprocess.CompletedProcess[str] = subprocess.CompletedProcess(
            ("tc",), 0, "", ""
        )
        return result

    monkeypatch.setattr(cli, "_load_resolved_configs", load_configs)
    monkeypatch.setattr(setgcl_engine, "check_interface_exists", check_interface)
    monkeypatch.setattr(setgcl_engine, "apply_gcl", apply_gcl)
    result: int = cli.main(["--config", "setgcl.yaml"])
    assert result == int(cli.ExitCode.INTERFACE_NOT_FOUND)
    assert applied == []


def test_main_applies_selected_configs_in_order(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """全対象NICへResolvedConfigの順序でGCLを適用することを確認する。"""
    configs: Tuple[ResolvedConfig, ...] = (
        _resolved_config("tsnnic0"),
        _resolved_config("tsnnic1"),
    )
    applied: List[str] = []

    def load_configs(
        config_path: str,
        interface_name: Optional[str],
    ) -> Tuple[ResolvedConfig, ...]:
        """CLI引数と独立した試験用実行設定を返す。"""
        return configs

    def check_interface(interface: str) -> None:
        """全NICを存在するとみなす試験用処理である。"""
        return None

    def apply_gcl(
        config: ResolvedConfig,
    ) -> subprocess.CompletedProcess[str]:
        """適用されたNIC名を記録する試験用処理である。"""
        applied.append(config.interface)
        result: subprocess.CompletedProcess[str] = subprocess.CompletedProcess(
            ("tc",), 0, "", ""
        )
        return result

    monkeypatch.setattr(cli, "_load_resolved_configs", load_configs)
    monkeypatch.setattr(setgcl_engine, "check_interface_exists", check_interface)
    monkeypatch.setattr(setgcl_engine, "apply_gcl", apply_gcl)
    result: int = cli.main(["--config", "setgcl.yaml"])
    assert result == int(cli.ExitCode.SUCCESS)
    assert applied == ["tsnnic0", "tsnnic1"]


def test_main_stops_after_first_apply_error(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """適用途中の異常後に後続NICへ進まないことを確認する。"""
    configs: Tuple[ResolvedConfig, ...] = (
        _resolved_config("tsnnic0"),
        _resolved_config("tsnnic1"),
        _resolved_config("tsnnic2"),
    )
    applied: List[str] = []

    def load_configs(
        config_path: str,
        interface_name: Optional[str],
    ) -> Tuple[ResolvedConfig, ...]:
        """3 NIC分の試験用実行設定を返す。"""
        return configs

    def check_interface(interface: str) -> None:
        """全NICを存在するとみなす試験用処理である。"""
        return None

    def apply_gcl(
        config: ResolvedConfig,
    ) -> subprocess.CompletedProcess[str]:
        """2番目のNICで適用異常を通知する試験用処理である。"""
        applied.append(config.interface)
        if config.interface == "tsnnic1":
            raise setgcl_engine.TcCommandFailedError("tc failed")
        result: subprocess.CompletedProcess[str] = subprocess.CompletedProcess(
            ("tc",), 0, "", ""
        )
        return result

    monkeypatch.setattr(cli, "_load_resolved_configs", load_configs)
    monkeypatch.setattr(setgcl_engine, "check_interface_exists", check_interface)
    monkeypatch.setattr(setgcl_engine, "apply_gcl", apply_gcl)
    result: int = cli.main(["--config", "setgcl.yaml"])
    assert result == int(cli.ExitCode.TC_COMMAND_FAILED)
    assert applied == ["tsnnic0", "tsnnic1"]


def test_main_returns_configuration_error_status(
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
) -> None:
    """設定異常を運用上の異常終了として扱うことを確認する。"""
    def load_configs(
        config_path: str,
        interface_name: Optional[str],
    ) -> Tuple[ResolvedConfig, ...]:
        """利用者設定異常を送出する試験用処理である。"""
        raise configuration.ConfigurationError("invalid configuration")

    monkeypatch.setattr(cli, "_load_resolved_configs", load_configs)
    caplog.set_level(logging.ERROR, logger="setgcl")
    result: int = cli.main(["--config", "setgcl.yaml"])
    assert result == int(cli.ExitCode.CONFIGURATION_ERROR)
    assert "Configuration error: invalid configuration" in caplog.messages


def test_main_returns_interrupted_status(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """KeyboardInterruptを終了コード130として扱うことを確認する。"""
    def load_configs(
        config_path: str,
        interface_name: Optional[str],
    ) -> Tuple[ResolvedConfig, ...]:
        """割込みを発生させる試験用処理である。"""
        raise KeyboardInterrupt

    monkeypatch.setattr(cli, "_load_resolved_configs", load_configs)
    result: int = cli.main(["--config", "setgcl.yaml"])
    assert result == int(cli.ExitCode.INTERRUPTED)


@pytest.mark.parametrize(
    ("error", "expected_exit_code"),
    [
        (
            setgcl_engine.TcCommandExecutionError("tc execution failed"),
            cli.ExitCode.TC_COMMAND_EXECUTION_ERROR,
        ),
        (
            setgcl_engine.TcCommandTimeoutError("tc timed out"),
            cli.ExitCode.TC_COMMAND_TIMEOUT,
        ),
        (
            configuration.SchemaResourceError("schema resource failed"),
            cli.ExitCode.INTERNAL_ERROR,
        ),
        (
            configuration.DeviceProfileResourceError("profile resource failed"),
            cli.ExitCode.INTERNAL_ERROR,
        ),
    ],
)
def test_main_maps_errors_to_exit_codes(
    monkeypatch: pytest.MonkeyPatch,
    error: RuntimeError,
    expected_exit_code: cli.ExitCode,
) -> None:
    """運用異常とパッケージ資源異常を原因別終了コードへ対応付けることを確認する。"""
    def load_configs(
        config_path: str,
        interface_name: Optional[str],
    ) -> Tuple[ResolvedConfig, ...]:
        """指定した例外を送出する試験用処理である。"""
        raise error

    monkeypatch.setattr(cli, "_load_resolved_configs", load_configs)
    result: int = cli.main(["--config", "setgcl.yaml"])
    assert result == int(expected_exit_code)


def test_main_logs_package_resource_error_prefix(
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
) -> None:
    """パッケージ資源異常を規定したprefix付きでログ出力することを確認する。"""
    def load_configs(
        config_path: str,
        interface_name: Optional[str],
    ) -> Tuple[ResolvedConfig, ...]:
        """Schema資源異常を送出する試験用処理である。"""
        raise configuration.SchemaResourceError("schema missing")

    monkeypatch.setattr(cli, "_load_resolved_configs", load_configs)
    caplog.set_level(logging.ERROR, logger="setgcl")
    result: int = cli.main(["--config", "setgcl.yaml"])
    assert result == int(cli.ExitCode.INTERNAL_ERROR)
    assert "Package resource error: schema missing" in caplog.messages


def test_main_returns_internal_error_for_unexpected_exception(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """想定外例外を内部異常終了として扱うことを確認する。"""
    def load_configs(
        config_path: str,
        interface_name: Optional[str],
    ) -> Tuple[ResolvedConfig, ...]:
        """想定外例外を送出する試験用処理である。"""
        raise ValueError("unexpected")

    monkeypatch.setattr(cli, "_load_resolved_configs", load_configs)
    result: int = cli.main(["--config", "setgcl.yaml"])
    assert result == int(cli.ExitCode.INTERNAL_ERROR)
