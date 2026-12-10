#!/usr/bin/env bash
# -*- coding:utf-8 mode:bash -*-
# SPDX-License-Identifier: BSD-2-Clause
# Copyright (c) 2026 National Institute of Advanced Industrial Science and Technology (AIST)

set -euo pipefail
SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
source "${SCRIPT_DIR}/ct-config.sh"
source "${SCRIPT_DIR}/ct-common.sh"

TEST_ID="CT-FUNC-05"
ct_begin "${TEST_ID}" "Reject an unsupported configuration version"
ct_require_no_taprio "${TEST_ID}" "${CT_INTERFACE_PRIMARY}"
temp_dir="$(mktemp -d /tmp/setgcl-ct-func-05.XXXXXX)"
config_file="${temp_dir}/setgcl.yaml"

cleanup()
{
    ct_cleanup_taprio_quietly "${CT_INTERFACE_PRIMARY}"
    rm -rf -- "${temp_dir}"
}
trap cleanup EXIT
cat > "${config_file}" <<EOF_CONFIG
version: 2
interface_groups:
  - name: ct-default
    interfaces:
      - name: ${CT_INTERFACE_PRIMARY}
EOF_CONFIG

ct_run_capture command_output command_status \
    setgcl --config "${config_file}" --interface "${CT_INTERFACE_PRIMARY}"
ct_assert_text_equals "${command_status}" "10" "Configuration error exits with status 10"
ct_assert_text_contains "${command_output}" "Configuration error:" \
    "Configuration error message is reported"
ct_assert_no_taprio "${CT_INTERFACE_PRIMARY}"
rm -rf -- "${temp_dir}"
ct_finish "${TEST_ID}"
