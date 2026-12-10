# -*- coding: utf-8 -*-
# SPDX-License-Identifier: BSD-2-Clause
# Copyright (c) 2026 National Institute of Advanced Industrial Science and Technology (AIST)
"""Internationalization helpers for setgcl."""

import gettext


def gettext_message(message: str) -> str:
    """Return a translated message."""
    return gettext.gettext(message)
