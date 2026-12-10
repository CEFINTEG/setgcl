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

"""setgclで使用する検証済み設定モデルを提供する。

利用者GCL設定, NICデバイスプロファイルおよび両者から生成した
実行用設定を不変データモデルとして提供する。

Examples:
    >>> schedule = ScheduleConfig((0, 1), 300000)
    >>> schedule.open_traffic_classes
    (0, 1)
"""

from __future__ import annotations

from typing import Optional, Tuple

import dataclasses


@dataclasses.dataclass(frozen=True)
class ScheduleConfig:
    """利用者GCLの1時間区間を保持するデータクラスである。

    Attributes:
        open_traffic_classes (Tuple[int, ...]): 当該時間区間でgateを開く
            Traffic Class番号である。空tupleは全Traffic Classのgateを閉じる
            設定を表す。
        interval_ns (int): 当該状態を継続するナノ秒数である。

    Examples:
        >>> config = ScheduleConfig((0, 2, 3), 200000)
        >>> config.open_traffic_classes
        (0, 2, 3)
        >>> config.interval_ns
        200000
    """

    open_traffic_classes: Tuple[int, ...]
    interval_ns: int


@dataclasses.dataclass(frozen=True)
class TaprioUserConfig:
    """利用者が指定するTAPRIO設定を保持するデータクラスである。

    Attributes:
        base_time_ns (int): TAPRIOへ渡すbase-timeのナノ秒値である。
        schedule (Tuple[ScheduleConfig, ...]): 1件以上のGCL時間区間である。

    Examples:
        >>> config = TaprioUserConfig(
        ...     base_time_ns=0,
        ...     schedule=(ScheduleConfig((0, 1), 300000),),
        ... )
        >>> config.base_time_ns
        0
    """

    base_time_ns: int
    schedule: Tuple[ScheduleConfig, ...]


@dataclasses.dataclass(frozen=True)
class ExecutionConfig:
    """tcコマンドの実行条件を保持するデータクラスである。

    Attributes:
        command_timeout_seconds (float): tcコマンド1回の最大実行秒数である。
        max_attempts (int): 初回実行を含む最大試行回数である。
        retry_interval_seconds (float): タイムアウト後の再試行までの待機秒数である。

    Examples:
        >>> config = ExecutionConfig(5.0, 3, 1.0)
        >>> config.max_attempts
        3
    """

    command_timeout_seconds: float
    max_attempts: int
    retry_interval_seconds: float


@dataclasses.dataclass(frozen=True)
class InterfaceConfig:
    """1つのGCL適用対象NIC設定を保持するデータクラスである。

    Attributes:
        name (str): GCLを適用するLinuxネットワークインターフェース名である。
        device_profile (Optional[str]): パッケージ提供の標準NICデバイス
            プロファイル名である。
        device_profile_file (Optional[str]): 利用者指定NICデバイス
            プロファイルファイルのパスである。

    Examples:
        >>> config = InterfaceConfig("tsnnic0", "intel-i225-lm", None)
        >>> config.name
        'tsnnic0'
    """

    name: str
    device_profile: Optional[str]
    device_profile_file: Optional[str]


@dataclasses.dataclass(frozen=True)
class InterfaceGroupConfig:
    """同一GCLと実行条件を共有するNIC群を保持するデータクラスである。

    Attributes:
        name (str): 利用者GCL設定内でインターフェースグループを識別する名前である。
        interfaces (Tuple[InterfaceConfig, ...]): 同一GCLと実行条件を共有する
            1件以上のNIC設定である。
        taprio (TaprioUserConfig): グループ内のNICで共有するTAPRIO設定である。
        execution (ExecutionConfig): グループ内のNICで共有するtcコマンドの
            実行条件である。

    Examples:
        >>> config = InterfaceGroupConfig(
        ...     name="group-a",
        ...     interfaces=(InterfaceConfig("tsnnic0", None, None),),
        ...     taprio=TaprioUserConfig(
        ...         base_time_ns=0,
        ...         schedule=(ScheduleConfig((0, 1), 300000),),
        ...     ),
        ...     execution=ExecutionConfig(5.0, 3, 1.0),
        ... )
        >>> config.interfaces[0].name
        'tsnnic0'
    """

    name: str
    interfaces: Tuple[InterfaceConfig, ...]
    taprio: TaprioUserConfig
    execution: ExecutionConfig


