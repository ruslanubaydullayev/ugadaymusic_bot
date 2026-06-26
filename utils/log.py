import logging

logger = logging.getLogger("songtop")


def step(category: str, message: str, **details) -> None:
    """Log one clear step, e.g. [AUDIO] Downloading song url=..."""
    if details:
        detail_str = " | ".join(f"{key}={value}" for key, value in details.items())
        logger.info("[%s] %s | %s", category.upper(), message, detail_str)
    else:
        logger.info("[%s] %s", category.upper(), message)


def warn(category: str, message: str, **details) -> None:
    if details:
        detail_str = " | ".join(f"{key}={value}" for key, value in details.items())
        logger.warning("[%s] %s | %s", category.upper(), message, detail_str)
    else:
        logger.warning("[%s] %s", category.upper(), message)


def error(category: str, message: str, **details) -> None:
    if details:
        detail_str = " | ".join(f"{key}={value}" for key, value in details.items())
        logger.error("[%s] %s | %s", category.upper(), message, detail_str)
    else:
        logger.error("[%s] %s", category.upper(), message)
