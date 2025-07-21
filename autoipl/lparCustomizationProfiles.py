#!/usr/bin/env python

import json
from BaseApp import BaseApp
from cement import Controller, ex
from cement.core.foundation import App


class MyBaseController(Controller):
    class Meta:
        label = 'base'
        description = "Gets information from the HMC using the HMC APIs"
        arguments = [
            (['-u', '--username'], dict(action='store', help="Use specified username")),
            (['-p', '--password'], dict(action='store', help="Use specified password")),
            (['-j', '--json'], dict(action='store', help="Use the images and predefined metrics in the JSON file")),
            (['hostname'], dict(action='store', help="Connect to specified HMC"))
        ]
        usage = 'python lparCustomizationProfiles.py -u USERNAME -p PASSWORD HMCHOSTNAME.IBM.COM [options ...]'

    @ex(hide=True)
    def _default(self):

        if self.app.pargs.json:
            jsonData = open(self.app.pargs.json, 'r')
            jsonData = json.load(jsonData)

            for key in jsonData:
                init = BaseApp()

                with init as app:
                    app.run()
                    
                if ':' not in key:
                    init.log("error", "When using solely using the JSON flag, please provide the CEC and the image that you are trying to reach. (ex. M89:R74)")
                    return
                splitKey = key.split(':')
                cec = init.findCEC(splitKey[0])
                imageActivationProfile = init.findImageActivationProfile(
                    splitKey[1],
                    cec
                )
                init.updateImageActivationProfile(imageActivationProfile, jsonData[key]['imageAttributes'])
            return


class MyApp(App):
    class Meta:
        label = 'lparCustomizationProfiles'
        base_controller = 'base'
        handlers = [MyBaseController]


with MyApp() as app:
    app.run()
