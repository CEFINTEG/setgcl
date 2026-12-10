#!/usr/bin/env bash
# -*- coding:utf-8 mode:bash -*-
# SPDX-License-Identifier: BSD-2-Clause
# Copyright (c) 2026 National Institute of Advanced Industrial Science and Technology (AIST)

set -euo pipefail
SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
source "${SCRIPT_DIR}/ct-config.sh"
source "${SCRIPT_DIR}/ct-common.sh"

TEST_ID="CT-PKG-DEB-02"
ct_begin "${TEST_ID}" "DEB package installation and service state"
ct_assert_file_exists "${CT_DEB_PACKAGE_PATH}" "Required DEB package exists"
ct_run_or_fatal "${TEST_ID}" "Installing DEB package ${CT_DEB_PACKAGE_PATH}" \
    env DEBIAN_FRONTEND=noninteractive apt-get install -y "${CT_DEB_PACKAGE_PATH}"

installed_version="$(dpkg-query -W -f='${Version}' "${CT_PACKAGE_NAME}")"
ct_assert_text_equals "${installed_version}" "${CT_PACKAGE_VERSION}-${CT_DEB_REVISION}" \
    "Installed DEB version"
ct_assert_service_disabled_inactive "${CT_SYSTEMD_RUNTIME_UNIT}"
ct_finish "${TEST_ID}"
