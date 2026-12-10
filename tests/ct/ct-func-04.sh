#!/usr/bin/env bash
# -*- coding:utf-8 mode:bash -*-
# SPDX-License-Identifier: BSD-2-Clause
# Copyright (c) 2026 National Institute of Advanced Industrial Science and Technology (AIST)

set -euo pipefail
SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
source "${SCRIPT_DIR}/ct-config.sh"
source "${SCRIPT_DIR}/ct-common.sh"

TEST_ID="CT-FUNC-04"
ct_begin "${TEST_ID}" "Preflight rejects a missing interface before applying any GCL"
ct_require_no_taprio "${TEST_ID}" "${CT_INTERFACE_PRIMARY}"
temp_dir="$(mktemp -d /tmp/setgcl-ct-func-04.XXXXXX)"
config_file="${temp_dir}/setgcl.yaml"

cleanup()
{
    ct_cleanup_taprio_quietly "${CT_INTERFACE_PRIMARY}"
    rm -rf -- "${temp_dir}"
}
trap cleanup EXIT
ct_write_preflight_failure_config \
    "${config_file}" "${CT_INTERFACE_PRIMARY}" "${CT_INTERFACE_MISSING}"

ct_run_capture command_output command_status setgcl --config "${config_file}"
ct_assert_text_equals "${command_status}" "11" "Missing interface exits with status 11"
ct_assert_text_contains "${command_output}" \
    "Network interface does not exist: ${CT_INTERFACE_MISSING}" \
    "Missing interface is reported"
ct_assert_no_taprio "${CT_INTERFACE_PRIMARY}"
rm -rf -- "${temp_dir}"
ct_finish "${TEST_ID}"
