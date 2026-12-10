#!/usr/bin/env bash
# -*- coding:utf-8 mode:bash -*-
# SPDX-License-Identifier: BSD-2-Clause
# Copyright (c) 2026 National Institute of Advanced Industrial Science and Technology (AIST)

set -euo pipefail

#
# AlmaLinux 9.6向けのsystemd構成およびパッケージ配置を定義する。
#
CT_OS_DESCRIPTION="AlmaLinux 9.6"
CT_OS_ID="almalinux"
CT_OS_VERSION_ID="9.6"
CT_PTP4L_UNIT="${CT_PTP4L_UNIT:-ptp4l.service}"
CT_PTP_WAIT_READY_UNIT="${CT_PTP_WAIT_READY_UNIT:-ptp-wait-ready.service}"
CT_ZSH_COMPLETION_FILE="/usr/share/zsh/site-functions/_setgcl"
