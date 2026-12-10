#!/usr/bin/env bash
# -*- coding:utf-8 mode:bash -*-
# SPDX-License-Identifier: BSD-2-Clause
# Copyright (c) 2026 National Institute of Advanced Industrial Science and Technology (AIST)

set -euo pipefail
SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
source "${SCRIPT_DIR}/ct-config.sh"
source "${SCRIPT_DIR}/ct-common.sh"

TEST_ID="CT-COMPLETION-BASH-01"
ct_begin "${TEST_ID}" "Bash completion from installed definition"
ct_assert_file_exists "${CT_BASH_COMPLETION_FILE}" "Bash completion definition exists"

if [[ -f /usr/share/bash-completion/bash_completion ]]; then
    # shellcheck disable=SC1091
    source /usr/share/bash-completion/bash_completion
else
    ct_fail "bash-completion runtime file is not installed"
    ct_finish "${TEST_ID}"
fi
# shellcheck disable=SC1090
source "${CT_BASH_COMPLETION_FILE}"

COMP_WORDS=(setgcl --inter)
COMP_CWORD=1
_setgcl
option_candidates="$(printf '%s\n' "${COMPREPLY[@]}")"
ct_assert_text_contains "${option_candidates}" "--interface" \
    "Bash completion suggests --interface"

COMP_WORDS=(setgcl --interface '')
COMP_CWORD=2
_setgcl
interface_candidates="$(printf '%s\n' "${COMPREPLY[@]}")"
ct_assert_text_contains "${interface_candidates}" "${CT_INTERFACE_PRIMARY}" \
    "Bash completion suggests primary interface"
ct_assert_text_contains "${interface_candidates}" "${CT_INTERFACE_SECONDARY}" \
    "Bash completion suggests secondary interface"

COMP_WORDS=(setgcl --interface=)
COMP_CWORD=1
_setgcl
interface_equals_candidates="$(printf '%s\n' "${COMPREPLY[@]}")"
ct_assert_text_contains "${interface_equals_candidates}" \
    "--interface=${CT_INTERFACE_PRIMARY}" \
    "Bash completion supports --interface=value"

ct_finish "${TEST_ID}"
