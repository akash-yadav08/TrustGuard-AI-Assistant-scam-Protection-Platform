import logging
import sys


def configure_logging(production: bool) -> None:
    logging.basicConfig(
        level=logging.INFO if production else logging.DEBUG,
        stream=sys.stdout,
        format="%(asctime)s %(levelname)s %(name)s %(message)s",
        force=True,
    )
    logging.getLogger("httpx").setLevel(logging.WARNING)
