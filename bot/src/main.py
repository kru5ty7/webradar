"""Run the bot service:  python bot/src/main.py [--helper URL] [--port N] [--data-dir DIR]"""
import argparse
import asyncio
import logging
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))    # our modules, however python was started

from server import BotServer  # noqa: E402

DEFAULT_DATA = Path(__file__).resolve().parents[2] / "webapp" / "public" / "data"


async def run(args):
    server = BotServer(args.data_dir, args.helper, port=args.port)
    await server.start()
    await asyncio.Event().wait()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--helper", default="ws://127.0.0.1:22006/cs2_webradar", help="the radar helper's feed")
    parser.add_argument("--port", type=int, default=22007, help="where the webapp connects (this machine only)")
    parser.add_argument("--data-dir", type=Path, default=DEFAULT_DATA, help="webapp/public/data")
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    try:
        asyncio.run(run(args))
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
