*** Settings ***
Documentation  IPL image, start trasher work, randomizing options and weights.
Library        ../BaseApp.py
Library        AsyncLibrary
*** Variables ***
${username}       %{HMC_USERNAME}
${password}       %{HMC_PASSWORD}
${hostname}       9.12.16.57
#Timer is in minutes
${timeout}        60
${loadAddress}    0A503
${loadParameter}  A5C047M
${CEC}            M89
${image}          R76
# These aren't working. I'll look into it later.
# ${globalSession}  createSession  ${hostname}  ${username}  ${password}
# ${globalClient}   createClient   ${globalSession}


*** Test Cases ***
IPL Image
  ${session}  createSession  ${hostname}     ${username}  ${password}
  ${client}   createClient   ${session}
  ${CEC}      findCECRobot   ${CEC}          ${client}
  ${LPAR}     findLpar       ${image}        ${CEC}
  iplLpar     ${LPAR}        ${loadAddress}  ${loadParameter}  ${hostname}  ${username}  ${password}

Start soakers, start randOpt, and weight swapping
  ${session}  createSession  ${hostname}  ${username}  ${password}
  ${client}   createClient   ${session}
  ${CEC}      findCECRobot   ${CEC}       ${client}
  ${LPAR}     findLpar       ${image}     ${CEC}
  BaseApp.sleep   ${LPAR}         5
  sendOSCommand   /j2heavy       ${LPAR}
  sendOSCommand   /cpusoak 1 15  ${LPAR}
  Async Run       randomOption   ${LPAR}   timeout=${timeout}
  processWeights  ${LPAR}         timeout=${timeout}

Shutdown Image
  ${session}  createSession  ${hostname}  ${username}  ${password}
  ${client}   createClient   ${session}
  ${CEC}      findCECRobot   ${CEC}       ${client}
  ${LPAR}     findLpar       ${image}     ${CEC}
  shutdownLpar  ${LPAR}       ${hostname}  ${username}  ${password}
