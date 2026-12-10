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

"""setgclコマンドのコマンドラインインターフェースを提供する。

CLI解析, 設定読込, 対象NIC選択, 全対象NICの事前存在確認およびGCL適用を
順番に制御する。設定内容の検証とprofile解決は``configuration.py``へ,
1 NIC分のTAPRIO適用は``setgcl.py``へ委譲する。

Examples:
    >>> parser = build_parser()
    >>> args = parser.parse_args(["--config", "/etc/setgcl/setgcl.yaml"])
    >>> args.interface is None
    True
"""

from __future__ import annotations

from typing import Any, Dict, Optional, Sequence, Tuple

import argparse
import enum
import logging

from . import configuration
from . import setgcl as setgcl_engine
from ._config import PACKAGE_VERSION
from .core_i18n import gettext_message
from .model import ResolvedConfig, UserConfig


LOG: logging.Logger = logging.getLogger("setgcl")


class ExitCode(enum.IntEnum):
    """setgclコマンドの終了コードを定義する列挙型である。

    Attributes:
        SUCCESS (int): 正常終了を表す。
        CONFIGURATION_ERROR (int): 利用者設定の異常を表す。
        INTERFACE_NOT_FOUND (int): 対象NICの不存在を表す。
        TC_COMMAND_EXECUTION_ERROR (int): tcコマンド起動失敗を表す。
        TC_COMMAND_FAILED (int): tcコマンドの0以外の終了状態を表す。
        TC_COMMAND_TIMEOUT (int): tcコマンドの再試行上限到達を表す。
        INTERNAL_ERROR (int): パッケージ資源異常または想定外内部異常を表す。
        INTERRUPTED (int): SIGINT相当の割込み終了を表す。

    Examples:
        >>> int(ExitCode.CONFIGURATION_ERROR)
        10
    """

    SUCCESS = 0
    CONFIGURATION_ERROR = 10
    INTERFACE_NOT_FOUND = 11
    TC_COMMAND_EXECUTION_ERROR = 20
    TC_COMMAND_FAILED = 21
    TC_COMMAND_TIMEOUT = 22
    INTERNAL_ERROR = 99
    INTERRUPTED = 130


def build_parser() -> argparse.ArgumentParser:
    """コマンドライン引数を解析するArgumentParserを生成する。

    Returns:
        argparse.ArgumentParser: setgcl用ArgumentParserである。

    Examples:
        >>> parser = build_parser()
        >>> args = parser.parse_args(["--config", "setgcl.yaml", "--interface", "tsnnic0"])
        >>> args.interface
        'tsnnic0'
    """
    #
    # 外部機能仕様のコマンド書式を1か所で定義し, main処理から解析責務を分離する。
    #
    parser: argparse.ArgumentParser = argparse.ArgumentParser(
        prog="setgcl",
        description=gettext_message(
            "Apply TAPRIO gate control lists to TSN network interfaces."
        ),
    )
    #
    # 設定ファイルと対象NICの指定は設定解決処理へ渡すためCLIで受け取る。
    #
    parser.add_argument(
        "--config",
        required=True,
        metavar="FILE",
        help=gettext_message("User GCL configuration file"),
    )
    parser.add_argument(
        "--interface",
        metavar="NIC",
        help=gettext_message(
            "Apply the GCL only to the specified network interface"
        ),
    )
    #
    # 診断出力と版数表示は設定内容に影響しないCLI共通動作として定義する。
    #
    parser.add_argument(
        "--verbose",
        action="store_true",
        help=gettext_message("Enable debug logging"),
    )
    parser.add_argument(
        "--version",
        action="version",
        version=f"%(prog)s {PACKAGE_VERSION}",
    )
    return parser


def configure_logging(verbose: bool) -> None:
    """プログラムのロギングを初期化する。

    ``ptp-wait-ready``と同じログ形式を使用し, systemd journal等のログ収集基盤が
    付与する時刻とアプリケーション独自の時刻が重複しないようにする。

    Args:
        verbose (bool): Trueの場合はDEBUGレベルを有効化する。

    Examples:
        >>> configure_logging(False)
    """
    #
    # ptp-wait-readyと同じ規則で通常時と詳細表示時のログレベルを選択する。
    #
    log_level: int = logging.DEBUG if verbose else logging.INFO

    #
    # journal側の時刻付与と重複しない形式で標準ロギングを初期化する。
    #
    logging.basicConfig(
        level=log_level,
        format="{levelname} {name}: {message}",
        style="{",
    )


def _load_resolved_configs(
    config_path: str,
    interface_name: Optional[str],
) -> Tuple[ResolvedConfig, ...]:
    """利用者GCL設定を読み込み対象NICごとの実行設定を生成する。

    Args:
        config_path (str): 利用者GCL設定ファイルである。
        interface_name (Optional[str]): 1 NICだけを対象とする場合のNIC名である。

    Returns:
        Tuple[ResolvedConfig, ...]: 設定ファイル記載順の実行設定である。

    Raises:
        configuration.ConfigurationError: 利用者設定が不正な場合に送出する。
        configuration.SchemaResourceError: Schema資源が不正な場合に送出する。
        configuration.DeviceProfileResourceError: 標準profile資源が不正な場合に送出する。

    Examples:
        >>> callable(_load_resolved_configs)
        True
    """
    file_settings: Dict[str, Any] = configuration.load_and_validate_user_configuration(
        config_path
    )
    user_config: UserConfig = configuration.create_user_config(file_settings)
    resolved_configs: Tuple[ResolvedConfig, ...] = configuration.create_resolved_configs(
        user_config,
        interface_name,
    )
    return resolved_configs


