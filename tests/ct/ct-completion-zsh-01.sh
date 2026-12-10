#!/usr/bin/env bash
# -*- coding:utf-8 mode:bash -*-
# SPDX-License-Identifier: BSD-2-Clause
# Copyright (c) 2026 National Institute of Advanced Industrial Science and Technology (AIST)

set -euo pipefail
SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
source "${SCRIPT_DIR}/ct-config.sh"
source "${SCRIPT_DIR}/ct-common.sh"

TEST_ID="CT-COMPLETION-ZSH-01"
ct_begin "${TEST_ID}" "Zsh completion installation and loading"
ct_assert_file_exists "${CT_ZSH_COMPLETION_FILE}" "Zsh completion definition exists"

ct_run_capture syntax_output syntax_status zsh -n "${CT_ZSH_COMPLETION_FILE}"
ct_assert_text_equals "${syntax_status}" "0" "Zsh completion syntax check"

zsh_dir="${CT_ZSH_COMPLETION_FILE%/*}"
ct_run_capture load_output load_status zsh -f -c \
    "fpath=(${zsh_dir} \$fpath); autoload -Uz compinit; compinit -D; autoload -Uz _setgcl; whence -w _setgcl"
ct_assert_text_equals "${load_status}" "0" "Zsh completion function can be loaded"
ct_assert_text_contains "${load_output}" "_setgcl: function" \
    "Zsh recognizes _setgcl as a completion function"

completion_text="$(cat "${CT_ZSH_COMPLETION_FILE}")"
for option in --config --interface --verbose --version; do
    ct_assert_text_contains "${completion_text}" "${option}" "Zsh completion defines option"
done
ct_finish "${TEST_ID}"
