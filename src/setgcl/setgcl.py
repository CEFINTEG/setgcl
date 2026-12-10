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

"""検証済み設定をLinux Traffic ControlのTAPRIO設定へ適用する。

本モジュールは1 NIC分の``ResolvedConfig``だけを入力とし, 対象NICの存在確認,
``tc qdisc replace``用argvの生成, コマンド実行, タイムアウトおよび再試行を
担当する。YAML読込, JSON Schema検証, 既定値統合およびprofile選択は行わない。

Examples:
    >>> _format_gate_mask(13)
    '0x0d'
"""

from __future__ import annotations

from typing import Callable, Sequence, Tuple

import logging
import pathlib
import subprocess
import time

from .model import QueueConfig, ResolvedConfig, ResolvedScheduleEntry


LOG: logging.Logger = logging.getLogger("setgcl")
TC_COMMAND: str = "tc"
TC_QDISC_HANDLE: str = "100"
SYS_CLASS_NET_PATH: pathlib.Path = pathlib.Path("/sys/class/net")

CommandRunner = Callable[
    [Sequence[str], float],
    subprocess.CompletedProcess[str],
]
SleepFunction = Callable[[float], None]


class SetgclError(RuntimeError):
    """GCL適用処理で検出した運用上の異常を表す基底例外である。

    Examples:
        >>> error = SetgclError("setgcl error")
        >>> str(error)
        'setgcl error'
    """


class InterfaceNotFoundError(SetgclError):
    """対象NICがLinux OS上に存在しないことを表す例外である。

    Examples:
        >>> error = InterfaceNotFoundError("interface not found")
        >>> isinstance(error, SetgclError)
        True
    """


class TcCommandExecutionError(SetgclError):
    """tcコマンドの起動に失敗したことを表す例外である。

    Examples:
        >>> error = TcCommandExecutionError("failed to execute tc")
        >>> isinstance(error, SetgclError)
        True
    """


class TcCommandFailedError(SetgclError):
    """tcコマンドが0以外の終了状態を返したことを表す例外である。

    Examples:
        >>> error = TcCommandFailedError("tc returned exit status 2")
        >>> isinstance(error, SetgclError)
        True
    """


class TcCommandTimeoutError(SetgclError):
    """tcコマンドが最大試行回数までタイムアウトしたことを表す例外である。

    Examples:
        >>> error = TcCommandTimeoutError("tc timed out")
        >>> isinstance(error, SetgclError)
        True
    """


def _format_gate_mask(gate_mask: int) -> str:
    """gate maskをtcコマンドへ渡す16進数文字列へ変換する。

    Args:
        gate_mask (int): 算出済みのgate maskである。

    Returns:
        str: ``0x``接頭辞を持つ2桁以上の16進数文字列である。

    Examples:
        >>> _format_gate_mask(0)
        '0x00'
        >>> _format_gate_mask(13)
        '0x0d'
    """
    formatted_mask: str = f"0x{gate_mask:02x}"
    return formatted_mask


def check_interface_exists(interface: str) -> None:
    """指定したネットワークインターフェースの存在を確認する。

    ``ptp-wait-ready``と同じ方式で``/sys/class/net``配下を確認することで,
    TSN関連プログラム間でNIC存在判定方式を統一する。

    Args:
        interface (str): 確認対象のネットワークインターフェース名である。

    Raises:
        InterfaceNotFoundError: 対象NICが存在しない場合に送出する。

    Examples:
        >>> check_interface_exists("__setgcl_missing_interface__")
        Traceback (most recent call last):
        ...
        setgcl.setgcl.InterfaceNotFoundError: Network interface does not exist: __setgcl_missing_interface__
    """
    #
    # ptp-wait-readyと同一のsysfsインターフェース存在判定を使用することで,
    # TSN関連プログラム間で同じNICを異なる方法で判定することを防止する。
    #
    interface_path: pathlib.Path = SYS_CLASS_NET_PATH / interface
    if not interface_path.exists():
        raise InterfaceNotFoundError(
            f"Network interface does not exist: {interface}"
        )

    LOG.info(f"Network interface exists: {interface}")