def _check_all_interfaces(resolved_configs: Sequence[ResolvedConfig]) -> None:
    """GCL適用開始前に全対象NICの存在を確認する。

    Args:
        resolved_configs (Sequence[ResolvedConfig]): 事前検証対象の実行設定である。

    Raises:
        setgcl_engine.InterfaceNotFoundError: 対象NICが存在しない場合に送出する。

    Examples:
        >>> _check_all_interfaces(())
    """
    #
    # 一部NICへ適用した後に別NICの不存在を検出することを防止するため,
    # 全対象NICの存在確認をGCL適用ループより前に完了させる。
    #
    resolved_config: ResolvedConfig
    for resolved_config in resolved_configs:
        setgcl_engine.check_interface_exists(resolved_config.interface)


def _apply_all_configs(resolved_configs: Sequence[ResolvedConfig]) -> None:
    """対象NICへ設定ファイル記載順でGCLを適用する。

    1 NICで異常を検出した場合は例外をそのまま上位へ送出し, 後続NICへの適用を
    開始しない。既に成功したNICの設定は巻き戻さない。

    Args:
        resolved_configs (Sequence[ResolvedConfig]): 適用対象の実行設定である。

    Raises:
        setgcl_engine.SetgclError: 1 NIC分のGCL適用に失敗した場合に送出する。

    Examples:
        >>> _apply_all_configs(())
    """
    resolved_config: ResolvedConfig
    for resolved_config in resolved_configs:
        setgcl_engine.apply_gcl(resolved_config)


def main(argv: Optional[Sequence[str]] = None) -> int:
    """setgclコマンドの全体処理を実行する。

    Args:
        argv (Optional[Sequence[str]]): コマンドライン引数である。Noneの場合は
            ``sys.argv``を使用する。

    Returns:
        int: 正常終了時は``ExitCode.SUCCESS``, 異常時は原因に対応する
            ``ExitCode``である。コマンドライン書式異常はargparseが2で終了する。

    Examples:
        >>> main(["--config", "/__setgcl_missing_configuration__.yaml"])
        10
    """
    #
    # CLI解析完了後にロギングを初期化し, 以降の診断情報を同一形式で出力する。
    #
    parser: argparse.ArgumentParser = build_parser()
    args: argparse.Namespace = parser.parse_args(argv)
    configure_logging(args.verbose)

    #
    # 全設定解決と全NIC存在確認を完了してから最初のGCL適用を開始する。
    #
    try:
        resolved_configs: Tuple[ResolvedConfig, ...] = _load_resolved_configs(
            args.config,
            args.interface,
        )
        _check_all_interfaces(resolved_configs)
        _apply_all_configs(resolved_configs)
    except configuration.ConfigurationError as exc:
        error_prefix: str = gettext_message("Configuration error")
        LOG.error(f"{error_prefix}: {exc}")
        return int(ExitCode.CONFIGURATION_ERROR)
    except setgcl_engine.InterfaceNotFoundError as exc:
        LOG.error(gettext_message(str(exc)))
        return int(ExitCode.INTERFACE_NOT_FOUND)
    except setgcl_engine.TcCommandExecutionError as exc:
        LOG.error(gettext_message(str(exc)))
        return int(ExitCode.TC_COMMAND_EXECUTION_ERROR)
    except setgcl_engine.TcCommandFailedError as exc:
        LOG.error(gettext_message(str(exc)))
        return int(ExitCode.TC_COMMAND_FAILED)
    except setgcl_engine.TcCommandTimeoutError as exc:
        LOG.error(gettext_message(str(exc)))
        return int(ExitCode.TC_COMMAND_TIMEOUT)
    except (
        configuration.SchemaResourceError,
        configuration.DeviceProfileResourceError,
    ) as exc:
        resource_error_prefix: str = gettext_message("Package resource error")
        LOG.error(f"{resource_error_prefix}: {exc}")
        return int(ExitCode.INTERNAL_ERROR)
    except setgcl_engine.SetgclError as exc:
        setgcl_error_prefix: str = gettext_message("Unexpected setgcl error")
        LOG.error(f"{setgcl_error_prefix}: {exc}")
        return int(ExitCode.INTERNAL_ERROR)
    except KeyboardInterrupt:
        LOG.error(gettext_message("Interrupted"))
        return int(ExitCode.INTERRUPTED)
    except Exception as exc:
        internal_error_prefix: str = gettext_message("Unexpected internal error")
        LOG.exception(f"{internal_error_prefix}: {exc}")
        return int(ExitCode.INTERNAL_ERROR)
    else:
        return int(ExitCode.SUCCESS)
    finally:
        LOG.debug("setgcl finished")
