import json
import logging
from datetime import datetime, timezone
from typing import Dict, Any


def get_logger():
    logger = logging.getLogger("app")
    logger.setLevel(logging.INFO)

    if not logger.handlers:
        handler = logging.StreamHandler()
        handler.setFormatter(logging.Formatter("%(message)s"))
        logger.addHandler(handler)

    return logger


def json_log(data: Dict[str, Any]):
    logger = get_logger()
    logger.info(json.dumps(data, separators=(",", ":")))
