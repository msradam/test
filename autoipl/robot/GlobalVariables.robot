*** Settings ***
Documentation  IPL image(s) and start trasher work as well as randomizing options and weights.
Library        ../BaseApp.py
Library        AsyncLibrary
*** Variables ***
${username}       %{HMC_USERNAME}
${password}       %{HMC_PASSWORD}
${hostname}       ioshmc3.pok.stglabs.ibm.com
${globalSession} =  createSession  ${hostname}  ${username}  ${password}
${globalClient} =   createClient   ${globalSession}
# These aren't working. I'll look into it later.


*** Test Cases ***
Create Session
  ${globalSession}=  createSession  ${hostname}  ${username}  ${password}

Create Client
  ${globalClient}   createClient  ${globalSession}

List CECs
  getCECs     ${globalClient}

Find CEC
  ${CECs}     getCECs        ${globalClient}
  findCEC     M87            ${CECs}

Get LPARs
  ${CECs}     getCECs        ${globalClient}
  ${M87}      findCEC        M87          ${CECs}
  getLPARs    ${M87}

Find Lpar
  ${CECs}     getCECs        ${globalClient}
  ${M87}      findCEC        M87          ${CECs}
  ${LPARs}    getLPARs       ${M87}
  findLpar    R75            ${LPARs}

# IPL R75 & R76
#   ${session}  createSession  ${hostname}  ${username}  ${password}
#   ${client}   createClient   ${session}
#   ${CECs}     getCECs        ${client}
#   ${M87}      findCEC        M87          ${CECs}
#   ${LPARs}    getLPARs       ${M87}
#   ${R75}      findLpar       R75          ${LPARs}
#   ${R76}      findLpar       R76          ${LPARs}
#   async run   iplLpar        ${R75}       0A5AA        A5C027M      ${hostname}  ${username}  ${password}
#   iplLpar     ${R76}         0A5AA        A5C027M      ${hostname}  ${username}  ${password}
#
# Start soakers, start randOpt, and weight swapping
#   ${session}     createSession  ${hostname}  ${username}  ${password}
#   ${client}      createClient   ${session}
#   ${CECs}        getCECs        ${client}
#   ${M87}         findCEC        M87          ${CECs}
#   ${LPARs}       getLPARs       ${M87}
#   ${R75}         findLpar       R75          ${LPARs}
#   ${R76}         findLpar       R76          ${LPARs}
#   BaseApp.sleep  5
#   sendOSCommand  /j2heavy       ${R75}
#   sendOSCommand  /j2heavy       ${R76}
#   sendOSCommand  /cpusoak 1 15  ${R75}
#   sendOSCommand  /cpusoak 1 15  ${R76}
#   async run      randomOption   ${R75}       timer=15
#   async run      randomOption   ${R76}       timer=15
#   async run      updateWeight   ${R75}       timer=15
#   updateWeight   ${R76}         timer=15
#   # Run Keywords   randomOption   ${R75}       timer=15     AND   updateWeight  ${R75}  timer=15
#
#
# Shutdown R75
#   ${session}    createSession  ${hostname}  ${username}  ${password}
#   ${client}     createClient   ${session}
#   ${CECs}       getCECs        ${client}
#   ${M87}        findCEC        M87          ${CECs}
#   ${LPARs}      getLPARs       ${M87}
#   ${R75}        findLpar       R75          ${LPARs}
#   ${R76}        findLpar       R76          ${LPARs}
#   shutdownLpar  ${R75}         ${hostname}  ${username}  ${password}
#   shutdownLpar  ${R76}         ${hostname}  ${username}  ${password}
