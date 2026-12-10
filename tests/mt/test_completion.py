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

"""setgclのBashおよびZsh補完定義を試験する。"""

import pathlib
import subprocess
from typing import Tuple


PROJECT_ROOT: pathlib.Path = pathlib.Path(__file__).resolve().parents[2]
BASH_COMPLETION_PATH: pathlib.Path = PROJECT_ROOT / "compl" / "setgcl"
ZSH_COMPLETION_PATH: pathlib.Path = PROJECT_ROOT / "compl" / "_setgcl"
EXPECTED_OPTIONS: Tuple[str, ...] = (
    "--config",
    "--interface",
    "--verbose",
    "--version",
    "-h",
    "--help",
)


def _read_project_file(relative_path: str) -> str:
    """プロジェクト内のテキストファイルを読み込む。

    Args:
        relative_path (str): プロジェクトルートからの相対パスである。

    Returns:
        str: UTF-8で読み込んだファイル内容である。

    Examples:
        >>> "setgcl" in _read_project_file("compl/setgcl")
        True
    """
    path: pathlib.Path = PROJECT_ROOT / relative_path
    return path.read_text(encoding="utf-8")


def test_bash_completion_syntax() -> None:
    """Bash補完スクリプトがBashの構文検査に成功することを確認する。"""
    result: subprocess.CompletedProcess[str] = subprocess.run(
        ("bash", "-n", str(BASH_COMPLETION_PATH)),
        stdin=subprocess.DEVNULL,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        timeout=5.0,
        check=False,
    )

    assert result.returncode == 0, result.stderr


def test_bash_completion_defines_current_cli_options() -> None:
    """Bash補完が確定済みCLIオプションを全て候補として持つことを確認する。"""
    content: str = _read_project_file("compl/setgcl")
    option: str

    for option in EXPECTED_OPTIONS:
        assert option in content

    assert "complete -F _setgcl setgcl" in content
    assert "/sys/class/net" in content
    assert "_filedir '@(yaml|yml)'" in content
    assert "--config=*" in content
    assert "--interface=*" in content


def test_bash_completion_completes_option_names() -> None:
    """Bash補完関数が入力途中のオプション名を返すことを確認する。"""
    command: str = (
        f"source {BASH_COMPLETION_PATH}; "
        "COMP_WORDS=(setgcl --ver); "
        "COMP_CWORD=1; "
        "_setgcl; "
        "printf '%s\\n' \"${COMPREPLY[@]}\""
    )
    result: subprocess.CompletedProcess[str] = subprocess.run(
        ("bash", "-c", command),
        stdin=subprocess.DEVNULL,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        timeout=5.0,
        check=False,
    )
    candidates: Tuple[str, ...] = tuple(result.stdout.splitlines())

    assert result.returncode == 0, result.stderr
    assert "--verbose" in candidates
    assert "--version" in candidates


def test_bash_completion_completes_config_file(tmp_path: pathlib.Path) -> None:
    """Bash補完が--configのファイル候補を返すことを確認する。"""
    config_path: pathlib.Path = tmp_path / "sample.yaml"
    config_path.write_text("version: 1\n", encoding="utf-8")
    value_prefix: str = str(tmp_path / "sam")
    command: str = (
        'source "$1"; '
        'COMP_WORDS=(setgcl --config "$2"); '
        'COMP_CWORD=2; '
        '_setgcl; '
        'printf \'%s\\n\' "${COMPREPLY[@]}"'
    )
    result: subprocess.CompletedProcess[str] = subprocess.run(
        (
            "bash",
            "-c",
            command,
            "bash",
            str(BASH_COMPLETION_PATH),
            value_prefix,
        ),
        stdin=subprocess.DEVNULL,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        timeout=5.0,
        check=False,
    )
    candidates: Tuple[str, ...] = tuple(result.stdout.splitlines())

    assert result.returncode == 0, result.stderr
    assert str(config_path) in candidates


