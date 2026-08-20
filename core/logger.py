dict_config = {
    "version": 1,
    "disable_existing_loggers": False,
    "formatters": {
        "base": {
            "format": "%(asctime)s | %(name)s | %(levelname)s |"
            " %(message)s | %(lineno)d",
        }
    },
    "handlers": {
        "file": {
            "class": "logging.FileHandler",
            "level": "DEBUG",
            "formatter": "base",
            "filename": "information_work.log",
            "mode": "a",
            "encoding": "utf-8",
        }
    },
    "loggers": {"main": {"level": "DEBUG", "handlers": ["file"]}},
}
