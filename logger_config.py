import logging
import os
from logging.handlers import RotatingFileHandler

# Centralized logging configuration. Configure via environment variables:
# LOG_LEVEL (DEBUG/INFO/WARNING/ERROR), LOG_TO_FILE (true/false), LOG_FILE (path),
# LOG_MAX_BYTES, LOG_BACKUP_COUNT

LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO").upper()
LOG_TO_FILE = os.getenv("LOG_TO_FILE", "true").lower() in ("1", "true", "yes")
LOG_FILE = os.getenv("LOG_FILE", "logs/resume_match_agent.log")
LOG_MAX_BYTES = int(os.getenv("LOG_MAX_BYTES", 5 * 1024 * 1024))
LOG_BACKUP_COUNT = int(os.getenv("LOG_BACKUP_COUNT", 5))
FORMAT = "%(asctime)s %(levelname)s [%(name)s] %(message)s"

# Configure root logger explicitly so we can attach handlers (stream + optional file)
root_logger = logging.getLogger()
root_logger.setLevel(LOG_LEVEL)

# Remove any existing handlers to avoid duplicate logs when reloading
if root_logger.handlers:
    for h in list(root_logger.handlers):
        root_logger.removeHandler(h)

formatter = logging.Formatter(FORMAT)

# Stream handler (console)
sh = logging.StreamHandler()
sh.setLevel(LOG_LEVEL)
sh.setFormatter(formatter)
root_logger.addHandler(sh)

if LOG_TO_FILE:
    # Ensure directory exists
    log_dir = os.path.dirname(LOG_FILE)
    if log_dir:
        os.makedirs(log_dir, exist_ok=True)

    fh = RotatingFileHandler(LOG_FILE, maxBytes=LOG_MAX_BYTES, backupCount=LOG_BACKUP_COUNT, encoding="utf-8")
    fh.setLevel(LOG_LEVEL)
    fh.setFormatter(formatter)
    root_logger.addHandler(fh)


def get_logger(name: str):
    """Return a named logger configured with the root settings."""
    return logging.getLogger(name)
