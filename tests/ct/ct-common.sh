#!/usr/bin/env bash
# -*- coding:utf-8 mode:bash -*-
# SPDX-License-Identifier: BSD-2-Clause
# Copyright (c) 2026 National Institute of Advanced Industrial Science and Technology (AIST)

set -euo pipefail

CT_CURRENT_FAILED=0

ct_begin()
{
    local test_id="$1"
    local description="$2"

    CT_CURRENT_FAILED=0
    printf '[TEST] %s %s\n' "${test_id}" "${description}"
}

ct_info()
{
    printf '[INFO] %s\n' "$*"
}

ct_pass()
{
    printf '[PASS] %s\n' "$*"
}

ct_fail()
{
    CT_CURRENT_FAILED=1
    printf '[FAIL] %s\n' "$*" >&2
}

ct_finish()
{
    local test_id="$1"

    if (( CT_CURRENT_FAILED != 0 )); then
        printf '[RESULT] %s FAIL\n' "${test_id}" >&2
        exit 1
    fi

    printf '[RESULT] %s PASS\n' "${test_id}"
    exit 0
}

ct_assert_file_exists()
{
    local path="$1"
    local description="${2:-File exists: ${path}}"

    if [[ -f "${path}" ]]; then
        ct_pass "${description}"
    else
        ct_fail "${description}: ${path}"
    fi
}

ct_assert_directory_exists()
{
    local path="$1"
    local description="${2:-Directory exists: ${path}}"

    if [[ -d "${path}" ]]; then
        ct_pass "${description}"
    else
        ct_fail "${description}: ${path}"
    fi
}

ct_assert_path_absent()
{
    local path="$1"
    local description="${2:-Path does not exist: ${path}}"

    if [[ ! -e "${path}" && ! -L "${path}" ]]; then
        ct_pass "${description}"
    else
        ct_fail "${description}: ${path}"
    fi
}

ct_assert_text_equals()
{
    local actual="$1"
    local expected="$2"
    local description="$3"

    if [[ "${actual}" == "${expected}" ]]; then
        ct_pass "${description}: ${actual}"
    else
        ct_fail "${description}: expected='${expected}' actual='${actual}'"
    fi
}

ct_assert_text_contains()
{
    local text="$1"
    local expected="$2"
    local description="$3"

    if [[ "${text}" == *"${expected}"* ]]; then
        ct_pass "${description}: ${expected}"
    else
        ct_fail "${description}: missing '${expected}'"
    fi
}

ct_assert_text_not_contains()
{
    local text="$1"
    local unexpected="$2"
    local description="$3"

    if [[ "${text}" != *"${unexpected}"* ]]; then
        ct_pass "${description}"
    else
        ct_fail "${description}: unexpected '${unexpected}'"
    fi
}

ct_assert_regex()
{
    local text="$1"
    local pattern="$2"
    local description="$3"

    if grep -Eq -- "${pattern}" <<<"${text}"; then
        ct_pass "${description}"
    else
        ct_fail "${description}: pattern '${pattern}' not found"
    fi
}

ct_assert_command_exists()
{
    local command_name="$1"

    if command -v "${command_name}" >/dev/null 2>&1; then
        ct_pass "Command available: ${command_name}"
    else
        ct_fail "Command not available: ${command_name}"
    fi
}

ct_run_capture()
{
    local output_variable="$1"
    local status_variable="$2"
    shift 2
    local command_output2
    local command_status2

    set +e
    command_output2="$("$@" 2>&1)"
    command_status2=$?
    set -e

    printf -v "${output_variable}" '%s' "${command_output2}"
    printf -v "${status_variable}" '%d' "${command_status2}"
}

ct_run_or_fatal()
{
    local test_id="$1"
    local description="$2"
    shift 2

    ct_info "${description}"
    if "$@"; then
        ct_pass "${description}"
    else
        ct_fail "${description}"
        ct_finish "${test_id}"
    fi
}

ct_require_root()
{
    if (( EUID == 0 )); then
        ct_pass "Running with root privileges"
    else
        ct_fail "Root privileges are required"
    fi
}

ct_install_package()
{
    case "${CT_PLATFORM}" in
        rpm)
            dnf install -y "${CT_RPM_PACKAGE_PATH}"
            ;;
        deb)
            env DEBIAN_FRONTEND=noninteractive apt-get install -y "${CT_DEB_PACKAGE_PATH}"
            ;;
    esac
}

ct_remove_package()
{
    case "${CT_PLATFORM}" in
        rpm)
            dnf remove -y "${CT_PACKAGE_NAME}"
            ;;
        deb)
            env DEBIAN_FRONTEND=noninteractive apt-get remove -y "${CT_PACKAGE_NAME}"
            ;;
    esac
}

