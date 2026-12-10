#!/usr/bin/env bash
# -*- coding:utf-8 mode:bash -*-
# SPDX-License-Identifier: BSD-2-Clause
# Copyright (c) 2026 National Institute of Advanced Industrial Science and Technology (AIST)

set -euo pipefail
SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
# shellcheck source=tests/ct/ct-config.sh
source "${SCRIPT_DIR}/ct-config.sh"
# shellcheck source=tests/ct/ct-common.sh
source "${SCRIPT_DIR}/ct-common.sh"

TEST_ID="CT-PKG-RPM-01"
ct_begin "${TEST_ID}" "RPM package contents"
ct_assert_file_exists "${CT_RPM_PACKAGE_PATH}" "Required RPM package exists"

name="$(rpm -qp --queryformat '%{NAME}' "${CT_RPM_PACKAGE_PATH}")"
version="$(rpm -qp --queryformat '%{VERSION}' "${CT_RPM_PACKAGE_PATH}")"
release="$(rpm -qp --queryformat '%{RELEASE}' "${CT_RPM_PACKAGE_PATH}")"
arch="$(rpm -qp --queryformat '%{ARCH}' "${CT_RPM_PACKAGE_PATH}")"
contents="$(rpm -qlp "${CT_RPM_PACKAGE_PATH}")"
requires="$(rpm -qp --requires "${CT_RPM_PACKAGE_PATH}")"
suggests="$(rpm -qp --suggests "${CT_RPM_PACKAGE_PATH}")"

ct_assert_text_equals "${name}" "${CT_PACKAGE_NAME}" "RPM package name"
ct_assert_text_equals "${version}" "${CT_PACKAGE_VERSION}" "RPM package version"
ct_assert_text_equals "${release}" "${CT_RPM_RELEASE}" "RPM package release"
ct_assert_text_equals "${arch}" "noarch" "RPM package architecture"

for path in \
    "${CT_CONFIG_DIR}" \
    "/usr/bin/setgcl" \
    "${CT_SYSTEMD_UNIT_FILE}" \
    "${CT_DEVICE_PROFILE_FILE}" \
    "${CT_BASH_COMPLETION_FILE}" \
    "${CT_ZSH_COMPLETION_FILE}" \
    "${CT_EXAMPLE_CONFIG_FILE}"
do
    ct_assert_text_contains "${contents}" "${path}" "RPM contains required path"
done
ct_assert_text_contains "${contents}" "/setgcl/schema/setgcl-config.schema.json" \
    "RPM contains user configuration JSON Schema"
ct_assert_text_contains "${contents}" "/setgcl/schema/device-profile.schema.json" \
    "RPM contains device profile JSON Schema"

for dependency in python3 python3-pyyaml python3-jsonschema iproute systemd; do
    ct_assert_regex "${requires}" "(^|[[:space:]])${dependency}([[:space:]]|$|[[:space:]][><=])" \
        "RPM requires dependency: ${dependency}"
done
for dependency in bash-completion zsh; do
    ct_assert_regex "${suggests}" "(^|[[:space:]])${dependency}([[:space:]]|$)" \
        "RPM suggests dependency: ${dependency}"
done

ct_finish "${TEST_ID}"
