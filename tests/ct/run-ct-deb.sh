#!/usr/bin/env bash
# -*- coding:utf-8 mode:bash -*-
# SPDX-License-Identifier: BSD-2-Clause
# Copyright (c) 2026 National Institute of Advanced Industrial Science and Technology (AIST)

set -euo pipefail
SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
export CT_PLATFORM=deb
export CT_PACKAGE_DIR="${CT_PACKAGE_DIR:-.}"

source "${SCRIPT_DIR}/ct-config.sh"
source "${SCRIPT_DIR}/ct-common.sh"
source "${SCRIPT_DIR}/ct-runner-common.sh"

printf '[SUITE] setgcl DEB CT\n'
printf '[INFO] Test environment: %s\n' "${CT_OS_DESCRIPTION}"

if (( EUID != 0 )); then
    printf '[SUITE-RESULT] FAIL: root privileges are required\n' >&2
    exit 1
fi
if dpkg-query -W -f='${db:Status-Abbrev}' "${CT_PACKAGE_NAME}" 2>/dev/null | grep -q '^ii'; then
    printf '[SUITE-RESULT] FAIL: setgcl package must not be installed before CT\n' >&2
    exit 1
fi
if [[ ! -f "${CT_DEB_PACKAGE_PATH}" ]]; then
    printf '[SUITE-RESULT] FAIL: DEB package file does not exist: %s\n' "${CT_DEB_PACKAGE_PATH}" >&2
    exit 1
fi
if [[ -e "${CT_CONFIG_DIR}" || -L "${CT_CONFIG_DIR}" ]]; then
    printf '[SUITE-RESULT] FAIL: existing setgcl configuration directory must be removed before CT: %s\n' \
        "${CT_CONFIG_DIR}" >&2
    exit 1
fi

for script in \
    ct-pkg-deb-01.sh \
    ct-pkg-deb-02.sh \
    ct-pkg-deb-03.sh \
    ct-pkg-deb-04.sh
do
    ct_suite_run "${SCRIPT_DIR}/${script}"
done

if (( CT_SUITE_FAIL == 0 )); then
    printf '[INFO] Installing DEB package for functional test setup: %s\n' "${CT_DEB_PACKAGE_PATH}"
    if ! env DEBIAN_FRONTEND=noninteractive apt-get install -y "${CT_DEB_PACKAGE_PATH}"; then
        printf '[FAIL] Functional test package setup failed\n' >&2
        ((CT_SUITE_FAIL += 1))
    fi
fi

if (( CT_SUITE_FAIL == 0 )); then
    ct_suite_run "${SCRIPT_DIR}/ct-prerequisite.sh"
fi

if (( CT_SUITE_FAIL == 0 )); then
    for script in \
        ct-cli-01.sh \
        ct-func-01.sh \
        ct-func-02.sh \
        ct-func-03.sh \
        ct-func-04.sh \
        ct-func-05.sh \
        ct-systemd-01.sh \
        ct-completion-bash-01.sh \
        ct-completion-zsh-01.sh
    do
        ct_suite_run "${SCRIPT_DIR}/${script}"
    done
fi

ct_suite_summary
