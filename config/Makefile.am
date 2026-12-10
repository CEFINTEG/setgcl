# -*- mode: makefile; coding: utf-8; line-endings: unix -*-
# SPDX-License-Identifier: BSD-2-Clause
# Copyright (c) 2026 National Institute of Advanced Industrial Science and Technology (AIST)

examplesdir = $(docdir)/examples

dist_examples_DATA = \
	setgcl.yaml.example

install-data-local:
	$(MKDIR_P) $(DESTDIR)$(sysconfdir)/setgcl

uninstall-local:
	@if test -d "$(DESTDIR)$(sysconfdir)/setgcl"; then \
		rmdir --ignore-fail-on-non-empty "$(DESTDIR)$(sysconfdir)/setgcl"; \
	fi