def test_bash_completion_completes_config_equals_form() -> None:
    """Bash補完が--config=FILE形式へ値候補の接頭辞を付与することを確認する。"""
    command: str = (
        'source "$1"; '
        '_filedir() { COMPREPLY=(sample.yaml); }; '
        'COMP_WORDS=(setgcl --config=sam); '
        'COMP_CWORD=1; '
        '_setgcl; '
        'printf \'%s\\n\' "${COMPREPLY[@]}"'
    )
    result: subprocess.CompletedProcess[str] = subprocess.run(
        ("bash", "-c", command, "bash", str(BASH_COMPLETION_PATH)),
        stdin=subprocess.DEVNULL,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        timeout=5.0,
        check=False,
    )
    candidates: Tuple[str, ...] = tuple(result.stdout.splitlines())

    assert result.returncode == 0, result.stderr
    assert "--config=sample.yaml" in candidates


def test_bash_completion_completes_interface_forms() -> None:
    """Bash補完が--interfaceの分離形式と等号形式でNIC候補を返すことを確認する。"""
    loopback_path: pathlib.Path = pathlib.Path("/sys/class/net/lo")
    assert loopback_path.exists()

    separated_command: str = (
        'source "$1"; '
        'COMP_WORDS=(setgcl --interface l); '
        'COMP_CWORD=2; '
        '_setgcl; '
        'printf \'%s\\n\' "${COMPREPLY[@]}"'
    )
    separated_result: subprocess.CompletedProcess[str] = subprocess.run(
        (
            "bash",
            "-c",
            separated_command,
            "bash",
            str(BASH_COMPLETION_PATH),
        ),
        stdin=subprocess.DEVNULL,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        timeout=5.0,
        check=False,
    )
    separated_candidates: Tuple[str, ...] = tuple(
        separated_result.stdout.splitlines()
    )

    equals_command: str = (
        'source "$1"; '
        'COMP_WORDS=(setgcl --interface=l); '
        'COMP_CWORD=1; '
        '_setgcl; '
        'printf \'%s\\n\' "${COMPREPLY[@]}"'
    )
    equals_result: subprocess.CompletedProcess[str] = subprocess.run(
        ("bash", "-c", equals_command, "bash", str(BASH_COMPLETION_PATH)),
        stdin=subprocess.DEVNULL,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        timeout=5.0,
        check=False,
    )
    equals_candidates: Tuple[str, ...] = tuple(equals_result.stdout.splitlines())

    assert separated_result.returncode == 0, separated_result.stderr
    assert equals_result.returncode == 0, equals_result.stderr
    assert "lo" in separated_candidates
    assert "--interface=lo" in equals_candidates


def test_zsh_completion_defines_current_cli_options() -> None:
    """Zsh補完が確定済みCLIオプションとNIC候補生成処理を持つことを確認する。"""
    content: str = _read_project_file("compl/_setgcl")
    option: str

    for option in EXPECTED_OPTIONS:
        assert option in content

    assert "#compdef setgcl" in content
    assert "_arguments" in content
    assert "/sys/class/net/*(N:t)" in content
    assert "_files -g \"*.{yaml,yml}\"" in content
    assert "_describe 'network interface' interfaces" in content


def test_completion_makefile_installs_bash_and_zsh_files() -> None:
    """compl MakefileがBashとZshの補完定義を導入対象にすることを確認する。"""
    content: str = _read_project_file("compl/Makefile.am")

    assert "bashcompletiondir = @BASH_COMPLETION_DIR@" in content
    assert "zshcompletiondir = @ZSH_COMPLETION_DIR@" in content
    assert "dist_bashcompletion_DATA" in content
    assert "dist_zshcompletion_DATA" in content
    assert "\tsetgcl" in content
    assert "\t_setgcl" in content


def test_debian_completion_packaging() -> None:
    """DEBパッケージがUbuntu向けZsh配置先と補完用推奨パッケージを定義する。"""
    rules: str = _read_project_file("debian/rules")
    control: str = _read_project_file("debian/control")

    assert "--with-zsh-completion-dir=/usr/share/zsh/vendor-completions" in rules
    assert "Suggests:" in control
    assert "bash-completion" in control
    assert "zsh" in control


def test_rpm_completion_packaging() -> None:
    """RPMパッケージが補完定義を収録し推奨パッケージを定義することを確認する。"""
    spec: str = _read_project_file("rpm/setgcl.spec.in")

    assert "Suggests:       bash-completion" in spec
    assert "Suggests:       zsh" in spec
    assert "%{_datadir}/bash-completion/completions/setgcl" in spec
    assert "%{_datadir}/zsh/site-functions/_setgcl" in spec
