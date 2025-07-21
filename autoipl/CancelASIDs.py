#!/usr/bin/env python

import json
import threading
import multiprocessing
from BaseApp import BaseApp, LparConfig
from cement import Controller, ex
from cement.core.foundation import App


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
        usage = 'python lparIPL.py -u USERNAME -p PASSWORD [options ...] HMCHOSTNAME.IBM.COM'

    @ex(hide=True)
    def _default(self):
        # Workaround for pickling error that's to come with Python 3.8
        multiprocessing.set_start_method("fork")
        
        init = BaseApp()

        with init as app:
            app.run()

        if self.app.pargs.json:
            jsonData = open(self.app.pargs.json, 'r')
            jsonData = json.load(jsonData)
            timeout = 60  # Time in minutes.
            postIPLSleep = 5
            preShutdownSleep = 10
            processesRandOpt = []
            processesWeights = []

            # Although defined with the -j flag this is mostly so that
            # I can import all of the settings. I don't think writing
            # this out to utilize multiprocessing would be worth the
            # stress at the moment.
            for key in jsonData:
                if ':' not in key:
                    init.log(
                        "error", "When using solely using the JSON flag, please provide the CEC and the image that you are trying to reach. (ex. M89:R74)")
                    return
                splitKey = key.split(':')
                cec = init.findCEC(splitKey[0])
                lpar = init.findLpar(splitKey[1], cec)
                
                lpar_config = LparConfig(cec, lpar, jsonData[key])

                # This function is responsible for IPLing the image and
                # storing the message notification recievers topic for
                # use later. This will be reused in the shutdown portion
                # of this code.
                init.topic = init.iplLpar(lpar_config)

                # Sleeping for a set amount of time to give our
                # subsystems a chance to come up gracefully. Variable
                # set at the top as postIPLSleep.
                init.sleep(lpar, postIPLSleep)

                # init.log(
                #     "info",
                #     "Starting java soakers",
                #     lpar
                # )

                # This function is responsible for starting Java soakers
                # on the system.

                # I think that this may have broken... I need to test
                # without it.

                # Maybe not it worked the second time.
                init.sendOSCommand(
                    "/j2heavy",
                    lpar
                )

                # This function is responsible for starting the CPU
                # soakers on the system. The parameters for the soakers
                # are as follows as of 06/06/2019:
                #
                # PROCESSORTYPE=CP
                # ASNAMEPFX=DBWBDBM1
                # NUMASIDS=40
                # NUMTASKS=1
                # WAITFREQUENCY=1
                # WAITDURATIONUS=500
                # INNERLOOP=1
                # OUTERLOOP=1
                # SUMMARYTIME=600
                # RUNTIME=12000
                # DISABLEFREQ=0
                # DISABLEDURUS=0
                # COMMONREAD=0
                # COMMONWRITE=0
                # THRASHREAD=4950
                # THRASHWRITE=1650
                init.submitJob(
                    "THRASHAK",
                    "SUPER.SUP.JCL",
                    lpar
                )

                # After 15 minutes of the boost being active cancel the
                # IPL Boost. We want to make sure that the boost is
                # actually getting canceled and that the blurring takes
                # place.
                task = threading.Timer(
                    900.0,
                    init.sendOSCommand,
                    args=["C TRSHC", lpar]
                )
                task.start()

                # This function is responsible for alternating system
                # System options at random intervals of time.
                p = multiprocessing.Process(
                    target=init.randomOption,
                    args=(
                        lpar,
                        timeout
                    )
                )
                processesRandOpt.append(p)

                # This function is responsible for alternating system
                # CPU weights at random intervals of time.
                p = multiprocessing.Process(
                    target=init.processWeights,
                    args=(
                        lpar,
                    ),
                    kwargs={'timeout': timeout}
                )
                processesWeights.append(p)

            # This segment is setting up our earlier defined process to
            # run.
            weightJoin = None
            for p in processesWeights:
                weightJoin = p
                p.start()

            # Sleeping for a set amount of time to give our
            # subsystems a chance to come up gracefully. Variable
            # set at the top as postIPLSleep.
            init.sleep(lpar, 1)

            # This segment is setting up our earlier defined process to
            # run.
            optionJoin = None
            for p in processesRandOpt:
                optionJoin = p
                p.start()

            # This segment is handling the joins for the Random Option
            # and the Random Weight portion that ran prior. This will
            # block the code from proceeding until the timeout that was
            # defined in the prior function hits.
            optionJoin.join()
            weightJoin.join()

            # We need to rerun the find on our lpar to get the current
            # status of the lpar. The findLpar function grabs a snapshot
            # of the LPAR object at the time. It doesn't auto update.
            # That being said, the lpar that we had in the beginning
            # was in the not-activated state. Going into the
            # shutdownLpar funtion with it in that state would skip over
            # the image because it thinks that it had already been taken
            # down.
            lpar_config.lpar = init.findLpar(splitKey[1], cec)

            # TODO: I need to add the shutdown proc before this function
            # gets kicked off so that I can test the shutdown boost as
            # well.

            init.sendOSCommand(
                "S IEASDBS",
                lpar
            )

            # Giving myself some time to see the shutdown message come
            # out.
            init.sleep(lpar, preShutdownSleep)

            # This function is responsible for bringing down our image
            # all the way through to the deactivate.
            init.shutdownLpar(lpar_config)

            return

        init.exitScript("Missing Arguments", None)


class MyApp(App):
    class Meta:
        label = 'BaseSupervisorWorkload'
        base_controller = 'base'
        handlers = [MyBaseController]


with MyApp() as app:
    app.run()
