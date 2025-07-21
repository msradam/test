#!/usr/bin/env python
"""
All classes and functions related to HMC message handling
"""

import re
import threading
import types
import os
import zhmcclient
from logger import logger, INFO, WARNING, DEBUG


CAPTURED_MESSAGE = "Captured the following message: "

JES_DEFAULT_DICT = {
    "ALXMIMSG USS waiting for Jes to start": {"reply": "S JES2"},
    "HASP0003": {},
    # Indicate the Job RC
    "HASP395": {
        "regex": r"\$HASP395 .* ENDED - (RC=[0-9]{1,4}|ABEND=S[0-9]{1,3}|ABEND=U[0-9]{1,4})",
        "reply": [0, True],
    },
    "HASP426": {
        "regex": r"\*([0-9]{1,4}) \\$HASP426 SPECIFY OPTIONS - JES2 z\/OS [0-9]\\.[0-9][0-4]*[\\s]*.*[\\s]*SSNAME=JES2",
        "reply": "$1,U",
    },
    "HASP427": {
        "regex": r"\*([0-9]{1,4}) \\$HASP427 PARAMETER OR SYNTAX ERROR - RESPECIFY OPTIONS",
        "reply": "$1,(WARM,NOREQ)",
    },
    "HASP441": {
        "regex": r"\*([0-9]{1,4}) \\$HASP441 REPLY 'Y' TO CONTINUE INITIALIZATION OR 'N' TO TERMINATE IN RESPONSE TO MESSAGE .*",
        "reply": "$1,Y",
    },
    # Indicate that the JES2 start has completed
    "HASP492": {"reply": True},
    # Indicate that the JES2 is available
    "HASP9150": {"regex": r"NO JES2 NOTICES", "reply": True},
    "IEE389I": {
        "regex": r".* MVS COMMAND PROCESSING AVAILABLE",
        "reply": "V cn(*),act",
    },
    "IEA023E": {
        "regex": r"SYSCONS AUTOMATIC ACTIVATE/DEACTIVATE SUSPENDED -.*",
        "reply": "V cn(*),rout=all",
    },
    "IEE712I": {
        "regex": r"VARY CN  PROCESSING COMPLETE",
        "reply": "V cn(*),deactivate",
    },
}

JES_COLD_START_DICT = {}

SHUTDOWN_DEFAULT_DICT = {
    "IXC371D": {
        "regex": r"\*([0-9]{1,4}) IXC371D CONFIRM REQUEST TO VARY SYSTEM (.*?) OFFLINE\. REPLY SYSNAME=.*? TO REMOVE .*? OR C TO CANCEL\.",
        "reply": ["$1,sysname=$2", True],
    }
}


