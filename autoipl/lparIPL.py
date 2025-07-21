#!/usr/bin/env python

import json
import multiprocessing
from BaseApp import BaseApp, LparConfig
from cement import App, Controller, ex
from cement.core.exc import CaughtSignal
        
class MyBaseController(Controller):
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
        usage = "python lparIPL.py -u USERNAME -p PASSWORD [options ...] HMCHOSTNAME.IBM.COM"

    @ex(hide=True)
    def _default(self):
        # Workaround for pickling error that's to come with Python 3.8
        # multiprocessing.set_start_method("fork")
        pass
            


class MyApp(App):
    class Meta:
        label = "lparIPL"
        base_controller = "base"
        handlers = [MyBaseController]


    @staticmethod
    def iplLpar(key, jsonData):
        base = BaseApp()
        with base as app:
            app.run()

        if ":" not in key:
                base.log(
                    "error",
                    "When using solely using the JSON flag, please provide the CEC and the image that you are trying to reach. (ex. M89:R74)",
                )
                return
        splitKey = key.split(":")
        cec = base.findCEC(splitKey[0])
        lpar = base.findLpar(splitKey[1], cec)
        lpar_config = LparConfig(cec, lpar, jsonData)

        base.iplLpar(lpar_config, skip_message_handling=app.pargs.skipmessagehandling)


if __name__ == "__main__":
    with MyApp() as app:
        app.run()

        

        if not app.pargs.lparname and not app.pargs.json:
            error = BaseApp()
        
            with error as app:
                app.run()
                error.exitScript("Missing Arguments", None)
            
        if app.pargs.lparname:
            if not app.pargs.address:
                error = BaseApp()
        
                with error as app:
                    app.run()
                    error.exitScript("Load address missing", None)

            if not app.pargs.parameter:
                error = BaseApp()
        
                with error as app:
                    app.run()
                    error.exitScript("Load parameter missing", None)
            
            key = app.pargs.lparname

            pargs_ipl_parms = {
            "load-address": app.pargs.address,
            "load-parameter": app.pargs.parameter,
            }
            
            app.iplLpar(key, pargs_ipl_parms)
            

        if app.pargs.json:
            jsonData = open(app.pargs.json, "r")
            jsonData = json.load(jsonData)
            processes = []

            for key in jsonData:
                try:
                    p = multiprocessing.Process(target=app.iplLpar, args=(key, jsonData[key]))
                    processes.append(p)
                    p.start()
                except Exception as e:
                    print("Message from the exception:", e)
                    raise e

            for p in processes:
                p.join()
