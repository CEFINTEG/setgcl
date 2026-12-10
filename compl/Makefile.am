# -*- mode: makefile; coding: utf-8; line-endings: unix -*-
# SPDX-License-Identifier: BSD-2-Clause
# Copyright (c) 2026 National Institute of Advanced Industrial Science and Technology (AIST)
#
# This file is distributed under the two-clause BSD license.
# For the full text of the license, see the LICENSE file in the project root directory.
# このファイルは2条項BSDライセンスの下で配布されています。
# ライセンス全文はプロジェクト直下の LICENSE を参照してください。
#
# OpenAI's ChatGPT partially generated this code.
# Author has modified some parts.
# OpenAIのChatGPTがこのコードの一部を生成しました。
# 著者が修正している部分があります。
#
## compl/Makefile.am - Command completion scripts directory

## Bash / Zsh補完スクリプトのインストール先
bashcompletiondir = @BASH_COMPLETION_DIR@
zshcompletiondir = @ZSH_COMPLETION_DIR@

## Bash補完スクリプト
## bash-completionはコマンド名と同名のファイルを読み込む。
dist_bashcompletion_DATA = \
	setgcl

## Zsh補完スクリプト
## Zshは_<command>形式のファイルを補完関数の検索パスから読み込む。
dist_zshcompletion_DATA = \
	_setgcl

EXTRA_DIST =