class HmcMessageRule:
    def __init__(self, lpar, message_id, rule):
        super().__init__()
        self.lpar = lpar
        self.message_id = message_id
        self.rule = rule

    def __eq__(self, other):
        # TODO
        if not isinstance(other, HmcMessageRule):
            # don't attempt to compare against unrelated types
            return NotImplemented

        return self.regex == other.regex and self.response == other.response

    def __str__(self):
        # TODO
        return "HmcMessageRule(" + str(self.rule) + ")"

    @staticmethod
    def from_dict(lpar, message_dict):
        # TODO
        """Converts a dictionary object to an HmcMessageRule
        The dictionary object must have the following format:
            {"regex": "...", "response": "..."}
        """
        return HmcMessageRule(lpar, message_dict["regex"], message_dict["response"])

    def apply(self, matched):
        """Applies the proper response to an HMC message"""

        # Indicate to finish the message handling
        reply_return = False
        # Job RC
        reply_rc = None

        if "reply" in self.rule and self.rule["reply"]:
            replies = []
            # If only one reply/action, construct the list to handle
            if type(self.rule["reply"]) is not list:
                replies.append(self.rule["reply"])
            else:
                replies = self.rule["reply"]

            for reply in replies:
                reply_type, reply_value = self.apply_reply(reply, matched)
                # Set reply_return and reply_rc
                if reply_type is bool:
                    reply_return = reply_value
                elif reply_type is int:
                    reply_rc = reply_value

        return reply_return, reply_rc

    def apply_reply(self, reply, matched):
        """
        Apply the rule based on the rule type
        reply Include the repsonse when matching
        matched Included the matched group
        """
        reply_value = None

        # Check the reply type
        reply_type = type(reply)
        if reply_type is bool:
            # Terminate the message handling or not
            reply_value = self.apply_return(reply)
        elif reply_type is str:
            # Apply the console command, no need set and return the result now
            self.apply_response(reply, matched)
        elif (
            reply_type is types.FunctionType
            or reply_type is types.MethodType
            or reply_type is types.BuiltinFunctionType
            or reply_type is types.BuiltinMethodType
        ):
            # Apply the fucntion, no need set and return the result now
            self.apply_function(reply)
        elif reply_type is int:
            # Get the RC of JCL Job
            reply_value = self.apply_rc(reply, matched)
        else:
            logger(WARNING, "Message rule not supported", self.lpar)

        return reply_type, reply_value

    def apply_rc(self, max_rc, matched):
        """
        Get the RC of JCL Job
        max_rc indicates the max rc of the JCL Job.
            When the actual RC is larger than the max_rc or abend code, log the WARNING message
        matched Included the matched group, i.e. RC
        """
        actual_rc_info = None
        if matched:
            actual_rc_info = matched.group(1)
            # Match the RC, ABEND= U and ABEND=S
            if actual_rc_info.startswith("RC="):
                actual_rc = actual_rc_info.removeprefix("RC=")
                if int(actual_rc) > max_rc:
                    logger(
                        WARNING,
                        f"Expect max RC {str(max_rc)}, but get the actual RC {actual_rc}",
                        self.lpar,
                    )
            elif actual_rc_info.startswith("ABEND=S"):
                logger(
                    WARNING,
                    f"Get system abend code {actual_rc_info.removeprefix('ABEND=S')}",
                    self.lpar,
                )
            elif actual_rc_info.startswith("ABEND=U"):
                logger(
                    WARNING,
                    f"Get user abend code {actual_rc_info.removeprefix('ABEND=U')}",
                    self.lpar,
                )

        return actual_rc_info

    def apply_function(self, reply):
        # TODO
        # Run function when matching the message rule
        pass

    def apply_response(self, reply, matched):
        # Get the reply if matching the 'regex'
        # Use the reply directly if not matching the 'regex'
        if matched:
            last_index = matched.lastindex
            i = 1
            # Include the capature group, replace them
            while last_index != None and i <= last_index:
                reply = reply.replace("$" + str(i), matched.group(i))
                i = i + 1

        self.lpar.send_os_command(reply, is_priority=True)
        logger(INFO, f"Sent Reply : {reply}", self.lpar)

    def apply_return(self, reply):
        # Indicate to finish the message handling
        if reply:
            logger(INFO, "Automation accepted the prompt", self.lpar)

        return reply

    def matches(self, raw_message):
        """Whether or not rule matches message"""
        # Match the message id first
        if raw_message.find(self.message_id) != -1:
            # Match the 'regex' if having
            if "regex" in self.rule and self.rule["regex"]:
                matched = re.search(r"%s" % self.rule["regex"], raw_message)
                if matched:
                    logger(INFO, f"{CAPTURED_MESSAGE} {matched.group()}", self.lpar)
                    return True, matched
                else:
                    return False, None
            else:
                logger(INFO, f"{CAPTURED_MESSAGE} {raw_message}", self.lpar)
                return True, None

        # Not match the message id
        return False, None


