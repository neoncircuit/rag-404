"""
Starts the web API with ``python -m apps.backend``.
"""

import uvicorn
from dotenv import load_dotenv

from apps.backend.main import create_app
from apps.backend.services import PipelineServices
from apps.backend.settings import load_web_settings
from config import PROJECT_ROOT


def main() -> None:
    """
    Load ``.env`` and serve until stopped.
    """
    load_dotenv(PROJECT_ROOT / ".env")
    settings = load_web_settings()
    uvicorn.run(create_app(settings, PipelineServices()), host=settings.host, port=settings.port)


if __name__ == "__main__":
    main()
