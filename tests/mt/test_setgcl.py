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

"""setgcl.setgclのTAPRIO適用処理を試験する。"""

from __future__ import annotations

from typing import List, Sequence, Tuple

import pathlib
import subprocess

import pytest

from setgcl import setgcl
from setgcl.model import (
    DeviceIdentity,
    ExecutionConfig,
    QueueConfig,
    ResolvedConfig,
    ResolvedScheduleEntry,
    ResolvedTaprioConfig,
    StabProfile,
)


def _resolved_config(
    max_attempts: int = 3,
    retry_interval_seconds: float = 1.0,
) -> ResolvedConfig:
    """I225-LM向けの試験用実行設定を生成する。

    Args:
        max_attempts (int): tcコマンドの最大試行回数である。
        retry_interval_seconds (float): 再試行間隔の秒数である。

    Returns:
        ResolvedConfig: I225-LM向けの試験用設定である。

    Examples:
        >>> _resolved_config().taprio.cycle_time_ns
        1000000
    """
    schedule: Tuple[ResolvedScheduleEntry, ...] = (
        ResolvedScheduleEntry((0, 1), 3, 300000),
        ResolvedScheduleEntry((0, 2, 3), 13, 200000),
        ResolvedScheduleEntry((0, 3), 9, 500000),
    )
    queues: Tuple[QueueConfig, ...] = (
        QueueConfig(1, 0),
        QueueConfig(1, 1),
        QueueConfig(1, 2),
        QueueConfig(1, 3),
    )
    taprio: ResolvedTaprioConfig = ResolvedTaprioConfig(
        base_time_ns=0,
        cycle_time_ns=1000000,
        num_tc=4,
        priority_map=(3, 3, 3, 3, 2, 1, 0, 0, 3, 3, 3, 3, 3, 3, 3, 3),
        queues=queues,
        schedule=schedule,
        flags=2,
    )
    execution: ExecutionConfig = ExecutionConfig(
        command_timeout_seconds=5.0,
        max_attempts=max_attempts,
        retry_interval_seconds=retry_interval_seconds,
    )
    config: ResolvedConfig = ResolvedConfig(
        interface="tsnnic0",
        device=DeviceIdentity(
            "intel-i225-lm",
            "Intel Corporation",
            "Ethernet Controller I225-LM",
        ),
        taprio=taprio,
        stab=StabProfile(2048, 128, 24, "ethernet"),
        execution=execution,
    )
    return config


def test_build_tc_arguments_matches_known_i225_lm_command() -> None:
    """I225-LM向けargvが従来setgclコマンドと一致することを確認する。"""
    actual: Tuple[str, ...] = setgcl.build_tc_arguments(_resolved_config())
    expected: Tuple[str, ...] = (
        "tc",
        "qdisc",
        "replace",
        "dev",
        "tsnnic0",
        "parent",
        "root",
        "handle",
        "100",
        "stab",
        "mtu",
        "2048",
        "tsize",
        "128",
        "overhead",
        "24",
        "linklayer",
        "ethernet",
        "taprio",
        "base-time",
        "0",
        "num_tc",
        "4",
        "map",
        "3",
        "3",
        "3",
        "3",
        "2",
        "1",
        "0",
        "0",
        "3",
        "3",
        "3",
        "3",
        "3",
        "3",
        "3",
        "3",
        "queues",
        "1@0",
        "1@1",
        "1@2",
        "1@3",
        "sched-entry",
        "S",
        "0x03",
        "300000",
        "sched-entry",
        "S",
        "0x0d",
        "200000",
        "sched-entry",
        "S",
        "0x09",
        "500000",
        "flags",
        "0x2",
    )
    assert actual == expected
    assert "clockid" not in actual
    assert "cycle-time" not in actual