@dataclasses.dataclass(frozen=True)
class UserConfig:
    """利用者GCL設定全体を保持するデータクラスである。

    Attributes:
        version (int): 利用者GCL設定形式の版数である。
        interface_groups (Tuple[InterfaceGroupConfig, ...]): 1件以上の
            インターフェースグループを設定ファイル記載順で保持する。

    Examples:
        >>> config = UserConfig(
        ...     version=1,
        ...     interface_groups=(
        ...         InterfaceGroupConfig(
        ...             name="group-a",
        ...             interfaces=(InterfaceConfig("tsnnic0", None, None),),
        ...             taprio=TaprioUserConfig(
        ...                 base_time_ns=0,
        ...                 schedule=(ScheduleConfig((0, 1), 300000),),
        ...             ),
        ...             execution=ExecutionConfig(5.0, 3, 1.0),
        ...         ),
        ...     ),
        ... )
        >>> config.interface_groups[0].name
        'group-a'
    """

    version: int
    interface_groups: Tuple[InterfaceGroupConfig, ...]


@dataclasses.dataclass(frozen=True)
class DeviceIdentity:
    """NICデバイスプロファイルの識別情報を保持するデータクラスである。

    Attributes:
        name (str): setgclが使用するNICデバイスプロファイル名である。
        vendor (str): NICベンダ名である。
        model (str): NICモデル名である。

    Examples:
        >>> identity = DeviceIdentity(
        ...     name="intel-i225-lm",
        ...     vendor="Intel Corporation",
        ...     model="Ethernet Controller I225-LM",
        ... )
        >>> identity.name
        'intel-i225-lm'
    """

    name: str
    vendor: str
    model: str


@dataclasses.dataclass(frozen=True)
class QueueConfig:
    """1つの送信queue割当てを保持するデータクラスである。

    Attributes:
        count (int): 対象Traffic Classへ割り当てる送信queue数である。
        offset (int): 割当てを開始する送信queue番号である。

    Examples:
        >>> queue = QueueConfig(count=1, offset=2)
        >>> queue.offset
        2
    """

    count: int
    offset: int


@dataclasses.dataclass(frozen=True)
class TaprioDeviceProfile:
    """NIC固有のTAPRIO設定を保持するデータクラスである。

    Attributes:
        num_tc (int): 使用するTraffic Class数である。
        priority_map (Tuple[int, ...]): 通信の優先度からTraffic Classへの
            対応関係である。
        queues (Tuple[QueueConfig, ...]): Traffic Classごとの送信queue割当てである。
        flags (int): TAPRIOへ指定するflags値である。

    Examples:
        >>> profile = TaprioDeviceProfile(
        ...     num_tc=4,
        ...     priority_map=(3, 3, 3, 3, 2, 1, 0, 0, 3, 3, 3, 3, 3, 3, 3, 3),
        ...     queues=(
        ...         QueueConfig(1, 0),
        ...         QueueConfig(1, 1),
        ...         QueueConfig(1, 2),
        ...         QueueConfig(1, 3),
        ...     ),
        ...     flags=2,
        ... )
        >>> profile.num_tc
        4
    """

    num_tc: int
    priority_map: Tuple[int, ...]
    queues: Tuple[QueueConfig, ...]
    flags: int


@dataclasses.dataclass(frozen=True)
class StabProfile:
    """NIC固有のstab設定を保持するデータクラスである。

    Attributes:
        mtu (int): データ長補正に使用する最大データ長である。
        tsize (int): データ長補正表の大きさである。
        overhead (int): Ethernetで考慮する追加データ長である。
        linklayer (str): データ長計算に使用するlink layer種別である。

    Examples:
        >>> profile = StabProfile(2048, 128, 24, "ethernet")
        >>> profile.overhead
        24
    """

    mtu: int
    tsize: int
    overhead: int
    linklayer: str


@dataclasses.dataclass(frozen=True)
class DeviceProfile:
    """NICデバイスプロファイル全体を保持するデータクラスである。

    Attributes:
        version (int): NICデバイスプロファイル形式の版数である。
        device (DeviceIdentity): NICデバイスプロファイルの識別情報である。
        taprio (TaprioDeviceProfile): NIC固有のTAPRIO設定である。
        stab (StabProfile): NIC固有のstab設定である。

    Examples:
        >>> profile = DeviceProfile(
        ...     version=1,
        ...     device=DeviceIdentity(
        ...         "intel-i225-lm",
        ...         "Intel Corporation",
        ...         "Ethernet Controller I225-LM",
        ...     ),
        ...     taprio=TaprioDeviceProfile(
        ...         4,
        ...         (3, 3, 3, 3, 2, 1, 0, 0, 3, 3, 3, 3, 3, 3, 3, 3),
        ...         (
        ...             QueueConfig(1, 0),
        ...             QueueConfig(1, 1),
        ...             QueueConfig(1, 2),
        ...             QueueConfig(1, 3),
        ...         ),
        ...         2,
        ...     ),
        ...     stab=StabProfile(2048, 128, 24, "ethernet"),
        ... )
        >>> profile.device.model
        'Ethernet Controller I225-LM'
    """

    version: int
    device: DeviceIdentity
    taprio: TaprioDeviceProfile
    stab: StabProfile


