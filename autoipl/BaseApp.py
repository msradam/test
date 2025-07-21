#!/usr/bin/env python
# -*- coding: utf-8 -*-

import zhmcclient
import random
import time
import sys
import urllib3
import tenacity
import messages
import logging
from multiprocessing import Manager
from cement import App, Controller, ex
from cement.core.exc import CaughtSignal, FrameworkError
from cement.utils.misc import init_defaults
from tenacity import retry
from tenacity import wait
from tenacity import stop
from zhmcclient._exceptions import HTTPError
from zhmcclient._exceptions import ConnectionError
from logger import logger, INFO, ERROR, DEBUG



# Constants

# LOG_LOGGING = "log.logging"
CAPTURED_JES_MESSAGE = "Captured the following JES message: "
ACCEPTING_PROMPT = "Accepting prompt"
UPDATING = "Updating "

urllib3.disable_warnings()

class LoginHandler(object):
    def __init__(self, username, password, hostname):
        self.username = username
        self.password = password
        self.hostname = hostname
        logger(DEBUG, "Login Handler active.")


class LparConfig(object):
    def __init__(self, cec, lpar, config=None):
        self.cec = cec
        self.lpar = lpar
        if config:
            try:
                self.ipl_parms = config['iplParms']
                self.image_attributes = config['imageAttributes'] if 'imageAttributes' in config else None    
                self.message_rules = config['messageRules'] if 'messageRules' in config else None
                self.cold_start_jes = config['coldStartJes'] if 'coldStartJes' in config else None
            except Exception as error:
                print(error)
        else:
            self.ipl_parms = None
            self.image_attributes = None
            self.message_rules = None
            self.cold_start_jes = None
        logger(DEBUG, "LPAR Config active.")


class WeightConfig(object):
    def __init__(self, config=None):
        basic_processor_config = {
            "CP": True,
            "ZAAP": False,
            "ZCBP": False,
            "ZIIP": True,
        }
        empty_placeholder_config = {
            "CPWeights": None,
            "ZAAPWeights": None,
            "ZCBPWeights": None,
            "ZIIPWeights": None,
            "times": None,
            "processorOptions": basic_processor_config,
        }
        self.config = config["weights"] if config and "weights" in config else empty_placeholder_config
        self.cp_weights = (
            self.config["CPWeights"] if "CPWeights" in self.config else None
        )
        self.zaap_weights = (
            self.config["ZAAPWeights"] if "ZAAPWeights" in self.config else None
        )
        self.zcbp_weights = (
            self.config["ZCBPWeights"] if "ZCBPWeights" in self.config else None
        )
        self.ziip_weights = (
            self.config["ZIIPWeights"] if "ZIIPWeights" in self.config else None
        )
        self.times = self.config["times"] if "times" in self.config else None
        self.processor_options = (
            self.config["processorOptions"]
            if "processorOptions" in self.config
            else basic_processor_config
        )
        logger(DEBUG, "Weight Config active.")


class LparBase(Controller):
    class Meta:
        label = "base"
        description = "Gets information from the HMC using the HMC APIs"
        arguments = [
            (["-u", "--username"], dict(action="store", help="Use specified username")),
            (["-p", "--password"], dict(action="store", help="Use specified password")),
            (
                ["-l", "--lparname"],
                dict(action="store", help="Only process specified LPAR"),
            ),
            (
                ["-a", "--address"],
                dict(action="store", help="Use the address given to load the LPAR"),
            ),
            (
                ["-m", "--parameter"],
                dict(action="store", help="Use the parameter given to load the LPAR"),
            ),
            (
                ["-c", "--command"],
                dict(
                    action="store",
                    help="Command thats being processed in the messages console",
                ),
            ),
            (
                ["-j", "--json"],
                dict(
                    action="store",
                    help="Use the images and predefined metrics in the JSON file",
                ),
            ),
            (
                ["-s", "--skipmessagehandling"],
                dict(
                    action="store_true",
                    help="Skip the message handling part of the IPL.",
                ),
            ),
            (["hostname"], dict(action="store", help="Connect to specified HMC")),
        ]
        usage = (
            "python BaseApp.py -u USERNAME -p PASSWORD [options ...] "
            + "HMCHOSTNAME.IBM.COM"
        )

    @ex(hide=True)
    def _default(self):
        """
        Default is going through the process of setting us up to run.
        It will go through create a session and a client for us to connect
        to the API
        From there we'll get the CECs that are accessible to that Client's
        session and do a little bit of flag checking while we're in here.
        """

        init = BaseApp()

        try:
            session = init.createSession(
                self.app.pargs.hostname,
                self.app.pargs.username,
                self.app.pargs.password,
            )
            self.app.client = init.createClient(session)
            self.app.login_parameters = LoginHandler(
                self.app.pargs.username,
                self.app.pargs.password,
                self.app.pargs.hostname,
            )

        except HTTPError as exception_message:
            self.app.exitScript(exception_message, None)

        if self.app.pargs.debug:
            logger.log = logging.getLogger("debug")

        # if (not self.app.pargs.json and not self.app.pargs.lparname):
        #     logger(
        #         ERROR,
        #         "One of the following flags are needed to proceed. -l "
        #         + "LPARNAME or -j JSON",
        #         None
        #     )
        #     return

        # if (self.app.pargs.lparname and self.app.pargs.json):
        #     logger(
        #         ERROR,
        #         "Incompatable flag types. You cannot use the lparname"
        #         + " flag and json flag together.",
        #         None
        #     )


