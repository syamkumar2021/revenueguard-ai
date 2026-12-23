import logging
import os
from config import get_settings

logger = logging.getLogger(__name__)


def setup_observability() -> None:
    settings = get_settings()
    api_key = (settings.LANGCHAIN_API_KEY or "").strip()
    if not api_key:
        logger.info("LangSmith tracing off")
        return

    os.environ["LANGCHAIN_TRACING_V2"] = "true"
    os.environ["LANGCHAIN_API_KEY"] = api_key
    os.environ["LANGCHAIN_PROJECT"] = settings.LANGCHAIN_PROJECT or "revenueguard-ai"
    os.environ["LANGCHAIN_ENDPOINT"] = "https://api.smith.langchain.com"
    logger.info("LangSmith tracing on. project=%s", os.environ["LANGCHAIN_PROJECT"])