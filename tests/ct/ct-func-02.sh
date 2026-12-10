#!/usr/bin/env bash
# -*- coding:utf-8 mode:bash -*-
# SPDX-License-Identifier: BSD-2-Clause
# Copyright (c) 2026 National Institute of Advanced Industrial Science and Technology (AIST)

set -euo pipefail
SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
source "${SCRIPT_DIR}/ct-config.sh"
source "${SCRIPT_DIR}/ct-common.sh"

TEST_ID="CT-FUNC-02"
ct_begin "${TEST_ID}" "Apply one interface-group GCL to two interfaces"
for interface in "${CT_INTERFACE_PRIMARY}" "${CT_INTERFACE_SECONDARY}"; do
    ct_require_no_taprio "${TEST_ID}" "${interface}"
done

temp_dir="$(mktemp -d /tmp/setgcl-ct-func-02.XXXXXX)"
config_file="${temp_dir}/setgcl.yaml"

cleanup()
{
    ct_cleanup_taprio_quietly "${CT_INTERFACE_PRIMARY}"
    ct_cleanup_taprio_quietly "${CT_INTERFACE_SECONDARY}"
    rm -rf -- "${temp_dir}"
}
trap cleanup EXIT
ct_write_dual_interface_config \
    "${config_file}" "${CT_INTERFACE_PRIMARY}" "${CT_INTERFACE_SECONDARY}"

ct_run_capture command_output command_status setgcl --config "${config_file}"
ct_assert_text_equals "${command_status}" "0" "setgcl exits successfully"
for interface in "${CT_INTERFACE_PRIMARY}" "${CT_INTERFACE_SECONDARY}"; do
    ct_assert_text_contains "${command_output}" \
        "GCL applied successfully: interface=${interface}" \
        "setgcl reports successful application"
    ct_assert_default_taprio "${interface}"
    ct_remove_ct_taprio "${interface}"
done
rm -rf -- "${temp_dir}"
ct_finish "${TEST_ID}"
