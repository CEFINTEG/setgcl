#!/usr/bin/env bash
# -*- coding:utf-8 mode:bash -*-
# SPDX-License-Identifier: BSD-2-Clause
# Copyright (c) 2026 National Institute of Advanced Industrial Science and Technology (AIST)

set -euo pipefail

SCRIPT_PATH="${BASH_SOURCE[0]}"
if [[ "${SCRIPT_PATH}" == */* ]]; then
    SCRIPT_DIR="${SCRIPT_PATH%/*}"
else
    SCRIPT_DIR="."
fi
SCRIPT_DIR="$(cd -- "${SCRIPT_DIR}" && pwd)"

#
# 実行環境から暗黙にパッケージ形式を判定せず, runnerまたは利用者が
# CT_PLATFORMで明示したplatform設定を読み込む。
#
# shellcheck source=tests/ct/ct-config-common.sh
source "${SCRIPT_DIR}/ct-config-common.sh"

case "${CT_PLATFORM:-}" in
    rpm)
        # shellcheck source=tests/ct/ct-config-rpm.sh
        source "${SCRIPT_DIR}/ct-config-rpm.sh"
        ;;
    deb)
        # shellcheck source=tests/ct/ct-config-deb.sh
        source "${SCRIPT_DIR}/ct-config-deb.sh"
        ;;
    *)
        printf 'CT_PLATFORM must be set to rpm or deb.\n' >&2
        exit 2
        ;;
esac
