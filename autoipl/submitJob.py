#!/usr/bin/env python

import json
import multiprocessing
from BaseApp import BaseApp
from cement import App, Controller, ex
from cement.core.exc import CaughtSignal


class MyBaseController(Controller):
    class Meta:
        label = 'base'
        description = "Gets information from the HMC using the HMC APIs"
        arguments = [
            (['-u', '--username'], dict(action='store', help="Use specified username")),
            (['-p', '--password'], dict(action='store', help="Use specified password")),
            (['-l', '--lparname'], dict(action='store', help="Only process specified LPAR")),
            (['hostname'], dict(action='store', help="Connect to specified HMC"))
        ]
        usage = 'python submitJob.py -u USERNAME -p PASSWORD [options ...] HMCHOSTNAME.IBM.COM'

    @ex(hide=True)
    def _default(self):
        # Workaround for pickling error that's to come with Python 3.8
        multiprocessing.set_start_method("fork")
        
        if self.app.pargs.lparname:
            init = BaseApp()
            job = "THRASHAK"
            joblib = "SUPER.SUP.JCL"
            jobname = job

            with init as app:
                app.run()

            key = self.app.pargs.lparname
            if ':' not in key:
                init.log("error", "When using solely using the JSON flag, please provide the CEC and the image that you are trying to reach. (ex. M89:R74)")
                return
            splitKey = key.split(':')
            cec = init.findCEC(splitKey[0])
            lpar = init.findLpar(splitKey[1], cec)
            try:
                init.submitJob(job, joblib, jobname, lpar)
            except CaughtSignal as exceptionMessage:
                init.exitScript(exceptionMessage, None)
            return

        init.exitScript("Missing Arguments", None)


class MyApp(App):
    class Meta:
        label = 'submitjob'
        base_controller = 'base'
        handlers = [MyBaseController]


with MyApp() as app:
    app.run()
