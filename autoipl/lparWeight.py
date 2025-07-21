#!/usr/bin/env python
# -*- coding: utf-8 -*-

import json
import multiprocessing
from BaseApp import BaseApp, WeightConfig
from cement import Controller, ex
from cement.core.foundation import App
from cement.core.exc import CaughtSignal


class MyBaseController(Controller):
    class Meta:
        label = 'base'
        description = "Gets information from the HMC using the HMC APIs"
        arguments = [
            (['-u', '--username'], dict(action='store', help="Use specified username")),
            (['-p', '--password'], dict(action='store', help="Use specified password")),
            (['-l', '--lparname'], dict(action='store',
                                        help="Only process specified LPAR")),
            (['-j', '--json'], dict(action='store',
                                    help="Use the images and predefined metrics in the JSON file")),
            (['hostname'], dict(action='store', help="Connect to specified HMC"))
        ]
        usage = 'python lparWeight.py -u USERNAME -p PASSWORD [options ...] HMCHOSTNAME.IBM.COM'

    @ex(hide=True)
    def _default(self):
        # Workaround for pickling error that's to come with Python 3.8
        multiprocessing.set_start_method("fork")

        if self.app.pargs.lparname:
            init = BaseApp()

            with init as app:
                app.run()
                
            key = self.app.pargs.lparname
            if ':' not in key:
                init.log(
                    "error", "When using solely using the LPARNAME flag, please provide the CEC and the image that you are trying to reach. (ex. M89:R74)")
                return

            splitKey = key.split(':')
            cec = init.findCEC(splitKey[0])
            lpar = init.findLpar(splitKey[1], cec)
            while True:
                try:
                    weightConfig = {'CP': True, 'ZAAP': False, 'ZCBP': False, 'ZIIP': True}
                    init.processWeights(lpar, )
                    init.sleep(lpar)
                except CaughtSignal as exceptionMessage:
                    init.exitScript(exceptionMessage, lpar)
                return

        if self.app.pargs.json:
            jsonData = open(self.app.pargs.json, 'r')
            jsonData = json.load(jsonData)
            classInstances = []
            processes = []

            for _ in jsonData:
                base = BaseApp()
                with base as app:
                    app.run()

                classInstances.append(base)

            for index, key in enumerate(jsonData):
                init = classInstances[index]
                if ':' not in key:
                    init.log(
                        "error", "When using solely using the JSON flag, please provide the CEC and the image that you are trying to reach. (ex. M89:R74)")
                    return
                splitKey = key.split(':')
                cec = init.findCEC(splitKey[0])
                lpar = init.findLpar(splitKey[1], cec)
#               This is set up in alphebetical order. if the value is false
#               it wont run that portion of random.
                print(jsonData[key])
                weight_config = WeightConfig(jsonData[key])

                try:
                    p = multiprocessing.Process(
                        target=init.processWeights,
                        args=(lpar, weight_config)
                    )
                except CaughtSignal as exceptionMessage:
                    init.exitScript(exceptionMessage, lpar)
                # args=(lpar, weights, times))
                processes.append(p)
                p.start()

            try:
                for p in processes:
                    p.join()
            except CaughtSignal as exceptionMessage:
                init.exitScript(exceptionMessage, lpar)

            return

        init.exitScript("Missing Arguments", lpar)


class MyApp(App):
    class Meta:
        label = 'lparWeight'
        base_controller = 'base'
        handlers = [MyBaseController]


with MyApp() as app:
    app.run()
