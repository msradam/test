import logging
import logging.config
import json

with open('./config/logging.json', 'r') as file:
    LOGGING_CONFIG = json.load(file)

# Run once at startup:
logging.config.dictConfig(LOGGING_CONFIG)
log = logging.getLogger("logging")

INFO = "info"
WARNING = "warning"
FATAL = "fatal"
DEBUG = "debug"
ERROR = "error"

def logger(category, message, lpar=None):
        """
        This section is going to handle logs before an lpar is initialized
        as the chosen lpar to run from.
        """
        if lpar is None and category == INFO:
            # self.log.info("(N/A: Not Defined Yet) " + str(message))
            log.info("(N/A: Not Defined Yet) %s", message)
            return
        if lpar is None and category == ERROR:
            # self.log.error("(N/A: Not Defined Yet) " + message)
            log.error("(N/A: Not Defined Yet) %s", message)
            return
        if lpar is None and category == DEBUG:
            # self.log.error("(N/A: Not Defined Yet) " + message)
            log.debug("(N/A: Not Defined Yet) %s", message)
            return

        if category == INFO:
            # self.log.info("(" + lpar.name + ") " + message)
            log.info("(%s) %s",lpar.name, message)
        elif category == WARNING:
            # self.log.warning("(" + lpar.name + ") " + message)
            log.warning("(%s) %s",lpar.name, message)
        elif category == ERROR:
            # self.log.error("(" + lpar.name + ") " + message)
            log.error("(%s) %s",lpar.name, message)
        elif category == DEBUG:
            # self.log.debug("(" + lpar.name + ") " + message)
            log.debug("(%s) %s",lpar.name, message)
        elif category == FATAL:
            # self.log.fatal("(" + lpar.name + ") " + message)
            log.fatal("(%s) %s",lpar.name, message)
        else:
            log.error("Invalid logging category")