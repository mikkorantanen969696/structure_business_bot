from __future__ import annotations

import asyncio

from structure_business_bot.preflight import PreflightError, run_preflight
from structure_business_bot.runner import run_bot


def main() -> None:
    asyncio.run(_amain())


async def _amain() -> None:
    try:
        await run_preflight()
    except PreflightError as exc:
        print("PRE-FLIGHT ERROR:\n")
        print(str(exc))
        raise SystemExit(1) from exc
    await run_bot()


if __name__ == "__main__":
    main()
