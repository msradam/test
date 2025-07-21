*** Settings ***
Documentation  Travis CI Testing
Library        ../BaseApp.py
Library        AsyncLibrary
*** Variables ***
${username}       %{HMC_USERNAME}
${password}       %{HMC_PASSWORD}
${hostname}       9.12.16.60
#Timer is in minutes
${timeout}        240
${loadAddress}    0A503
${loadParameter}  A5C047M
${CEC}            T87
${image}          R74
${osCommand}      /j2heavy
${sleepTimer}     5
${jobLib}         SUPER.SUP.JCL
${job}            THRASHAK
# These aren't working. I'll look into it later.
# ${globalSession}  createSession  ${hostname}  ${username}  ${password}
# ${globalClient}   createClient   ${globalSession}


*** Test Cases ***
createSession
  createSession  ${hostname}  ${username}  ${password}

createClient
  ${session}    createSession  ${hostname}  ${username}  ${password}
  createClient  ${session}

listCECs
  ${session}  createSession  ${hostname}  ${username}  ${password}
  ${client}   createClient   ${session}
  getCECs     ${client}

listLPARs
  ${session}  createSession  ${hostname}  ${username}  ${password}
  ${client}   createClient   ${session}
  ${CEC}      findCECRobot   ${CEC}       ${client}
  getLPARs    ${CEC}

findCEC
  ${session}    createSession  ${hostname}  ${username}  ${password}
  ${client}     createClient   ${session}
  findCECRobot  ${CEC}         ${client}

findLpar
  ${session}  createSession  ${hostname}     ${username}  ${password}
  ${client}   createClient   ${session}
  ${CEC}      findCECRobot   ${CEC}          ${client}
  findLpar    ${image}       ${CEC}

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
  BaseApp.sleep   ${LPAR}        ${sleepTimer} 
  sendOSCommand   ${osCommand}   ${LPAR}
  submitJob       ${jobLib}      ${job}   ${LPAR}
  Async Run       randomOption   ${LPAR}   timeout=${timeout}
  processWeights  ${LPAR}        timeout=${timeout}

Shutdown Image
  ${session}  createSession  ${hostname}  ${username}  ${password}
  ${client}   createClient   ${session}
  ${CEC}      findCECRobot   ${CEC}       ${client}
  ${LPAR}     findLpar       ${image}     ${CEC}
  shutdownLpar  ${LPAR}       ${hostname}  ${username}  ${password}