class HmcMessageHandler:
    def __init__(self, config, login_parameters, jes=False, shutdown=False):
        super().__init__()
        self.lpar = config.lpar
        self.hostname = login_parameters.hostname
        self.username = login_parameters.username
        self.password = login_parameters.password
        self.jes = jes
        self.cold_start = config.cold_start_jes
        self.shutdown = shutdown
        self.topic = None
        self.iea023e_seen = False
        self.iee712i_sent = False

        # If one of the presets is provided take them
        if jes:
            self.message_rules = JES_DEFAULT_DICT
        elif shutdown:
            self.message_rules = SHUTDOWN_DEFAULT_DICT

        # Then if we have additional rules append them to the existing dictionary.
        if config.message_rules:
            self.message_rules.update(config.message_rules)

        # Otherwise we give our JES default
        if not self.message_rules:
            logger(
                INFO,
                "No message rules provided. Defaulting to ensuring JES has been started.",
                self.lpar,
            )
            self.message_rules = JES_DEFAULT_DICT

        self.jes_task = None

    @staticmethod
    def from_list(message_rules, lpar, hostname, username, password):
        # TODO
        return HmcMessageHandler(
            [HmcMessageRule.from_dict(lpar, x) for x in message_rules],
            lpar,
            hostname,
            username,
            password,
        )

    def get_os_messages(self):
        """Message generator to simply the format the HMC returns OS messages in"""
        self.topic = self.lpar.open_os_message_channel()
        logger(INFO, "Connected to OS Message Channel.", self.lpar)
        receiver = zhmcclient.NotificationReceiver(
            self.topic, self.hostname, self.username, self.password
        )

        logger(INFO, "Searching the OS messages. Please Wait...", self.lpar)
        for _, messages in receiver.notifications():
            for message in messages["os-messages"]:
                logger(DEBUG, message["message-text"], self.lpar)
                # logger(INFO, message["message-text"], self.lpar)
                yield message

    def query_jes_status(self):
        # Query the JES status
        self.lpar.send_os_command("$JDJES")
        self.jes_task = threading.Timer(
            float(os.getenv("JES_STATUS_CHECKING_TIME", 120.0)), self.query_jes_status
        )
        self.jes_task.start()

    def handle(self, return_dict):
        if self.jes:
            self.query_jes_status()

        if self.shutdown:
            lpar_os_name = self.lpar.get_property("os-name")

            logger(INFO, "Varying image offline. Please Wait...", self.lpar)

            task = threading.Timer(
                float(os.getenv("VARY_XCF_OFFLINE_TIME", 15.0)),
                self.lpar.send_os_command,
                args=["v xcf," + lpar_os_name + ",offline"],
            )
            task.start()

        """Handles all HMC message rules"""
        hmc_message_rules = []
        for message_id, rule in self.message_rules.items():
            hmc_message_rule = HmcMessageRule(self.lpar, message_id, rule)
            hmc_message_rules.append(hmc_message_rule)

        for raw_hmc_message in self.get_os_messages():
            is_return = False
            job_rc = None
            # Match the rule list
            for hmc_message_rule in hmc_message_rules:
                bmatched, matched = hmc_message_rule.matches(
                    raw_hmc_message["message-text"].strip("\n")
                )
                if bmatched:

                    # If this is IEA023E, set the flag
                    if hmc_message_rule.message_id == "IEA023E":
                        self.iea023e_seen = True

                    if hmc_message_rule.message_id == "IEE712I":
                        if not self.iea023e_seen:
                            logger(
                                INFO,
                                "Skipping IEE712I because IEA023E has not been seen yet.",
                                self.lpar,
                            )
                            continue
                        if self.iee712i_sent:
                            logger(
                                INFO,
                                "Skipping IEE712I because response was already sent.",
                                self.lpar,
                            )
                            continue
                        self.iee712i_sent = True  # Allow only once

                    # Apply the response
                    is_return, job_rc = hmc_message_rule.apply(matched)

                    # when the hmc message matched one of rules, handle the next hmc message
                    break

            if is_return:
                if self.jes_task:
                    self.jes_task.cancel()

                # Return JOB RC
                return_dict["job_rc"] = job_rc

                return
