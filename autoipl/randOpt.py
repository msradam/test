#!/usr/bin/env python
# -*- coding: utf-8 -*-

import json
import multiprocessing
from BaseApp import BaseApp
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
            (['-l', '--lparname'], dict(action='store', help="Provide the CEC and LPAR that you'd like to reach. (ex. M89:R74)")),
            (['-j', '--json'], dict(action='store',
                                    help="Use the images and predefined metrics in the JSON file")),
            (['hostname'], dict(action='store', help="Connect to specified HMC"))
        ]
        usage = 'python randOpt.py -u USERNAME -p PASSWORD -l LPARNAME(ex M89:R74) HMCHOSTNAME.IBM.COM'

    @ex(hide=True)
    def _default(self):
        # Workaround for pickling error that's to come with Python 3.8
        multiprocessing.set_start_method("fork")
        
        init = BaseApp()

        with init as app:
            app.run()

        if self.app.pargs.lparname:
            key = self.app.pargs.lparname
            if ':' not in key:
                init.log("error", "When using using the LPARNAME flag, please provide the CEC and the LPAR that you are trying to reach. (ex. M89:R74)")
                return
            splitKey = key.split(':')
            cec = init.findCEC(splitKey[0])
            lpar = init.findLpar(splitKey[1], cec)
            init.randomOption(lpar)

        if self.app.pargs.json:
            jsonData = open(self.app.pargs.json, 'r')
            jsonData = json.load(jsonData)

            for key in jsonData:
                if ':' not in key:
                    init.log(
                        "error", "When using solely using the JSON flag, please provide the CEC and the image that you are trying to reach. (ex. M89:R74)")
                    return
                splitKey = key.split(':')
                cec = init.findCEC(splitKey[0])
                lpar = init.findLpar(splitKey[1], cec)
                processes = []
                try:
                    p = multiprocessing.Process(
                        target=init.randomOption,
                        args=(lpar,)
                    )
                except CaughtSignal as exceptionMessage:
                    init.exitScript(exceptionMessage, lpar)
                processes.append(p)
                p.start()
            try:
                for p in processes:
                    p.join()
            except CaughtSignal as exceptionMessage:
                init.exitScript(exceptionMessage, lpar)

            return


class MyApp(App):
    class Meta:
        label = 'randOpt'
        base_controller = 'base'
        handlers = [MyBaseController]


with MyApp() as app:
    app.run()
