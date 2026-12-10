# -*- mode: makefile; coding: utf-8; line-endings: unix -*-
# SPDX-License-Identifier: BSD-2-Clause
# Copyright (c) 2026 National Institute of Advanced Industrial Science and Technology (AIST)

EXTRA_DIST = \
	conftest.py \
	test_package_init.py \
	test_cli.py \
	test_completion.py \
	test_configuration.py \
	test_setgcl.py \
	test_systemd.py

TESTS =
.PHONY: coverage prepare-test-python

TEST_PYTHON_ROOT = $(abs_builddir)/pythonpath
TEST_PYTHON_PACKAGE = $(TEST_PYTHON_ROOT)/setgcl

#
# out-of-tree 構築でも source tree の編集対象モジュールと build tree で
# 生成された _config.py を同一 Python package として試験するための overlay を
# build tree 内へ生成する。
#
prepare-test-python:
	@rm -rf "$(TEST_PYTHON_ROOT)"
	@$(MKDIR_P) "$(TEST_PYTHON_PACKAGE)"
	@for source_path in "$(abs_top_srcdir)/src/setgcl"/*; do \
	  source_name=`basename "$$source_path"`; \
	  case "$$source_name" in \
	    _config.py|_config.py.in|__pycache__) continue ;; \
	  esac; \
	  ln -s "$$source_path" "$(TEST_PYTHON_PACKAGE)/$$source_name"; \
	done
	@ln -s "$(abs_top_builddir)/src/setgcl/_config.py" \
	  "$(TEST_PYTHON_PACKAGE)/_config.py"

check-local: prepare-test-python
	@PYTHONPATH=$(TEST_PYTHON_ROOT) $(PYTHON) -m pytest -q $(srcdir)

coverage: prepare-test-python
	@if $(PYTHON) -m coverage --version >/dev/null 2>&1; then \
	  rm -f .coverage; \
	  PYTHONPATH=$(TEST_PYTHON_ROOT) $(PYTHON) -m coverage run \
	    --source=setgcl -m pytest -q $(srcdir); \
	  $(PYTHON) -m coverage report -m; \
	else \
	  echo "coverage module not available; skipping coverage"; \
	fi

clean-local:
	@rm -rf "$(TEST_PYTHON_ROOT)"

CLEANFILES = .coverage *.log
