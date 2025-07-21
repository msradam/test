*** Settings ***
Documentation    Setting up a script to IPL an image.
# We need to point Robot to the code that we're gonna be using which is in our BaseApp
Library          ../BaseApp.py
*** Variables ***
# We can use this section to set a few variable so that we can change things in one spot
${username}        YOURUSERNAME
${password}        YOURPASSWORD
${hostname}        HMC.HOSTNAME.IBM.COM
${loadAddress}     0A5AA
${loadParameter}   A5C027M

*** Test Cases ***
# The first line that we have non indented is the title of the test that's gonna be run.
IPLR75
# From there what follows is what were going to be doing in our test. For this example we're looking to IPL a system. We're going to do this by using function that are in the BaseApp class of our library mentioned at the top of our script.
# From there we can go about creating a session, forming a client, and then going through the typical IPL steps through our BaseApp code. 
  ${session}  createSession  ${hostname}     ${username}       ${password}
  ${client}   createClient   ${session}
  ${CECs}     getCECs        ${client}
  ${E87}      findCEC        E87             ${CECs}
  ${LPARs}    getLPARs       ${M87}
  ${L75}      findLpar       L75             ${LPARs}
  iplLpar     ${R75}         ${loadAddress}  ${loadParameter}  ${hostname}  ${username}  ${password}