@dataclasses.dataclass(frozen=True)
class ResolvedScheduleEntry:
    """gate mask算出済みのGCLエントリを保持するデータクラスである。

    Attributes:
        open_traffic_classes (Tuple[int, ...]): gate maskの算出元となった
            Traffic Class番号である。
        gate_mask (int): TAPRIOへ渡すgate maskである。
        interval_ns (int): 当該状態を継続するナノ秒数である。

    Examples:
        >>> entry = ResolvedScheduleEntry((0, 2, 3), 13, 200000)
        >>> entry.gate_mask
        13
    """

    open_traffic_classes: Tuple[int, ...]
    gate_mask: int
    interval_ns: int


@dataclasses.dataclass(frozen=True)
class ResolvedTaprioConfig:
    """利用者設定とNIC設定を統合したTAPRIO設定を保持するデータクラスである。

    Attributes:
        base_time_ns (int): TAPRIOへ渡すbase-timeのナノ秒値である。
        cycle_time_ns (int): GCL全体のcycle-timeのナノ秒値である。
        num_tc (int): 使用するTraffic Class数である。
        priority_map (Tuple[int, ...]): 通信の優先度からTraffic Classへの
            対応関係である。
        queues (Tuple[QueueConfig, ...]): Traffic Classごとの送信queue割当てである。
        schedule (Tuple[ResolvedScheduleEntry, ...]): gate mask算出済みのGCLである。
        flags (int): TAPRIOへ指定するflags値である。

    Examples:
        >>> config = ResolvedTaprioConfig(
        ...     base_time_ns=0,
        ...     cycle_time_ns=1000000,
        ...     num_tc=4,
        ...     priority_map=(3, 3, 3, 3, 2, 1, 0, 0, 3, 3, 3, 3, 3, 3, 3, 3),
        ...     queues=(
        ...         QueueConfig(1, 0),
        ...         QueueConfig(1, 1),
        ...         QueueConfig(1, 2),
        ...         QueueConfig(1, 3),
        ...     ),
        ...     schedule=(ResolvedScheduleEntry((0, 1), 3, 300000),),
        ...     flags=2,
        ... )
        >>> config.cycle_time_ns
        1000000
    """

    base_time_ns: int
    cycle_time_ns: int
    num_tc: int
    priority_map: Tuple[int, ...]
    queues: Tuple[QueueConfig, ...]
    schedule: Tuple[ResolvedScheduleEntry, ...]
    flags: int


@dataclasses.dataclass(frozen=True)
class ResolvedConfig:
    """setgcl.pyへ渡す最終実行設定を保持するデータクラスである。

    Attributes:
        interface (str): GCLを適用するLinuxネットワークインターフェース名である。
        device (DeviceIdentity): 適用対象NICのプロファイル識別情報である。
        taprio (ResolvedTaprioConfig): 解決済みTAPRIO設定である。
        stab (StabProfile): NIC固有のstab設定である。
        execution (ExecutionConfig): tcコマンドの実行条件である。

    Examples:
        >>> config = ResolvedConfig(
        ...     interface="tsnnic0",
        ...     device=DeviceIdentity(
        ...         "intel-i225-lm",
        ...         "Intel Corporation",
        ...         "Ethernet Controller I225-LM",
        ...     ),
        ...     taprio=ResolvedTaprioConfig(
        ...         base_time_ns=0,
        ...         cycle_time_ns=1000000,
        ...         num_tc=4,
        ...         priority_map=(3, 3, 3, 3, 2, 1, 0, 0, 3, 3, 3, 3, 3, 3, 3, 3),
        ...         queues=(
        ...             QueueConfig(1, 0),
        ...             QueueConfig(1, 1),
        ...             QueueConfig(1, 2),
        ...             QueueConfig(1, 3),
        ...         ),
        ...         schedule=(ResolvedScheduleEntry((0, 1), 3, 300000),),
        ...         flags=2,
        ...     ),
        ...     stab=StabProfile(2048, 128, 24, "ethernet"),
        ...     execution=ExecutionConfig(5.0, 3, 1.0),
        ... )
        >>> config.interface
        'tsnnic0'
    """

    interface: str
    device: DeviceIdentity
    taprio: ResolvedTaprioConfig
    stab: StabProfile
    execution: ExecutionConfig