class BaseApp(App):
    """
    This is where all of the functionality will stem from. The only thing
    not in this class at the moment is our messageHandler which we put in
    it's own class due to size. As well as the desire to make it scaleable
    and clean.
    """

    # I was looking to make these work in the decorators. Based on what
    # I've found after reading a few articles. The decorator can't
    # access the variables. They're not in it's scope.
    retry_max = 7
    client = None
    topic = None

    ALTERED_STATUS_BUFFER = 25
    MINUTE = 60
    retry_counter = 0

    login_parameters = None

    class Meta:
        label = "lparBase"
        base_controller = "base"
        handlers = [LparBase]
        # config_defaults = defaults

    @retry(
        retry=tenacity.retry_if_exception_type(HTTPError),
        wait=wait.wait_random(5, 9),
        stop=stop.stop_after_attempt(7),
    )
    def activateLpar(self, lpar):
        try:
            logger(INFO, "Activating image. Please Wait...", lpar)

            lpar.activate()

            logger(INFO, "Image has been activated.", lpar)
        except HTTPError as exception_message:
            self.retryScript(exception_message, lpar)
            raise
        else:
            self.retry_counter = 0

    def arrayIsEmpty(self, array):
        if array and len(array) <= 0:
            array = None
        return array

    def checkStatus(self, lpar):
        status = lpar.get_property("status")
        return status

    def checkTimes(self, times):
        if not times:
            sleep_time = None
        else:
            if len(times) > 0:
                sleep_time = times.pop(0)
        return sleep_time

    def checkWeights(self, weights):
        if not weights:
            weight = self.randomWeight()
        else:
            if len(weights) > 0:
                weight = weights.pop(0)
        return weight

    @staticmethod
    def createClient(session):
        return zhmcclient.Client(session)

    @staticmethod
    def createSession(hostname, username, password):
        return zhmcclient.Session(hostname, username, password, verify_cert = False)

    @retry(
        retry=tenacity.retry_if_exception_type(HTTPError),
        wait=wait.wait_random(5, 9),
        stop=stop.stop_after_attempt(7),
    )
    def deactivateLpar(self, lpar, force=False):
        try:
            logger(INFO, "Preforming deactivate. Please Wait...", lpar)

            lpar.deactivate(force=force)

            logger(INFO, "Image has been deactivated.", lpar)

        except HTTPError as exception_message:
            self.retryScript(exception_message, lpar)
            raise
        else:
            self.retry_counter = 0

    def exitScript(self, exception_message, lpar):
        logger(
            ERROR, "Exception " + str(exception_message) + " detected. Exiting...", lpar
        )
        sys.exit()

    @retry(
        retry=tenacity.retry_if_exception_type(ConnectionError),
        wait=wait.wait_random(5, 9),
        stop=stop.stop_after_attempt(7),
    )
    def findCEC(self, name):
        try:
            cec = self.client.cpcs.find_by_name(name)
            logger(INFO, cec)
            return cec
        except ValueError:
            logger(ERROR, "Provided CEC not found. Please try again.", None)
        except ConnectionError as exception_message:
            self.retryScript(exception_message, None)
            raise

    @retry(
        retry=tenacity.retry_if_exception_type(ConnectionError),
        wait=wait.wait_random(5, 9),
        stop=stop.stop_after_attempt(7),
    )
    def findCECRobot(self, name, client):
        try:
            cec = client.cpcs.find(name=name)
            logger(INFO, cec)
            return cec
        except ValueError:
            logger(ERROR, "Provided CEC not found. Please try again.", None)
        except ConnectionError as exception_message:
            self.retryScript(exception_message, None)
            raise

    @retry(
        retry=tenacity.retry_if_exception_type(ConnectionError),
        wait=wait.wait_random(5, 9),
        stop=stop.stop_after_attempt(7),
    )
    def findImageActivationProfile(self, name, cec):
        try:
            image_activation_profile = cec.image_activation_profiles.find_by_name(name)
            print("Am I just not saying anything?")
            logger(INFO, image_activation_profile)
            return image_activation_profile
        except ValueError:
            logger(
                ERROR,
                "Provided LPAR not found. Please try again.",
                image_activation_profile,
            )
        except ConnectionError as exception_message:
            self.retryScript(exception_message, None)
            raise

    @retry(
        retry=tenacity.retry_if_exception_type(ConnectionError),
        wait=wait.wait_random(5, 9),
        stop=stop.stop_after_attempt(7),
    )
    def findLpar(self, name, cec):
        try:
            lpar = cec.lpars.find_by_name(name)
            logger(INFO, lpar)
            return lpar
        except ValueError:
            logger(ERROR, "Provided LPAR not found. Please try again.", lpar)
        except ConnectionError as exception_message:
            self.retryScript(exception_message, None)
            raise

    @staticmethod
    def getImageActivationProfiles(cpc):
        return cpc.image_activation_profiles.list()

    @staticmethod
    def getCECs(client):
        return client.cpcs.list()

    @staticmethod
    def getLPARs(cpc):
        return cpc.lpars.list()

    def iplLpar(self, config, skip_message_handling=False):
        try:
            previously_triggered = False
            lpar_status = self.checkStatus(config.lpar)

            activation_profile = (
                self.findImageActivationProfile(config.lpar.name, config.cec)
                if config.image_attributes
                else None
            )

            if activation_profile and lpar_status == "not-activated":
                self.updateImageActivationProfile(
                    activation_profile, config.image_attributes
                )

            if lpar_status == "not-activated":
                self.activateLpar(config.lpar)
                previously_triggered = True

            if lpar_status == "not-operating" or previously_triggered is True:
                self.loadLpar(config)
                previously_triggered = True

            time.sleep(self.ALTERED_STATUS_BUFFER)

            if (lpar_status == "operating"
                or self.checkStatus(config.lpar) == "exceptions"
                or previously_triggered is True
            ) and not skip_message_handling:
                self.openOSMessageChannel(config, jes=True)

            return self.topic
        except HTTPError as exception_message:
            self.retryScript(exception_message, config.lpar)
            raise
        else:
            self.retry_counter = 0

    @retry(retry=tenacity.retry_if_exception_type(HTTPError),
           wait=wait.wait_random(5, 9),
           stop=stop.stop_after_attempt(7))
    def loadLpar(self, config, allow_status_exceptions=True, force=False):
        try:
            logger(
                INFO,
                "Performing load. Please Wait...",
                config.lpar
            )
            config.lpar.load(
                config.ipl_parms['load-address'], 
                config.ipl_parms['load-parameter'], 
                allow_status_exceptions=allow_status_exceptions, 
                force=force
                )
            logger(
                INFO,
                "Image has been loaded.",
                config.lpar
            )
        except HTTPError as exception_message:
            self.retryScript(exception_message, config.lpar)
            raise
        else:
            self.retry_counter = 0

    def mapArraysInt(self, array):
        """
        The use of the map function is converting all of my values in weights
        and times to ints. In conjunction with that I'm checking if the
        arrays exist. If they do i'll use them. If not I'll grab random
        values.
        """
        if array:
            # In Python2 the map function builds a list for you, however,
            # this is not the case in python 3. This is a simple fix by
            # calling the list function
            array = list(map(int, array))
        return array

    @retry(retry=tenacity.retry_if_exception_type(HTTPError),
           wait=wait.wait_random(5, 9),
           stop=stop.stop_after_attempt(7))
    def openOSMessageChannel(self, config, jes=False, shutdown=False, verbose=False):
        try:
            msg_handler = messages.HmcMessageHandler(config, 
                                                    self.login_parameters,
                                                    jes,
                                                    shutdown)

            manager = Manager()
            return_dict = manager.dict()
            msg_handler.handle(return_dict)
            # p = multiprocessing.Process(target=msg_handler.handle, args=(return_dict,))
            # p.start()
            # p.join(float(os.getenv('MSG_HANDLE_TIMEOUT', 600.0)))

            # if p.exitcode is None:
            #     p.kill()
            #     logger(WARNING, "Message handling times out", lpar)

            # return return_dict

        except CaughtSignal as exception_message:
            self.exitScript(exception_message, config.lpar)

        except HTTPError as exception_message:
            self.retryScript(exception_message, config.lpar)
            raise
        except Exception as e:
            print(e)
            raise e
        else:
            self.retry_counter = 0

    # def processWeights(self, lpar, config={'CP': True, 'ZAAP': False,
    #                    'ZCBP': False, 'ZIIP': False}, cp_weights=None,
    #                    zaap_weights=None, zcbp_weights=None, ziip_weights=None,
    #                    times=None, timeout=240, **kwargs):
    def processWeights(self, lpar, config=WeightConfig(), timeout=240, **kwargs):
        # Took this out of the params I'll figure this piece out later: , spawnRandomWeights=True
        # if not spawnRandomWeights:
        #     # initialCheckArray(arrays)
        #     # sending to see if there is anything in the array.
        #     run_cps = self.initialCheckArray()
        #     run_zaaps = self.initialCheckArray()
        #     run_zcbps = self.initialCheckArray()
        #     run_ziips = self.initialCheckArray()
        # Save the code above for potentially running the random work.
        # As for the managing of the processors themselves look into whats below
        # print(not config)

        # if not config:
        #     config = WeightConfig()
        #     print(config, config.processor_options)

        # print(config, config.processor_options)

        run_cps = config.processor_options.get("CP")
        run_zaaps = config.processor_options.get("ZAAP")
        run_zcbps = config.processor_options.get("ZCBP")
        run_ziips = config.processor_options.get("ZIIP")

        # Setting a timeout that will kill after 4 hours == 240 minutes
        # Multipling by MINUTE to get a value in seconds since that's how
        # Sleep processes things.
        timeout = time.time() + (int(timeout) * self.MINUTE)
        logger(INFO, "LPAR Currently Selected: " + lpar.name, lpar)

        try:
            # This makes it so that WLM won't change my weights after I change them
            lpar.update_properties({"workload-manager-enabled": bool(False)})
        except HTTPError as exception_message:
            logger(ERROR, exception_message, lpar)

        # The use of the map function is converting all of my values in weights
        # and times to ints(casting them). In conjunction with that I'm checking if the
        # arrays exist. If they do i'll use them. If not I'll grab random
        # values.
        cp_weights = self.mapArraysInt(config.cp_weights)
        zaap_weights = self.mapArraysInt(config.zaap_weights)
        zcbp_weights = self.mapArraysInt(config.zcbp_weights)
        ziip_weights = self.mapArraysInt(config.ziip_weights)

        times = self.mapArraysInt(config.times)

        logger(
            INFO,
            "Weights are now being submitted. "
            + "Cancel process to end or wait till timeout.",
            lpar,
        )

        while True:
            try:
                if time.time() > timeout:
                    logger(INFO, "Random weight function timed out.", lpar)
                    return

                cp_weight = self.checkWeights(cp_weights)
                zaap_weight = self.checkWeights(zaap_weights)
                zcbp_weight = self.checkWeights(zcbp_weights)
                ziip_weight = self.checkWeights(ziip_weights)

                sleep_time = self.checkTimes(times)

                if run_cps:
                    self.attemptCPWeightChange(lpar, cp_weight)
                if run_zaaps:
                    self.attemptZAAPWeightChange(lpar, zaap_weight)
                if run_zcbps:
                    self.attemptZCBPWeightChange(lpar, zcbp_weight)
                if run_ziips:
                    self.attemptZIIPWeightChange(lpar, ziip_weight)

                self.sleep(lpar, sleep_time)

                cp_weights = self.arrayIsEmpty(cp_weights)

                times = self.arrayIsEmpty(times)

            except CaughtSignal as exception_message:
                self.exitScript(exception_message, lpar)

    def attemptCPWeightChange(self, lpar, cp_weight):
        update_succeeded = False
        while not update_succeeded:
            try:
                self.updateCPWeights(lpar, cp_weight)

                update_succeeded = True
            except HTTPError as exception_message:
                if self.retryScript(exception_message, lpar, skip_attempt=True):
                    break
            except CaughtSignal as exception_message:
                self.exitScript(exception_message, lpar)

    def attemptZAAPWeightChange(self, lpar, zaap_weight):
        update_succeeded = False
        while not update_succeeded:
            try:
                self.updateZAAPWeights(lpar, zaap_weight)

                update_succeeded = True
            except HTTPError as exception_message:
                if self.retryScript(exception_message, lpar, skip_attempt=True):
                    break
            except CaughtSignal as exception_message:
                self.exitScript(exception_message, lpar)

    def attemptZCBPWeightChange(self, lpar, zcbp_weight):
        update_succeeded = False
        while not update_succeeded:
            try:
                self.updateZCBPWeights(lpar, zcbp_weight)

                update_succeeded = True
            except HTTPError as exception_message:
                if self.retryScript(exception_message, lpar, skip_attempt=True):
                    break
            except CaughtSignal as exception_message:
                self.exitScript(exception_message, lpar)

    def attemptZIIPWeightChange(self, lpar, ziip_weight):
        update_succeeded = False
        while not update_succeeded:
            try:
                self.updateZIIPWeights(lpar, ziip_weight)

                update_succeeded = True
            except HTTPError as exception_message:
                if self.retryScript(exception_message, lpar, skip_attempt=True):
                    break
            except CaughtSignal as exception_message:
                self.exitScript(exception_message, lpar)

    def randomOption(self, lpar, timeout=240):
        """
        Setting a timeout that will kill after 4 hours == 240 minutes
        Multipling by MINUTE to get a value in seconds since that's how
        Sleep processes things.
        """
        timeout = time.time() + (int(timeout) * self.MINUTE)
        try:
            first_character = [
                "#",
                "$",
                "@",
                "W",
                "X",
                "Y",
                "Z",
                "0",
                "1",
                "2",
                "3",
                "4",
                "5",
                "6",
                "7",
                "8",
                "9",
            ]
            second_character = [
                "0",
                "1",
                "2",
                "3",
                "4",
                "5",
                "6",
                "7",
                "8",
                "9",
                "A",
                "B",
                "C",
                "D",
                "E",
                "F",
                "G",
                "H",
                "I",
                "J",
                "K",
                "L",
                "M",
                "N",
                "O",
                "P",
                "Q",
                "R",
                "S",
                "T",
                "U",
                "V",
                "W",
                "X",
                "Y",
                "Z",
                "@",
                "$",
                "#",
            ]
            logger(
                INFO,
                "Random IEAOPT options are now being submitted. "
                + "Cancel process to end or wait till timeout.",
                lpar,
            )
            while True:
                random_option = first_character[random.randint(0, 16)] + second_character[random.randint(0, 38)]
                if time.time() > timeout:
                    logger(INFO, "Random option function timed out.", lpar)
                    return
                self.sendOSCommand(
                    "set opt=" + random_option, lpar)
                logger(
                    INFO,
                    "Changing OPT to IEAOPT"
                    + random_option,
                    lpar
                )
                self.sleep(lpar, random.randint(1, 5))
        except CaughtSignal as exception_message:
            self.exitScript(exception_message, lpar)

    def randomTime(self):
        sleep_timer = random.randint(2, 10) * self.MINUTE
        return sleep_timer

    def randomWeight(self):
        weight = random.randint(100, 999)
        return weight

    def retryScript(self, exception_message, lpar, skip_attempt=False):
        self.retry_counter += 1
        if skip_attempt and self.retry_counter >= 3:
            self.retry_counter = 0
            logger(INFO, "Skipping current LPAR.", lpar)
            return True
        if self.retry_counter >= self.retry_max:
            logger(
                ERROR,
                "Exception "
                + str(exception_message)
                + " detected. Max retry attempts exceeded. Exiting...",
                lpar,
            )
            sys.exit()

    @retry(
        retry=tenacity.retry_if_exception_type(HTTPError),
        wait=wait.wait_random(5, 9),
        stop=stop.stop_after_attempt(7),
    )
    def sendOSCommand(self, os_command, lpar):
        try:
            logger_message = "Submitting the following command: " + os_command
            logger(INFO,logger_message, lpar)
            lpar.send_os_command(os_command)
        except HTTPError as exception_message:
            self.retryScript(exception_message, lpar)

    def shutdownLpar(self, config):
        try:
            previously_triggered = False
            lpar_status = self.checkStatus(config.lpar)
            
            if (lpar_status == "operating" or lpar_status == "exceptions"):
                self.openOSMessageChannel(config, shutdown=True)

                time.sleep(self.ALTERED_STATUS_BUFFER)

                previously_triggered = True

            if lpar_status == "not-operating" or previously_triggered is True:
                self.deactivateLpar(config.lpar)

            return
        except HTTPError as exception_message:
            self.retryScript(exception_message, config.lpar)
            raise
        else:
            self.retry_counter = 0

    def sleep(self, lpar, sleep_time=False):
        if not sleep_time:
            sleep_time = self.randomTime()
        else:
            sleep_time = int(sleep_time) * self.MINUTE

        logger(
            INFO,
            "Waiting "
            + str(sleep_time / self.MINUTE)
            + " minutes before making the next set of changes.",
            lpar,
        )
        try:
            time.sleep(sleep_time)
        except FrameworkError as exception_message:
            self.exitScript(exception_message, lpar)

    def submitJob(self, job, joblib, jobname, lpar):
        command = "S SUBMIT,JOB='" + joblib + "(" + job + ")'"
        self.sendOSCommand(command, lpar)

        rules = {
            "HASP395": {
				"regex": "\\$HASP395 " + jobname.ljust(8) + " ENDED - (RC=[0-9]{1,4}|ABEND=S[0-9]{1,3}|ABEND=U[0-9]{1,4})",
				"reply": [0, True]
			}
        }

        return_dict = self.openOSMessageChannel(lpar,rules)
        return return_dict['job_rc']

    def updateImageActivationProfile(self, image_activation_profile, dict):
        logger(
            INFO,
            "Image Activation Profile Currently Selected",
            image_activation_profile,
        )

        update_succeeded = False

        while not update_succeeded:
            try:
                image_activation_profile.update_properties(dict)
                logger(
                    INFO,
                    "New attributes are as follows: " + str(dict),
                    image_activation_profile,
                )
                update_succeeded = True
            except HTTPError as exception_message:
                if self.retryScript(
                    exception_message, image_activation_profile, skip_attempt=True
                ):
                    break
            except CaughtSignal as exception_message:
                self.exitScript(exception_message, image_activation_profile)

    def updateCPWeights(self, lpar, weight):
        logger(INFO, UPDATING + lpar.name + " to CP weight: " + str(weight), lpar)
        lpar.update_properties({"initial-processing-weight": weight})
        logger(INFO, "New CP Processing Weight: " + str(weight), lpar)

    def updateZAAPWeights(self, lpar, weight):
        logger(
            INFO, UPDATING + lpar.name + " to ZAAP weight: " + str(weight), lpar
        )
        lpar.update_properties({"initial-aap-processing-weight": weight})
        logger(INFO, "New ZAAP Processing Weight: " + str(weight), lpar)

    def updateZCBPWeights(self, lpar, weight):
        logger(
            INFO, UPDATING + lpar.name + " to ZCBP weight: " + str(weight), lpar
        )
        lpar.update_properties({"initial-cbp-processing-weight": weight})
        logger(INFO, "New ZCBP Processing Weight: " + str(weight), lpar)

    def updateZIIPWeights(self, lpar, weight):
        logger(
            INFO, UPDATING + lpar.name + " to ZIIP weight: " + str(weight), lpar
        )
        lpar.update_properties({"initial-ziip-processing-weight": weight})
        logger(INFO, "New ZIIP Processing Weight: " + str(weight), lpar)

    def varyLpar(self, lpar, hostname, username, password):
        try:
            lpar_status = self.checkStatus(lpar)
            if lpar_status == "operating" or lpar_status == "exceptions":
                self.openOSMessageChannel(lpar, shutdown=True)

                time.sleep(self.ALTERED_STATUS_BUFFER)

            return
        except HTTPError as exception_message:
            self.retryScript(exception_message, lpar)
            raise
        else:
            self.retry_counter = 0

    def waitForStatus(self, string, lpar):
        try:
            if (
                string == "not-activated"
                or string == "not-operating"
                or string == "operating"
                or string == "exceptions"
            ):
                lpar.wait_for_status(string)
        except HTTPError as exception_message:
            self.exitScript(exception_message, lpar)


if __name__ == "__main__":
    with BaseApp() as app:
        # In order to test BaseApp on its own I'm keeping both the pass
        # statement and the app.run(). Pass should be uncommentted if it's
        # running as the base. app.run() should be uncommentted if it's
        # running for the testing purposes of this file.
        # ONLY ONE OR THE OTHER SHOULD BE UNCOMMENTED!!!
        pass
        # app.run()