def build_tc_arguments(config: ResolvedConfig) -> Tuple[str, ...]:
    """1 NIC分のResolvedConfigからtc qdisc replace用argvを生成する。

    従来のsetgclスクリプトと同じTAPRIO設定順序を使用し, full-offload時には
    ``clockid``を指定しない。cycle-timeはsched-entryのinterval合計から
    TAPRIO側で算出されるためargvへ明示しない。

    Args:
        config (ResolvedConfig): 1 NIC分の検証済み実行設定である。

    Returns:
        Tuple[str, ...]: shellを介さず``subprocess.run()``へ渡すargvである。

    Examples:
        >>> from setgcl.model import DeviceIdentity, ExecutionConfig
        >>> from setgcl.model import QueueConfig, ResolvedTaprioConfig, StabProfile
        >>> config = ResolvedConfig(
        ...     interface="tsnnic0",
        ...     device=DeviceIdentity("test", "Test", "Test NIC"),
        ...     taprio=ResolvedTaprioConfig(
        ...         0, 1000, 1, (0,) * 16, (QueueConfig(1, 0),),
        ...         (ResolvedScheduleEntry((0,), 1, 1000),), 2,
        ...     ),
        ...     stab=StabProfile(2048, 128, 24, "ethernet"),
        ...     execution=ExecutionConfig(5.0, 3, 1.0),
        ... )
        >>> argv = build_tc_arguments(config)
        >>> argv[:7]
        ('tc', 'qdisc', 'replace', 'dev', 'tsnnic0', 'parent', 'root')
        >>> 'clockid' in argv
        False
    """
    #
    # 従来のsetgclスクリプトと同じroot qdiscおよびstab指定を使用することで,
    # I225-LMで動作確認済みの設定方法を維持する。
    #
    arguments: list[str] = [
        TC_COMMAND,
        "qdisc",
        "replace",
        "dev",
        config.interface,
        "parent",
        "root",
        "handle",
        TC_QDISC_HANDLE,
        "stab",
        "mtu",
        str(config.stab.mtu),
        "tsize",
        str(config.stab.tsize),
        "overhead",
        str(config.stab.overhead),
        "linklayer",
        config.stab.linklayer,
        "taprio",
        "base-time",
        str(config.taprio.base_time_ns),
        "num_tc",
        str(config.taprio.num_tc),
        "map",
    ]

    priority: int
    for priority in config.taprio.priority_map:
        arguments.append(str(priority))

    arguments.append("queues")
    queue: QueueConfig
    for queue in config.taprio.queues:
        arguments.append(f"{queue.count}@{queue.offset}")

    #
    # GCLは設定ファイルの記載順を保持する必要があるため,
    # ResolvedScheduleEntryの順序を変更せずsched-entryへ展開する。
    #
    schedule_entry: ResolvedScheduleEntry
    for schedule_entry in config.taprio.schedule:
        arguments.extend(
            (
                "sched-entry",
                "S",
                _format_gate_mask(schedule_entry.gate_mask),
                str(schedule_entry.interval_ns),
            )
        )

    arguments.extend(("flags", f"0x{config.taprio.flags:x}"))
    return tuple(arguments)


def run_tc_command(
    argv: Sequence[str],
    timeout: float,
) -> subprocess.CompletedProcess[str]:
    """tcコマンドを指定時間以内で実行する。

    ``ptp-wait-ready``の外部コマンド実行方式を踏襲し, shellを経由せず,
    stdinを閉じ, stdoutとstderrを個別に保持する。TimeoutExpiredは呼び出し元で
    再試行判定するため変換せず送出する。

    Args:
        argv (Sequence[str]): 実行するtcコマンドと引数である。
        timeout (float): 1回のコマンド実行を待機する最大秒数である。

    Returns:
        subprocess.CompletedProcess[str]: 終了状態, stdoutおよびstderrである。

    Raises:
        subprocess.TimeoutExpired: 指定時間内にtcが終了しない場合に送出する。
        TcCommandExecutionError: tcコマンドの起動に失敗した場合に送出する。

    Examples:
        >>> result = run_tc_command(("/bin/printf", "test"), 1.0)
        >>> result.stdout
        'test'
    """
    #
    # 入力がイテレータであっても複数回参照できるように実行前にtuple化する。
    #
    command: Tuple[str, ...] = tuple(argv)
    LOG.debug(f"Executing: {' '.join(command)}")

    try:
        result: subprocess.CompletedProcess[str] = subprocess.run(
            command,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            timeout=timeout,
            check=False,
        )
    except subprocess.TimeoutExpired:
        raise
    except OSError as exc:
        raise TcCommandExecutionError(
            f"Failed to execute {' '.join(command)}: {exc}"
        ) from exc
    else:
        return result


