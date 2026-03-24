import logging
import os

from openai import OpenAI

logger = logging.getLogger(__name__)


def get_openai_client() -> OpenAI:
    """Build an OpenAI client using Databricks credentials.

    Tries DATABRICKS_TOKEN env var first (auto-injected by Databricks Apps),
    then falls back to SDK-based M2M auth.
    """
    host = os.environ.get("DATABRICKS_HOST", "")
    if host and not host.startswith("http"):
        host = f"https://{host}"

    # Databricks Apps injects DATABRICKS_TOKEN for the app service principal
    token = os.environ.get("DATABRICKS_TOKEN", "")

    if not token:
        # Fall back to SDK credential chain (M2M via DATABRICKS_CLIENT_ID/SECRET)
        try:
            from databricks.sdk.core import Config
            cfg = Config()
            if not host:
                host = (cfg.host or "").rstrip("/")
                if host and not host.startswith("http"):
                    host = f"https://{host}"
            headers = cfg.authenticate()
            token = headers.get("Authorization", "").removeprefix("Bearer ")
        except Exception as e:
            logger.error("Failed to get Databricks auth token: %s", e)

    if not host:
        logger.error("DATABRICKS_HOST not set")

    return OpenAI(base_url=f"{host}/serving-endpoints", api_key=token or "missing")
