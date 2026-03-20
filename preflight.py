from __future__ import annotations

import asyncio

from structure_business_bot.preflight import run_preflight


def main() -> None:
    asyncio.run(run_preflight())


if __name__ == "__main__":
    main()