def apply_gcl(
    config: ResolvedConfig,
    command_runner: CommandRunner = run_tc_command,
    sleep_function: SleepFunction = time.sleep,
) -> subprocess.CompletedProcess[str]:
    """1 NICへTAPRIO GCLを適用する。

    ``subprocess.TimeoutExpired``だけを一時的異常として再試行し, tcが0以外の
    終了状態を返した場合およびtcの起動に失敗した場合は再試行しない。

    Args:
        config (ResolvedConfig): 1 NIC分の検証済み実行設定である。
        command_runner (CommandRunner): tc実行処理である。
        sleep_function (SleepFunction): 再試行間隔の待機処理である。

    Returns:
        subprocess.CompletedProcess[str]: 正常終了したtcコマンドの実行結果である。

    Raises:
        TcCommandExecutionError: tcコマンドの起動に失敗した場合に送出する。
        TcCommandFailedError: tcコマンドが0以外で終了した場合に送出する。
        TcCommandTimeoutError: 最大試行回数までタイムアウトした場合に送出する。

    Examples:
        >>> from setgcl.model import DeviceIdentity, ExecutionConfig
        >>> from setgcl.model import QueueConfig, ResolvedTaprioConfig, StabProfile
        >>> config = ResolvedConfig(
        ...     "tsnnic0", DeviceIdentity("test", "Test", "Test NIC"),
        ...     ResolvedTaprioConfig(
        ...         0, 1000, 1, (0,) * 16, (QueueConfig(1, 0),),
        ...         (ResolvedScheduleEntry((0,), 1, 1000),), 2,
        ...     ),
        ...     StabProfile(2048, 128, 24, "ethernet"),
        ...     ExecutionConfig(5.0, 3, 1.0),
        ... )
        >>> def runner(argv: Sequence[str], timeout: float) -> subprocess.CompletedProcess[str]:
        ...     return subprocess.CompletedProcess(tuple(argv), 0, "", "")
        >>> apply_gcl(config, runner).returncode
        0
    """
    #
    # タイムアウト時の再試行でも完全に同一のreplace操作を行うためargvを1回だけ生成する。
    #
    arguments: Tuple[str, ...] = build_tc_arguments(config)

    #
    # 一時的なタイムアウトだけを再試行し, tcが結果を返した異常は即時終了する。
    #
    attempt: int
    for attempt in range(1, config.execution.max_attempts + 1):
        try:
            result: subprocess.CompletedProcess[str] = command_runner(
                arguments,
                config.execution.command_timeout_seconds,
            )
        except subprocess.TimeoutExpired as exc:
            if attempt >= config.execution.max_attempts:
                raise TcCommandTimeoutError(
                    f"tc command timed out for interface {config.interface} "
                    f"after {attempt} attempts with "
                    f"{config.execution.command_timeout_seconds:.1f}s timeout"
                ) from exc

            LOG.warning(
                f"tc command timed out, retrying: interface={config.interface} "
                f"attempt={attempt}/{config.execution.max_attempts}"
            )
            sleep_function(config.execution.retry_interval_seconds)
            continue

        if result.returncode != 0:
            stderr_text: str = result.stderr.strip()
            detail: str = f": {stderr_text}" if stderr_text else ""
            raise TcCommandFailedError(
                f"tc command failed for interface {config.interface} with "
                f"exit status {result.returncode}{detail}"
            )

        LOG.info(f"GCL applied successfully: interface={config.interface}")
        return result

    raise TcCommandTimeoutError(
        f"tc command retry loop ended unexpectedly for interface {config.interface}"
    )
