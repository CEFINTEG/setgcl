#!/usr/bin/env bash
# -*- coding:utf-8 mode:bash -*-
# SPDX-License-Identifier: BSD-2-Clause
# Copyright (c) 2026 National Institute of Advanced Industrial Science and Technology (AIST)

set -euo pipefail
SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
source "${SCRIPT_DIR}/ct-config.sh"
source "${SCRIPT_DIR}/ct-common.sh"

TEST_ID="CT-PREREQUISITE"
ct_begin "${TEST_ID}" "Functional test prerequisites"
ct_require_root

if [[ -r /etc/os-release ]]; then
    os_id="$(. /etc/os-release; printf '%s' "${ID:-}")"
    os_version_id="$(. /etc/os-release; printf '%s' "${VERSION_ID:-}")"
    ct_assert_text_equals "${os_id}" "${CT_OS_ID}" "Linux distribution ID"
    ct_assert_text_equals "${os_version_id}" "${CT_OS_VERSION_ID}" "Linux distribution version"
else
    ct_fail "/etc/os-release is not readable"
fi

for command_name in setgcl tc ip systemctl journalctl ptp4l ptp-wait-ready bash zsh; do
    ct_assert_command_exists "${command_name}"
done
ct_assert_file_exists /usr/share/bash-completion/bash_completion "bash-completion runtime is installed"
ct_assert_file_exists "${CT_BASH_COMPLETION_FILE}" "Bash completion definition is installed"
ct_assert_file_exists "${CT_ZSH_COMPLETION_FILE}" "Zsh completion definition is installed"
ct_assert_file_exists "${CT_DEVICE_PROFILE_FILE}" "Intel I225-LM device profile is installed"
ct_assert_file_exists "${CT_SYSTEMD_UNIT_FILE}" "setgcl systemd template unit is installed"
ct_assert_file_exists "${CT_EXAMPLE_CONFIG_FILE}" "Example configuration is installed"

for interface in "${CT_INTERFACE_PRIMARY}" "${CT_INTERFACE_SECONDARY}"; do
    if [[ -d "/sys/class/net/${interface}" ]]; then
        ct_pass "Network interface exists: ${interface}"
    else
        ct_fail "Network interface does not exist: ${interface}"
    fi

    if ip link show dev "${interface}" >/dev/null 2>&1; then
        ct_pass "ip link can inspect interface: ${interface}"
    else
        ct_fail "ip link cannot inspect interface: ${interface}"
    fi

    ct_assert_no_taprio "${interface}"
done

if [[ ! -e "/sys/class/net/${CT_INTERFACE_MISSING}" ]]; then
    ct_pass "Missing-interface test name is unused: ${CT_INTERFACE_MISSING}"
else
    ct_fail "Missing-interface test name already exists: ${CT_INTERFACE_MISSING}"
fi

if systemctl cat "${CT_PTP4L_UNIT}" >/dev/null 2>&1; then
    ct_pass "PTP service unit exists: ${CT_PTP4L_UNIT}"
else
    ct_fail "PTP service unit does not exist: ${CT_PTP4L_UNIT}"
fi

ct_run_capture ptp4l_state ptp4l_status systemctl is-active "${CT_PTP4L_UNIT}"
ct_assert_text_equals "${ptp4l_state}" "active" "PTP service is active"

if systemctl cat "${CT_PTP_WAIT_READY_UNIT}" >/dev/null 2>&1; then
    ct_pass "PTP readiness service unit exists: ${CT_PTP_WAIT_READY_UNIT}"
else
    ct_fail "PTP readiness service unit does not exist: ${CT_PTP_WAIT_READY_UNIT}"
fi

ct_assert_path_absent "${CT_CONFIG_FILE}" \
    "Systemd CT configuration is absent before functional tests"
ct_finish "${TEST_ID}"
