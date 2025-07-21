#!/usr/bin/env python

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
            (['-l', '--lparname'], dict(action='store', help="Only process specified LPAR")),
            (['-j', '--json'], dict(action='store', help="Use the images and predefined metrics in the JSON file")),
            (['hostname'], dict(action='store', help="Connect to specified HMC"))
        ]
        usage = 'python lparActivate.py -u USERNAME -p PASSWORD [options ...] HMCHOSTNAME.IBM.COM'

    @ex(hide=True)
    def _default(self):
        pass
        # Workaround for pickling error that's to come with Python 3.8
        # multiprocessing.set_start_method("fork")
        
        # if self.app.pargs.lparname:
        #     self.lparPath()

        # if self.app.pargs.json:
        #     self.jsonPath()

        # init.exitScript("Missing Arguments", lpar)

        


class MyApp(App):
    class Meta:
        label = 'lparActivate'
        base_controller = 'base'
        handlers = [MyBaseController]

    @staticmethod
    def activateLpar(key):
        base = BaseApp()
        with base as app:
            app.run()

        if ':' not in key:
            base.log("error", "When using solely using the JSON flag, please provide the CEC and the image that you are trying to reach. (ex. M89:R74)")
            return
        splitKey = key.split(':')
        cec = base.findCEC(splitKey[0])
        lpar = base.findLpar(splitKey[1], cec)

        base.activateLpar(lpar)


if __name__ == "__main__":
    with MyApp() as app:
        app.run()
        
        if app.pargs.lparname:
            key = app.pargs.lparname
            try:
                app.activateLpar(key)
            except Exception as e:
                    print("Message from the exception:", e)
                    raise e

        if app.pargs.json:
            jsonData = open(app.pargs.json, 'r')
            jsonData = json.load(jsonData)
            processes = []

            for key in jsonData:
                try:
                    p = multiprocessing.Process(target=app.activateLpar, args=(key, ))
                    processes.append(p)
                    p.start()
                except Exception as e:
                    print("Message from the exception:", e)
                    raise e


            for p in processes:
                p.join()