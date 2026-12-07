# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (C) 2026 Masato Mori
# This file is part of ClimCanvas, licensed under the GNU Affero General Public
# License, version 3 only; see LICENSE and LICENSE.exception.
"""`python -m climcanvas` の入口。中身は climcanvas.cli。"""
import sys

from climcanvas.cli import main

sys.exit(main())
