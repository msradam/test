#!/usr/bin/env python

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
            (['-l', '--lparname'], dict(action='store',
                                        help="Only process specified LPAR")),
            (['hostname'], dict(action='store', help="Connect to specified HMC"))
        ]
        usage = 'python lparStatus.py -u USERNAME -p PASSWORD [options ...] HMCHOSTNAME.IBM.COM'

    @ex(hide=True)
    def _default(self):
        init = BaseApp()

        with init as app:
            app.run()

        if self.app.pargs.lparname:
            key = self.app.pargs.lparname
            if ':' not in key:
                init.log(
                    "error", "When using the LPARNAME flag, please provide the CEC and the image that you are trying to reach. (ex. M89:R74)")
                return
            split_key = key.split(':')
            cec = init.findCEC(split_key[0])
            lpar = init.findLpar(split_key[1], cec)
            try:
                lpar_status = init.checkStatus(lpar)
                print(lpar_status)
            except CaughtSignal as exceptionMessage:
                init.exitScript(exceptionMessage, lpar)
            return

        init.exitScript("Missing Arguments", lpar)


class MyApp(App):
    class Meta:
        label = 'lparTest'
        base_controller = 'base'
        handlers = [MyBaseController]


with MyApp() as app:
    app.run()
