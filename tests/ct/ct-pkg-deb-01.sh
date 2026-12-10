#!/usr/bin/env bash
# -*- coding:utf-8 mode:bash -*-
# SPDX-License-Identifier: BSD-2-Clause
# Copyright (c) 2026 National Institute of Advanced Industrial Science and Technology (AIST)

set -euo pipefail
SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
source "${SCRIPT_DIR}/ct-config.sh"
source "${SCRIPT_DIR}/ct-common.sh"

TEST_ID="CT-PKG-DEB-01"
ct_begin "${TEST_ID}" "DEB package contents"
ct_assert_file_exists "${CT_DEB_PACKAGE_PATH}" "Required DEB package exists"

name="$(dpkg-deb -f "${CT_DEB_PACKAGE_PATH}" Package)"
version="$(dpkg-deb -f "${CT_DEB_PACKAGE_PATH}" Version)"
arch="$(dpkg-deb -f "${CT_DEB_PACKAGE_PATH}" Architecture)"
depends="$(dpkg-deb -f "${CT_DEB_PACKAGE_PATH}" Depends)"
suggests="$(dpkg-deb -f "${CT_DEB_PACKAGE_PATH}" Suggests)"
contents="$(dpkg-deb -c "${CT_DEB_PACKAGE_PATH}")"

ct_assert_text_equals "${name}" "${CT_PACKAGE_NAME}" "DEB package name"
ct_assert_text_equals "${version}" "${CT_PACKAGE_VERSION}-${CT_DEB_REVISION}" "DEB package version"
ct_assert_text_equals "${arch}" "all" "DEB package architecture"

for path in \
    "./etc/setgcl/" \
    "./usr/bin/setgcl" \
    "./usr/lib/systemd/system/setgcl@.service" \
    "./usr/share/setgcl/device-profiles/intel-i225-lm.yaml" \
    "./usr/share/bash-completion/completions/setgcl" \
    ".${CT_ZSH_COMPLETION_FILE}" \
    "./usr/share/doc/setgcl/examples/setgcl.yaml.example"
do
    ct_assert_text_contains "${contents}" "${path}" "DEB contains required path"
done
ct_assert_text_contains "${contents}" "/setgcl/schema/setgcl-config.schema.json" \
    "DEB contains user configuration JSON Schema"
ct_assert_text_contains "${contents}" "/setgcl/schema/device-profile.schema.json" \
    "DEB contains device profile JSON Schema"

for dependency in python3 python3-yaml python3-jsonschema iproute2 systemd; do
    ct_assert_regex "${depends}" "(^|[,[:space:]])${dependency}([[:space:](,]|$)" \
        "DEB requires dependency: ${dependency}"
done
for dependency in bash-completion zsh; do
    ct_assert_regex "${suggests}" "(^|[,[:space:]])${dependency}([[:space:],]|$)" \
        "DEB suggests package: ${dependency}"
done

ct_finish "${TEST_ID}"
