#!/usr/bin/env bash
# -*- coding:utf-8 mode:bash -*-
# SPDX-License-Identifier: BSD-2-Clause
# Copyright (c) 2026 National Institute of Advanced Industrial Science and Technology (AIST)

set -euo pipefail

CT_SUITE_PASS=0
CT_SUITE_FAIL=0
CT_SUITE_SKIP=0

ct_suite_run()
{
    local script="$1"
    local test_name
    local status

    test_name="${script##*/}"
    test_name="${test_name%.sh}"
    printf '[SUITE-TEST] %s\n' "${test_name^^}"

    set +e
    env CT_PLATFORM="${CT_PLATFORM}" \
        CT_PACKAGE_DIR="${CT_PACKAGE_DIR}" \
        CT_INTERFACE_PRIMARY="${CT_INTERFACE_PRIMARY}" \
        CT_INTERFACE_SECONDARY="${CT_INTERFACE_SECONDARY}" \
        "${script}"
    status=$?
    set -e

    case "${status}" in
        0)
            ((CT_SUITE_PASS += 1))
            ;;
        77)
            ((CT_SUITE_SKIP += 1))
            ;;
        *)
            ((CT_SUITE_FAIL += 1))
            ;;
    esac
}

ct_suite_summary()
{
    printf '[SUMMARY] PASS=%d FAIL=%d SKIP=%d\n' \
        "${CT_SUITE_PASS}" "${CT_SUITE_FAIL}" "${CT_SUITE_SKIP}"

    if (( CT_SUITE_FAIL != 0 )); then
        printf '[SUITE-RESULT] FAIL\n' >&2
        return 1
    fi

    printf '[SUITE-RESULT] PASS\n'
    return 0
}
