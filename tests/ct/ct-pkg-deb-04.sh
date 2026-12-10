#!/usr/bin/env bash
# -*- coding:utf-8 mode:bash -*-
# SPDX-License-Identifier: BSD-2-Clause
# Copyright (c) 2026 National Institute of Advanced Industrial Science and Technology (AIST)

set -euo pipefail
SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
source "${SCRIPT_DIR}/ct-config.sh"
source "${SCRIPT_DIR}/ct-common.sh"

TEST_ID="CT-PKG-DEB-04"
ct_begin "${TEST_ID}" "DEB package removal preserves user configuration"
ct_assert_file_exists "${CT_DEB_PACKAGE_PATH}" "Required DEB package exists"
ct_run_or_fatal "${TEST_ID}" "Installing DEB package ${CT_DEB_PACKAGE_PATH}" \
    env DEBIAN_FRONTEND=noninteractive apt-get install -y "${CT_DEB_PACKAGE_PATH}"

cat > "${CT_CONFIG_FILE}" <<'EOF_CONFIG'
# user managed configuration for package removal CT
version: 2
EOF_CONFIG
ct_assert_file_exists "${CT_CONFIG_FILE}" "User configuration file exists"

ct_run_or_fatal "${TEST_ID}" "Removing DEB package ${CT_PACKAGE_NAME}" \
    env DEBIAN_FRONTEND=noninteractive apt-get remove -y "${CT_PACKAGE_NAME}"
ct_assert_directory_exists "${CT_CONFIG_DIR}" "Configuration directory is preserved"
ct_assert_file_exists "${CT_CONFIG_FILE}" "User configuration file is preserved"
ct_assert_path_absent "${CT_DOC_DIR}" "Package documentation is removed"
ct_assert_path_absent "/usr/bin/setgcl" "setgcl executable is removed"
ct_assert_path_absent "${CT_SYSTEMD_UNIT_FILE}" "systemd unit is removed"

rm -f -- "${CT_CONFIG_FILE}"
rmdir -- "${CT_CONFIG_DIR}"
ct_finish "${TEST_ID}"
