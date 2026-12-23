"""
Starts the web API with ``python -m api``.
"""

import argparse

import uvicorn
from dotenv import load_dotenv

from api.main import create_app
from api.services import PipelineServices
from api.settings import load_web_settings
from config import PROJECT_ROOT

BACKEND_ROOT = PROJECT_ROOT / "apps" / "backend-py"


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    """
    Read the command-line options.

    Args:
        argv: Arguments to parse. Defaults to ``sys.argv[1:]``.

    Returns:
        Parsed options.
    """
    parser = argparse.ArgumentParser(prog="python -m api", description="Run the local RAG-404 web API.")
    options = parser.add_mutually_exclusive_group()
    options.add_argument("--dev", action="store_true", help="reload on Python/YAML changes and accept the live page")
    options.add_argument("--container", action="store_true", help="listen on 0.0.0.0 inside a container")
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> None:
    """
    Load ``.env`` and serve until stopped.

    Args:
        argv: Arguments to parse. Defaults to ``sys.argv[1:]``.
    """
    args = parse_args(argv)
    load_dotenv(PROJECT_ROOT / ".env")
    settings = load_web_settings(dev=args.dev, container=args.container)

    if args.dev:
        reload_dirs = [str(BACKEND_ROOT / name) for name in ("api", "src", "config")]
        uvicorn.run(
            "api.main:create_dev_app",
            factory=True,
            host=settings.host,
            port=settings.port,
            reload=True,
            reload_dirs=reload_dirs,
            reload_includes=["*.py", "*.yaml"],
            timeout_graceful_shutdown=2,
        )
        return

    uvicorn.run(create_app(settings, PipelineServices()), host=settings.host, port=settings.port)


if __name__ == "__main__":
    main()
