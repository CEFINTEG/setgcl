#!/usr/bin/env bash
# -*- coding:utf-8 mode:bash -*-
# SPDX-License-Identifier: BSD-2-Clause
# Copyright (c) 2026 National Institute of Advanced Industrial Science and Technology (AIST)

set -euo pipefail
SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
source "${SCRIPT_DIR}/ct-config.sh"
source "${SCRIPT_DIR}/ct-common.sh"

TEST_ID="CT-CLI-01"
ct_begin "${TEST_ID}" "CLI help, version, and argument error"

version_output="$(setgcl --version)"
ct_assert_text_equals "${version_output}" "setgcl ${CT_PACKAGE_VERSION}" "setgcl version"

help_output="$(setgcl --help)"
for option in --config --interface --verbose --version --help; do
    ct_assert_text_contains "${help_output}" "${option}" "Help contains option"
done

ct_run_capture error_output error_status setgcl
ct_assert_text_equals "${error_status}" "2" "Missing required --config exits with status 2"
ct_assert_text_contains "${error_output}" "--config" "Argument error mentions --config"
ct_finish "${TEST_ID}"
