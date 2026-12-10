#!/usr/bin/env bash
# -*- coding:utf-8 mode:bash -*-
# SPDX-License-Identifier: BSD-2-Clause
# Copyright (c) 2026 National Institute of Advanced Industrial Science and Technology (AIST)

set -euo pipefail
SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
source "${SCRIPT_DIR}/ct-config.sh"
source "${SCRIPT_DIR}/ct-common.sh"

TEST_ID="CT-SYSTEMD-01"
ct_begin "${TEST_ID}" "systemd integration with ptp-wait-ready"
ct_require_no_taprio "${TEST_ID}" "${CT_INTERFACE_PRIMARY}"
ct_assert_path_absent "${CT_CONFIG_FILE}" "Systemd CT does not overwrite an existing user configuration"

ptp_was_active=0
if systemctl is-active --quiet "${CT_PTP_WAIT_READY_UNIT}"; then
    ptp_was_active=1
fi

cleanup()
{
    if systemctl is-active --quiet "${CT_SYSTEMD_RUNTIME_UNIT}"; then
        if ! systemctl stop "${CT_SYSTEMD_RUNTIME_UNIT}"; then
            printf '[WARN] Cleanup failed to stop %s\n' "${CT_SYSTEMD_RUNTIME_UNIT}" >&2
        fi
    fi
    ct_cleanup_taprio_quietly "${CT_INTERFACE_PRIMARY}"
    rm -f -- "${CT_CONFIG_FILE}"

    if (( ptp_was_active != 0 )); then
        if ! systemctl is-active --quiet "${CT_PTP_WAIT_READY_UNIT}"; then
            if ! systemctl start "${CT_PTP_WAIT_READY_UNIT}"; then
                printf '[WARN] Cleanup failed to restore active state for %s\n' \
                    "${CT_PTP_WAIT_READY_UNIT}" >&2
            fi
        fi
    elif systemctl is-active --quiet "${CT_PTP_WAIT_READY_UNIT}"; then
        if ! systemctl stop "${CT_PTP_WAIT_READY_UNIT}"; then
            printf '[WARN] Cleanup failed to restore inactive state for %s\n' \
                "${CT_PTP_WAIT_READY_UNIT}" >&2
        fi
    fi
}
trap cleanup EXIT

ct_write_single_interface_config "${CT_CONFIG_FILE}" "${CT_INTERFACE_PRIMARY}"
ct_assert_file_exists "${CT_CONFIG_FILE}" "Systemd CT configuration is created"

requires_output="$(systemctl show "${CT_SYSTEMD_RUNTIME_UNIT}" --property=Requires --value)"
after_output="$(systemctl show "${CT_SYSTEMD_RUNTIME_UNIT}" --property=After --value)"
ct_assert_text_contains "${requires_output}" "${CT_PTP_WAIT_READY_UNIT}" \
    "setgcl unit requires ptp-wait-ready"
ct_assert_text_contains "${after_output}" "${CT_PTP_WAIT_READY_UNIT}" \
    "setgcl unit starts after ptp-wait-ready"

if systemctl is-active --quiet "${CT_PTP_WAIT_READY_UNIT}"; then
    ct_run_or_fatal "${TEST_ID}" "Stopping PTP readiness unit before dependency-start test" \
        systemctl stop "${CT_PTP_WAIT_READY_UNIT}"
fi
if systemctl is-failed --quiet "${CT_PTP_WAIT_READY_UNIT}"; then
    ct_run_or_fatal "${TEST_ID}" "Resetting failed state for ${CT_PTP_WAIT_READY_UNIT}" \
        systemctl reset-failed "${CT_PTP_WAIT_READY_UNIT}"
fi
if systemctl is-failed --quiet "${CT_SYSTEMD_RUNTIME_UNIT}"; then
    ct_run_or_fatal "${TEST_ID}" "Resetting failed state for ${CT_SYSTEMD_RUNTIME_UNIT}" \
        systemctl reset-failed "${CT_SYSTEMD_RUNTIME_UNIT}"
fi

journal_since="$(date '+%Y-%m-%d %H:%M:%S')"
ct_run_or_fatal "${TEST_ID}" "Starting systemd unit ${CT_SYSTEMD_RUNTIME_UNIT}" \
    systemctl start "${CT_SYSTEMD_RUNTIME_UNIT}"

ptp_state="$(systemctl is-active "${CT_PTP_WAIT_READY_UNIT}")"
active_state="$(systemctl is-active "${CT_SYSTEMD_RUNTIME_UNIT}")"
sub_state="$(systemctl show "${CT_SYSTEMD_RUNTIME_UNIT}" --property=SubState --value)"
ct_assert_text_equals "${ptp_state}" "active" \
    "ptp-wait-ready is activated by setgcl dependency"
ct_assert_text_equals "${active_state}" "active" "setgcl systemd active state"
ct_assert_text_equals "${sub_state}" "exited" "setgcl systemd sub state"
ct_assert_default_taprio "${CT_INTERFACE_PRIMARY}"

ptp_journal="$(journalctl -u "${CT_PTP_WAIT_READY_UNIT}" --since "${journal_since}" --no-pager)"
setgcl_journal="$(journalctl -u "${CT_SYSTEMD_RUNTIME_UNIT}" --since "${journal_since}" --no-pager)"
ct_assert_text_contains "${ptp_journal}" "PTP ready:" \
    "ptp-wait-ready completed during dependency start"
ct_assert_text_contains "${setgcl_journal}" \
    "GCL applied successfully: interface=${CT_INTERFACE_PRIMARY}" \
    "journal contains successful GCL application message"

ct_run_or_fatal "${TEST_ID}" "Stopping systemd unit ${CT_SYSTEMD_RUNTIME_UNIT}" \
    systemctl stop "${CT_SYSTEMD_RUNTIME_UNIT}"
ct_run_capture stopped_output stopped_status systemctl is-active "${CT_SYSTEMD_RUNTIME_UNIT}"
ct_assert_text_equals "${stopped_output}" "inactive" "setgcl unit becomes inactive after stop"
ct_assert_default_taprio "${CT_INTERFACE_PRIMARY}"

ct_remove_ct_taprio "${CT_INTERFACE_PRIMARY}"
rm -f -- "${CT_CONFIG_FILE}"
ct_finish "${TEST_ID}"
