#!/usr/bin/env python

import zhmcclient
import requests
from cement import Controller, ex
from cement.core.foundation import App
# from collections import OrderedDict


class MyBaseController(Controller):
    class Meta:
        label = 'base'
        description = "Gets information from the HMC using the HMC APIs"
        arguments = [
            (['-u', '--username'], dict(action='store', help="Use specified username")),
            (['-p', '--password'], dict(action='store', help="Use specified password")),
            (['hostname'], dict(action='store', help="Connect to specified HMC"))
        ]

    @ex(hide=True)
    def _default(self):
        self.app.log.info('Inside MyBaseController.default()')

        session = zhmcclient.Session(
            self.app.pargs.hostname, self.app.pargs.username, self.app.pargs.password)
        client = zhmcclient.Client(session)

        # ToDo - filtering based on CECNAME

        cpcs = client.cpcs.list(full_properties=True)
        
        # Python2 version: cec = filter(lambda cec: cec.name == 'M87', cpcs)
        # in Python3 list comprehension can be used to accomplish the same 
        # task. The efficiency of either method is negligible however 
        # it is the more "pythonic" method. 
        cec = [cec for cec in cpcs if cec.name == 'M87']
        cec = cec[0]
        # print cec
        print('Retrieving the properties...')
        for x in cec.properties:
            print(x)
            
    #     print(cec)
    #     cpc = cpcs.find_by_name('M87')
    #     pprint(sorted(cpc.properties))

    #     print((cpc.properties['machine-model']))
    #     print((cpc.properties['machine-type']))
    #     print((cpc.properties['processor-count-general-purpose']))
    #     print((cpc.properties['processor-count-aap']))
    #     print((cpc.properties['processor-count-iip']))

    #     lpars = cec.lpars.list()

    #     activation_profiles = cpc.image_activation_profiles.list()

    #     partition = partitions[0]
    #     print(partition)
    #     partition.pull_full_properties()
    #     # pprint(partition.properties)

    #     lpar = lpars[0]
    #     print(lpar)
    #     for x in lpars:
    #     	x.pull_full_properties()
    #     	print((x.properties['partition-number']))

    #     # Python2 Version:  lpar = filter(lambda lpar: lpar.name == 'TA4', lpars)
    #     # Again list comprehension can be used to complete the tsst of the fliter function
    #     # This is also a more readable format.
    #     lpar = [lpar for lpar in lpars if lpar.name == 'TA4']
    #     print(lpar)
    #     lpar = lpar[0]
    #     print(lpar)
    #     print('Retrieving the properties...')
    #     for x in lpar.properties:
    #         print(x)

    #     pprint(sorted(lpar.properties))
        
    #     total_cp_weight = 0
    #     total_zaap_weight = 0
    #     total_ziip_weight = 0
    
    #     lpar_dict = OrderedDict()
    
    #     for lpar in lpars:
    #         self.app.log.info("Processing " + lpar.name)
    #         if lpar.get_property('status') == 'not-activated':
    #             print('\tDown')
    
    #         else:
    
    #             initial_processing_weight = lpar.get_property(
    #                 'initial-processing-weight')
    #             current_zaap_processing_weight = lpar.get_property(
    #                 'current-aap-processing-weight')
    #             current_ziip_processing_weight = lpar.get_property(
    #                 'current-ziip-processing-weight')
    
    #             if initial_processing_weight is not None:
    
    #                 lpar_info = dict()
    
    #                 print("\t" + "Initial weight: " + \
    #                     str(initial_processing_weight))
    #                 print("\t" + "Current ZAAP weight: " + \
    #                     str(current_zaap_processing_weight))
    #                 print("\t" + "Current ZIIP weight: " + \
    #                     str(current_ziip_processing_weight))
    
    #                 total_cp_weight = total_cp_weight + initial_processing_weight
    
    #                 if current_zaap_processing_weight is not None:
    #                     total_zaap_weight = total_zaap_weight + current_zaap_processing_weight
    
    #                 if current_ziip_processing_weight is not None:
    #                     total_ziip_weight = total_ziip_weight + current_ziip_processing_weight
    
    #                 lpar_info['initial-processing-weight'] = initial_processing_weight
    #                 lpar_info['current-aap-processing-weight'] = current_zaap_processing_weight
    #                 lpar_info['current-ziip-processing-weight'] = current_ziip_processing_weight
    
    #                 # lpar_info['next-activation-profile']  =
    #                 # print lpar.properties['last-used-activation-profile']
    #                 # print lpar.properties['next-activation-profile-name']
    
    #                 print(cpc.image_activation_profiles.find(
    #                     **{'name': lpar.properties['next-activation-profile-name']}))
    
    #                 lpar_dict[lpar.name] = lpar_info
    
    #             # else:
    #             # 	print initial_processing_weight
    #             # 	print session.get(lpar.properties['object-uri'])
    #             # 	print lpar
    
    #     print(total_cp_weight)
    
    #     # Need to add the newly added lpar info fields from above.
    #     for lpar in lpar_dict:
    #         print((lpar_dict[lpar]['initial-processing-weight'], total_cp_weight,
    #                cpc.properties['processor-count-general-purpose']))
    #         print((lpar_dict[lpar]['current-aap-processing-weight'],
    #                total_zaap_weight, cpc.properties['processor-count-aap']))
    #         print((lpar_dict[lpar]['current-ziip-processing-weight'],
    #                total_ziip_weight, cpc.properties['processor-count-iip']))
    
    #         lpar_dict[lpar]['cp_entitlement'] = float(
    #             lpar_dict[lpar]['initial-processing-weight']) / total_cp_weight * cpc.properties['processor-count-general-purpose']
    
    #         try:
    #             lpar_dict[lpar]['zaap_entitlement'] = float(
    #                 lpar_dict[lpar]['current-aap-processing-weight']) / total_zaap_weight * cpc.properties['processor-count-aap']
    #         except TypeError:
    #             lpar_dict[lpar]['zaap_entitlement'] = 0
    
    #         try:
    #             lpar_dict[lpar]['ziip_entitlement'] = float(
    #                 lpar_dict[lpar]['current-ziip-processing-weight']) / total_ziip_weight * cpc.properties['processor-count-iip']
    #         except TypeError:
    #             lpar_dict[lpar]['ziip_entitlement'] = 0
    
    #         print(lpar + " CP entitlement:  " + \
    #             str(lpar_dict[lpar]['cp_entitlement']))
    #         print(lpar + " ZAAP entitlement:  " + \
    #             str(lpar_dict[lpar]['zaap_entitlement']))
    #         print(lpar + " ZIIP entitlement:  " + \
    #             str(lpar_dict[lpar]['ziip_entitlement']))

    # @expose(help=("Calculate LPAR CPU entitlements"))
    # def lpar_entitlement(self):
    #     pass

class MyApp(App):
    class Meta:
        label = 'lparlist'
        base_controller = 'base'
        handlers = [MyBaseController]


with MyApp() as app:
    app.run()
