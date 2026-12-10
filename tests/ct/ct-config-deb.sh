#!/usr/bin/env bash
# -*- coding:utf-8 mode:bash -*-
# SPDX-License-Identifier: BSD-2-Clause
# Copyright (c) 2026 National Institute of Advanced Industrial Science and Technology (AIST)

set -euo pipefail

#
# Ubuntu 24.04向けのsystemd構成およびパッケージ配置を定義する。
#
CT_OS_DESCRIPTION="Ubuntu 24.04"
CT_OS_ID="ubuntu"
CT_OS_VERSION_ID="24.04"
CT_PTP4L_UNIT="${CT_PTP4L_UNIT:-ptp4l@${CT_INTERFACE_PRIMARY}.service}"
CT_PTP_WAIT_READY_UNIT="${CT_PTP_WAIT_READY_UNIT:-ptp-wait-ready@${CT_INTERFACE_PRIMARY}.service}"
CT_ZSH_COMPLETION_FILE="/usr/share/zsh/vendor-completions/_setgcl"
