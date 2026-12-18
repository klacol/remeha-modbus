#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Write the register catalog as Markdown documentation.

The Markdown rendering itself lives in
``remeha_modbus.registers.documentation``; this module is only the command-line
wrapper that writes the result to a file.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from remeha_modbus.registers.documentation import render_registers_markdown  # noqa: E402
from remeha_modbus.registers.models import SUPPORTED_LANGUAGES  # noqa: E402

OUTPUT = ROOT / "docs" / "sensors.md"


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--language",
        choices=SUPPORTED_LANGUAGES,
        default="en",
        help="language for labels and descriptions (default: en)",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=OUTPUT,
        help=f"output path (default: {OUTPUT})",
    )
    args = parser.parse_args()
    args.output.write_text(
        render_registers_markdown(args.language),
        encoding="utf-8",
        newline="\n",
    )
    print(f"wrote: {args.output}")


if __name__ == "__main__":
    main()
