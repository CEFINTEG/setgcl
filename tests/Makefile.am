# -*- mode: makefile; coding: utf-8; line-endings: unix -*-
# SPDX-License-Identifier: BSD-2-Clause
# Copyright (c) 2026 National Institute of Advanced Industrial Science and Technology (AIST)

SUBDIRS = mt ct
TESTS =

.PHONY: coverage

check-local:
	@echo "Running tests in mt/..."
	@cd mt && $(MAKE) $(AM_MAKEFLAGS) check

coverage:
	@cd mt && $(MAKE) $(AM_MAKEFLAGS) coverage

CLEANFILES = \
	*.log \
	.coverage
