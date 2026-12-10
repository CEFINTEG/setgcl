#!/usr/bin/env bash
# -*- coding:utf-8 mode:bash -*-
# SPDX-License-Identifier: BSD-2-Clause
# Copyright (c) 2026 National Institute of Advanced Industrial Science and Technology (AIST)

set -euo pipefail
SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
source "${SCRIPT_DIR}/ct-config.sh"
source "${SCRIPT_DIR}/ct-common.sh"

TEST_ID="CT-PKG-RPM-03"
ct_begin "${TEST_ID}" "RPM package removal with empty configuration directory"
ct_assert_directory_exists "${CT_CONFIG_DIR}" "Required configuration directory exists"
ct_run_or_fatal "${TEST_ID}" "Removing RPM package ${CT_PACKAGE_NAME}" \
    dnf remove -y "${CT_PACKAGE_NAME}"

for path in \
    "${CT_CONFIG_DIR}" \
    "/usr/bin/setgcl" \
    "${CT_SYSTEMD_UNIT_FILE}" \
    "${CT_DEVICE_PROFILE_FILE}" \
    "${CT_BASH_COMPLETION_FILE}" \
    "${CT_ZSH_COMPLETION_FILE}" \
    "${CT_DOC_DIR}"
do
    ct_assert_path_absent "${path}"
done
ct_finish "${TEST_ID}"