def test_check_interface_exists_accepts_existing_path(
    tmp_path: pathlib.Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """sysfs相当のパスにNICが存在する場合に正常終了することを確認する。"""
    interface_path: pathlib.Path = tmp_path / "tsnnic0"
    interface_path.mkdir()
    monkeypatch.setattr(setgcl, "SYS_CLASS_NET_PATH", tmp_path)
    setgcl.check_interface_exists("tsnnic0")


def test_check_interface_exists_rejects_missing_path(
    tmp_path: pathlib.Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """sysfs相当のパスにNICが存在しない場合に異常とすることを確認する。"""
    monkeypatch.setattr(setgcl, "SYS_CLASS_NET_PATH", tmp_path)
    with pytest.raises(setgcl.InterfaceNotFoundError) as exc_info:
        setgcl.check_interface_exists("tsnnic0")
    assert str(exc_info.value) == "Network interface does not exist: tsnnic0"


def test_apply_gcl_succeeds_without_retry() -> None:
    """tcが初回成功した場合に再試行待機を行わないことを確認する。"""
    calls: List[Tuple[Tuple[str, ...], float]] = []
    sleeps: List[float] = []

    def runner(
        argv: Sequence[str],
        timeout: float,
    ) -> subprocess.CompletedProcess[str]:
        """正常終了する試験用tc実行処理である。"""
        command: Tuple[str, ...] = tuple(argv)
        calls.append((command, timeout))
        result: subprocess.CompletedProcess[str] = subprocess.CompletedProcess(
            command,
            0,
            "",
            "",
        )
        return result

    def sleep_function(seconds: float) -> None:
        """呼出秒数だけを記録する試験用待機処理である。"""
        sleeps.append(seconds)

    result: subprocess.CompletedProcess[str] = setgcl.apply_gcl(
        _resolved_config(),
        runner,
        sleep_function,
    )
    assert result.returncode == 0
    assert len(calls) == 1
    assert calls[0][1] == 5.0
    assert sleeps == []


def test_apply_gcl_retries_only_timeout_then_succeeds() -> None:
    """TimeoutExpired後だけ待機して同一argvを再試行することを確認する。"""
    calls: List[Tuple[str, ...]] = []
    sleeps: List[float] = []

    def runner(
        argv: Sequence[str],
        timeout: float,
    ) -> subprocess.CompletedProcess[str]:
        """初回だけタイムアウトする試験用tc実行処理である。"""
        command: Tuple[str, ...] = tuple(argv)
        calls.append(command)
        if len(calls) == 1:
            raise subprocess.TimeoutExpired(command, timeout)
        result: subprocess.CompletedProcess[str] = subprocess.CompletedProcess(
            command,
            0,
            "",
            "",
        )
        return result

    def sleep_function(seconds: float) -> None:
        """呼出秒数だけを記録する試験用待機処理である。"""
        sleeps.append(seconds)

    result: subprocess.CompletedProcess[str] = setgcl.apply_gcl(
        _resolved_config(retry_interval_seconds=0.25),
        runner,
        sleep_function,
    )
    assert result.returncode == 0
    assert len(calls) == 2
    assert calls[0] == calls[1]
    assert sleeps == [0.25]


def test_apply_gcl_timeout_exhausts_max_attempts() -> None:
    """全試行がタイムアウトした場合に上限回数で終了することを確認する。"""
    calls: List[Tuple[str, ...]] = []
    sleeps: List[float] = []

    def runner(
        argv: Sequence[str],
        timeout: float,
    ) -> subprocess.CompletedProcess[str]:
        """常にタイムアウトする試験用tc実行処理である。"""
        command: Tuple[str, ...] = tuple(argv)
        calls.append(command)
        raise subprocess.TimeoutExpired(command, timeout)

    def sleep_function(seconds: float) -> None:
        """呼出秒数だけを記録する試験用待機処理である。"""
        sleeps.append(seconds)

    with pytest.raises(setgcl.TcCommandTimeoutError) as exc_info:
        setgcl.apply_gcl(
            _resolved_config(max_attempts=3, retry_interval_seconds=0.5),
            runner,
            sleep_function,
        )
    assert str(exc_info.value) == (
        "tc command timed out for interface tsnnic0 after 3 attempts with "
        "5.0s timeout"
    )
    assert len(calls) == 3
    assert sleeps == [0.5, 0.5]


def test_apply_gcl_nonzero_exit_is_not_retried() -> None:
    """tc非0終了を再試行せずstderrを異常情報へ保持することを確認する。"""
    calls: List[Tuple[str, ...]] = []
    sleeps: List[float] = []

    def runner(
        argv: Sequence[str],
        timeout: float,
    ) -> subprocess.CompletedProcess[str]:
        """非0終了する試験用tc実行処理である。"""
        command: Tuple[str, ...] = tuple(argv)
        calls.append(command)
        result: subprocess.CompletedProcess[str] = subprocess.CompletedProcess(
            command,
            2,
            "",
            "invalid taprio configuration\n",
        )
        return result

    def sleep_function(seconds: float) -> None:
        """呼出秒数だけを記録する試験用待機処理である。"""
        sleeps.append(seconds)

    with pytest.raises(setgcl.TcCommandFailedError) as exc_info:
        setgcl.apply_gcl(_resolved_config(), runner, sleep_function)
    assert str(exc_info.value) == (
        "tc command failed for interface tsnnic0 with exit status 2: "
        "invalid taprio configuration"
    )
    assert len(calls) == 1
    assert sleeps == []


def test_apply_gcl_command_execution_error_is_not_retried() -> None:
    """tc起動失敗を再試行せず上位へ送出することを確認する。"""
    calls: List[Tuple[str, ...]] = []
    sleeps: List[float] = []

    def runner(
        argv: Sequence[str],
        timeout: float,
    ) -> subprocess.CompletedProcess[str]:
        """tc起動異常を送出する試験用実行処理である。"""
        command: Tuple[str, ...] = tuple(argv)
        calls.append(command)
        raise setgcl.TcCommandExecutionError("tc is unavailable")

    def sleep_function(seconds: float) -> None:
        """呼出秒数だけを記録する試験用待機処理である。"""
        sleeps.append(seconds)

    with pytest.raises(setgcl.TcCommandExecutionError, match="unavailable"):
        setgcl.apply_gcl(_resolved_config(), runner, sleep_function)
    assert len(calls) == 1
    assert sleeps == []


def test_run_tc_command_converts_os_error(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """subprocess起動失敗をTcCommandExecutionErrorへ変換することを確認する。"""
    def fake_run(*args: object, **kwargs: object) -> subprocess.CompletedProcess[str]:
        """試験用OSErrorを送出するsubprocess.run代替処理である。"""
        raise FileNotFoundError("tc not found")

    monkeypatch.setattr(subprocess, "run", fake_run)
    with pytest.raises(setgcl.TcCommandExecutionError) as exc_info:
        setgcl.run_tc_command(("tc", "qdisc"), 5.0)
    assert str(exc_info.value) == "Failed to execute tc qdisc: tc not found"


def test_run_tc_command_preserves_timeout(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """TimeoutExpiredを再試行層へそのまま送出することを確認する。"""
    def fake_run(*args: object, **kwargs: object) -> subprocess.CompletedProcess[str]:
        """試験用TimeoutExpiredを送出するsubprocess.run代替処理である。"""
        raise subprocess.TimeoutExpired(("tc", "qdisc"), 5.0)

    monkeypatch.setattr(subprocess, "run", fake_run)
    with pytest.raises(subprocess.TimeoutExpired):
        setgcl.run_tc_command(("tc", "qdisc"), 5.0)
