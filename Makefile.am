# -*- mode: makefile; coding: utf-8; line-endings: unix -*-
# SPDX-License-Identifier: BSD-2-Clause
# Copyright (c) 2026 National Institute of Advanced Industrial Science and Technology (AIST)

.PHONY: cloc coverage rpm deb

SUBDIRS = \
	po \
	src \
	compl \
	config \
	systemd \
	docs \
	tests \
	scripts

EXTRA_DIST = \
	autogen.sh \
	requirements.txt \
	Readme.md \
	LICENSE \
	debian \
	rpm/setgcl.spec.in

EXTRA_DIST += \
	Dockerfiles/Makefile.am \
	Dockerfiles/Makefile.in \
	Dockerfiles/rpm.almalinux9.Dockerfile \
	Dockerfiles/deb.ubuntu24.04.Dockerfile \
	Dockerfiles/entrypoint-rpm.sh \
	Dockerfiles/entrypoint-deb.sh

schemadir = @pythondir@/setgcl/schema

dist_schema_DATA = \
	src/setgcl/schema/setgcl-config.schema.json \
	src/setgcl/schema/device-profile.schema.json

deviceprofilesdir = $(datadir)/setgcl/device-profiles

dist_deviceprofiles_DATA = \
	src/setgcl/device_profiles/intel-i225-lm.yaml

DISTCLEANFILES = \
	Dockerfiles/Makefile

dist-hook:
	@test -f rpm/setgcl.spec || { \
	  echo "ERROR: rpm/setgcl.spec is not generated; run ./configure first" >&2; \
	  exit 1; \
	}
	$(MKDIR_P) $(distdir)/rpm
	$(INSTALL_DATA) rpm/setgcl.spec $(distdir)/rpm/setgcl.spec

cloc:
	@if test "x$(CLOC)" = "x:"; then \
	  echo "cloc not found; skipping line count"; \
	else \
	  $(CLOC) src tests compl scripts; \
	fi

coverage:
	$(MAKE) -C tests coverage

DOCKER ?= docker
RPM_SUBDIR = Dockerfiles
DEB_SUBDIR = Dockerfiles

rpm:
	$(MAKE) -C $(RPM_SUBDIR) rpm

deb:
	$(MAKE) -C $(DEB_SUBDIR) deb
