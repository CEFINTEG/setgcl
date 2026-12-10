#!/usr/bin/env bash
# -*- coding:utf-8 mode:bash -*-
# SPDX-License-Identifier: BSD-2-Clause
# Copyright (c) 2026 National Institute of Advanced Industrial Science and Technology (AIST)

set -euo pipefail

#
# RPM/DEBで共通する実機試験対象値を定義する。
# パッケージファイルは探索せず, 試験対象版数に対応する名称を明示する。
#
CT_PACKAGE_NAME="setgcl"
CT_PACKAGE_VERSION="0.1.0"
CT_RPM_RELEASE="1.el9"
CT_DEB_REVISION="1"
CT_RPM_PACKAGE_FILE="setgcl-${CT_PACKAGE_VERSION}-${CT_RPM_RELEASE}.noarch.rpm"
CT_DEB_PACKAGE_FILE="setgcl_${CT_PACKAGE_VERSION}-${CT_DEB_REVISION}_all.deb"
CT_PACKAGE_DIR="${CT_PACKAGE_DIR:-.}"

CT_CONFIG_DIR="/etc/setgcl"
CT_CONFIG_FILE="${CT_CONFIG_DIR}/setgcl.yaml"
CT_DOC_DIR="/usr/share/doc/setgcl"
CT_EXAMPLES_DIR="${CT_DOC_DIR}/examples"
CT_EXAMPLE_CONFIG_FILE="${CT_EXAMPLES_DIR}/setgcl.yaml.example"
CT_DEVICE_PROFILE_FILE="/usr/share/setgcl/device-profiles/intel-i225-lm.yaml"
CT_SYSTEMD_PACKAGE_UNIT="setgcl@.service"
CT_SYSTEMD_UNIT_FILE="/usr/lib/systemd/system/${CT_SYSTEMD_PACKAGE_UNIT}"
CT_BASH_COMPLETION_FILE="/usr/share/bash-completion/completions/setgcl"

CT_INTERFACE_PRIMARY="${CT_INTERFACE_PRIMARY:-tsnnic0}"
CT_INTERFACE_SECONDARY="${CT_INTERFACE_SECONDARY:-tsnnic1}"
CT_INTERFACE_MISSING="${CT_INTERFACE_MISSING:-ctmissing0}"
CT_SYSTEMD_RUNTIME_UNIT="setgcl@${CT_INTERFACE_PRIMARY}.service"

CT_RPM_PACKAGE_PATH="${CT_PACKAGE_DIR%/}/${CT_RPM_PACKAGE_FILE}"
CT_DEB_PACKAGE_PATH="${CT_PACKAGE_DIR%/}/${CT_DEB_PACKAGE_FILE}"
