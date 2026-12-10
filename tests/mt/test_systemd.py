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

"""setgclのsystemd unitおよびパッケージング定義を試験する。"""

import pathlib


PROJECT_ROOT = pathlib.Path(__file__).resolve().parents[2]


def _read_project_file(relative_path: str) -> str:
    """プロジェクト内のテキストファイルを読み込む。

    Args:
        relative_path (str): プロジェクトルートからの相対パスである。

    Returns:
        str: UTF-8で読み込んだファイル内容である。

    Examples:
        >>> "setgcl" in _read_project_file("configure.ac")
        True
    """
    path: pathlib.Path = PROJECT_ROOT / relative_path
    return path.read_text(encoding="utf-8")


def test_systemd_unit_template() -> None:
    """systemd unitテンプレートが構成設計の必須設定を持つことを確認する。"""
    content: str = _read_project_file("systemd/setgcl@.service.in")

    assert "Requires=@PTP_WAIT_READY_UNIT@" in content
    assert "After=@PTP_WAIT_READY_UNIT@" in content
    assert "Type=oneshot" in content
    assert (
        "ExecStart=@SETGCL_BINDIR@/setgcl --config "
        "@SETGCL_SYSCONFDIR@/setgcl/setgcl.yaml --interface %I"
        in content
    )
    assert "RemainAfterExit=yes" in content
    assert "WantedBy=multi-user.target" in content
    assert "ExecStop=" not in content
    assert "Restart=" not in content


def test_configure_generates_systemd_unit() -> None:
    """configureがOS別依存先を置換できるunitを生成することを確認する。"""
    content: str = _read_project_file("configure.ac")

    assert "AC_ARG_WITH([ptp-wait-ready-unit]" in content
    assert "AC_SUBST([PTP_WAIT_READY_UNIT]" in content
    assert "systemd/setgcl@.service" in content
    assert "AC_SUBST([SETGCL_BINDIR]" in content
    assert "AC_SUBST([SETGCL_SYSCONFDIR]" in content


def test_systemd_makefile_installs_template_unit() -> None:
    """systemd Makefileが生成済みinstance unitを導入することを確認する。"""
    content: str = _read_project_file("systemd/Makefile.am")

    assert "systemdunitdir = $(prefix)/lib/systemd/system" in content
    assert "nodist_systemdunit_DATA" in content
    assert "setgcl@.service" in content
    assert "setgcl@.service.in" in content


def test_debian_systemd_configuration() -> None:
    """DEB構築がUbuntu向けPTP instance unitを使用することを確認する。"""
    rules: str = _read_project_file("debian/rules")
    control: str = _read_project_file("debian/control")

    assert "--with-ptp-wait-ready-unit='ptp-wait-ready@%i.service'" in rules
    assert "dh_installsystemd --no-enable --no-start" in rules
    assert "systemd" in control


def test_rpm_systemd_configuration() -> None:
    """RPM構築がAlmaLinux向けPTP node unitを使用することを確認する。"""
    spec: str = _read_project_file("rpm/setgcl.spec.in")

    assert "--with-ptp-wait-ready-unit=ptp-wait-ready.service" in spec
    assert "Requires:       systemd" in spec
    assert "%{_unitdir}/setgcl@.service" in spec
    assert "%systemd_" not in spec
