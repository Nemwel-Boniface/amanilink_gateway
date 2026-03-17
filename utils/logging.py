import logging
import sys

# Define a filter to ensure 'trace_id' is always present in log records
class TraceIdFilter(logging.Filter):
    def filter(self, record):
        if not hasattr(record, "trace_id"):
            record.trace_id = "-"
        return True

def setup_logger():
    logger = logging.getLogger("amanilink")
    logger.setLevel(logging.INFO)

    # Prevent logs from bubbling up to the root logger if configured elsewhere
    logger.propagate = False

    if not logger.handlers:
        handler = logging.StreamHandler(sys.stdout)
        # Professional format including the trace_id for request tracking
        formatter = logging.Formatter(
            "[%(asctime)s] %(levelname)s in %(name)s [trace_id:%(trace_id)s]: %(message)s"
        )
        handler.setFormatter(formatter)
        
        logger.addFilter(TraceIdFilter())
        logger.addHandler(handler)
    
    return logger

# Singleton instance for the app
logger = setup_logger()