ct_assert_service_disabled_inactive()
{
    local unit="$1"
    local enabled_output
    local enabled_status
    local active_output
    local active_status

    ct_run_capture enabled_output enabled_status systemctl is-enabled "${unit}"
    ct_info "systemctl is-enabled exited with status ${enabled_status}"
    ct_assert_text_equals "${enabled_output}" "disabled" "Service is not enabled"

    ct_run_capture active_output active_status systemctl is-active "${unit}"
    ct_info "systemctl is-active exited with status ${active_status}"
    ct_assert_text_equals "${active_output}" "inactive" "Service is not active"
}

ct_interface_has_taprio()
{
    local interface="$1"
    local output

    output="$(tc qdisc show dev "${interface}")"
    grep -Eq '^qdisc taprio .* root' <<<"${output}"
}

ct_assert_no_taprio()
{
    local interface="$1"

    if ct_interface_has_taprio "${interface}"; then
        ct_fail "${interface} already has a TAPRIO root qdisc"
    else
        ct_pass "${interface} does not have TAPRIO root qdisc"
    fi
}

ct_require_no_taprio()
{
    local test_id="$1"
    local interface="$2"

    if ct_interface_has_taprio "${interface}"; then
        ct_fail "Existing TAPRIO root qdisc must not be overwritten: ${interface}"
        ct_finish "${test_id}"
    fi

    ct_pass "${interface} does not have TAPRIO root qdisc"
}

ct_remove_ct_taprio()
{
    local interface="$1"

    if ! ct_interface_has_taprio "${interface}"; then
        return 0
    fi

    ct_info "Removing CT-applied TAPRIO root qdisc from ${interface}"
    if tc qdisc del dev "${interface}" root; then
        ct_pass "Removed TAPRIO root qdisc from ${interface}"
    else
        ct_fail "Failed to remove TAPRIO root qdisc from ${interface}"
    fi
}


ct_cleanup_taprio_quietly()
{
    local interface="$1"

    if ! ct_interface_has_taprio "${interface}"; then
        return 0
    fi

    printf '[INFO] Cleanup: removing TAPRIO root qdisc from %s\n' "${interface}"
    if ! tc qdisc del dev "${interface}" root; then
        printf '[WARN] Cleanup failed for TAPRIO root qdisc: %s\n' "${interface}" >&2
    fi
}

ct_assert_default_taprio()
{
    local interface="$1"
    local output

    output="$(tc -d qdisc show dev "${interface}")"
    ct_info "TAPRIO state for ${interface}: ${output}"

    ct_assert_regex "${output}" '^qdisc taprio 100:root' \
        "${interface} has TAPRIO root qdisc with handle 100"
    ct_assert_regex "${output}" '(^|[[:space:]])(tc|num_tc)[[:space:]]+4([[:space:]]|$)' \
        "${interface} uses four traffic classes"
    ct_assert_regex "${output}" 'flags[[:space:]]+0x2([[:space:]]|$)' \
        "${interface} uses full-offload flag 0x2"
    ct_assert_regex "${output}" 'base-time[[:space:]]+0([[:space:]]|$)' \
        "${interface} base-time is 0"
    ct_assert_regex "${output}" 'cycle-time[[:space:]]+1000000([[:space:]]|$)' \
        "${interface} cycle-time is 1000000 ns"
    ct_assert_regex "${output}" '((0x)?0?3).*300000|300000.*((0x)?0?3)' \
        "${interface} contains gate mask 0x03 for 300000 ns"
    ct_assert_regex "${output}" '((0x)?0?[dD]).*200000|200000.*((0x)?0?[dD])' \
        "${interface} contains gate mask 0x0d for 200000 ns"
    ct_assert_regex "${output}" '((0x)?0?9).*500000|500000.*((0x)?0?9)' \
        "${interface} contains gate mask 0x09 for 500000 ns"
}

ct_write_single_interface_config()
{
    local path="$1"
    local interface="$2"

    cat > "${path}" <<EOF_CONFIG
version: 1
interface_groups:
  - name: ct-default
    interfaces:
      - name: ${interface}
EOF_CONFIG
}

ct_write_dual_interface_config()
{
    local path="$1"
    local first_interface="$2"
    local second_interface="$3"

    cat > "${path}" <<EOF_CONFIG
version: 1
interface_groups:
  - name: ct-default
    interfaces:
      - name: ${first_interface}
      - name: ${second_interface}
EOF_CONFIG
}

ct_write_preflight_failure_config()
{
    local path="$1"
    local valid_interface="$2"
    local missing_interface="$3"

    cat > "${path}" <<EOF_CONFIG
version: 1
interface_groups:
  - name: ct-default
    interfaces:
      - name: ${valid_interface}
      - name: ${missing_interface}
EOF_CONFIG
}
