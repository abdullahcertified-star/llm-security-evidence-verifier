import logging.config
def configure_logs() -> None:
    logging.config.dictConfig({'version': 1, 'disable_existing_loggers': False})
