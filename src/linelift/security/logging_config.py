import logging
from logging.handlers import RotatingFileHandler
from pathlib import Path

SENSITIVE_KEYS = {"password", "token", "secret", "hmac_key", "authorization"}


class RedactingFilter(logging.Filter):
    """Masks sensitive values if passed via extra fields."""

    def filter(self, record: logging.LogRecord) -> bool:
        if isinstance(record.args, dict):
            record.args = {
                k: ("[REDACTED]" if k.lower() in SENSITIVE_KEYS else v)
                for k, v in record.args.items()
            }
        return True


def setup_security_logger(
    log_dir: str | Path = "logs",
    level: int = logging.INFO,
) -> logging.Logger:
    """Configure and return the dedicated security & application logger."""
    logger = logging.getLogger("linelift.security")
    if logger.handlers:
        return logger

    logger.setLevel(level)
    logger.propagate = False

    log_path = Path(log_dir)
    log_path.mkdir(parents=True, exist_ok=True)

    formatter = logging.Formatter(
        fmt="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
        datefmt="%Y-%m-%dT%H:%M:%SZ",
    )

    file_handler = RotatingFileHandler(
        log_path / "security.log",
        maxBytes=2 * 1024 * 1024,
        backupCount=5,
        encoding="utf-8",
    )
    file_handler.setFormatter(formatter)
    file_handler.addFilter(RedactingFilter())

    console_handler = logging.StreamHandler()
    console_handler.setFormatter(formatter)
    console_handler.addFilter(RedactingFilter())

    logger.addHandler(file_handler)
    logger.addHandler(console_handler)
    return logger
