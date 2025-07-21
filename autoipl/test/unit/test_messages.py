#!/usr/bin/env python
"""Tests for all messages classes and functions
"""

import os
import sys

import json

from autoipl.messages import HmcMessageRule, HmcMessageHandler

sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))


class TestHmcMessageHandler():

    def test_from_list(self):
        message_list = [{"regex": "something","response": "somethingelse"}]
        msg_handler = HmcMessageRule.from_list(message_list)
        assert msg_handler.hmc_message_list[0] == HmcMessageRule("something", "somethingelse")
