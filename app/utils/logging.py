"""Application logging helpers.

This file configures a shared logger and ensures each log record has a trace ID.
"""

import logging
import sys


class TraceIdFilter(logging.Filter):
    def filter(self, record):
        if not hasattr(record, "trace_id"):
            record.trace_id = "-"
        return True


def setup_logger():
    logger = logging.getLogger("amanilink")
    logger.setLevel(logging.INFO)

    logger.propagate = False

    if not logger.handlers:
        handler = logging.StreamHandler(sys.stdout)
        formatter = logging.Formatter(
            "[%(asctime)s] %(levelname)s in %(name)s [trace_id:%(trace_id)s]: %(message)s"
        )
        handler.setFormatter(formatter)

        logger.addFilter(TraceIdFilter())
        logger.addHandler(handler)

    return logger


logger = setup_logger()
