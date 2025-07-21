# HMC Tooling

This codeset was written with the intention of making the lives of Development and Test at IBM easier. We've gone about trying to exploit the [Python zHMC Client](https://github.com/zhmcclient/python-zhmcclient) in order to make scripts and eventually APIs to automate the bring up of environments.

[![Python Version 3.11](https://img.shields.io/badge/python-v3.11-blue)](https://img.shields.io/badge/python-v3.11-blue)
[![Python Version 3.12](https://img.shields.io/badge/python-v3.12-blue)](https://img.shields.io/badge/python-v3.12-blue)
[![Python Version 3.13](https://img.shields.io/badge/python-v3.13-blue)](https://img.shields.io/badge/python-v3.13-blue)

## Getting Started

To start things off you'll need to clone the directory using the `git clone` command. To do so enter `git clone git@github.ibm.com:amkippin/lparlist.git` in your terminal. If you don't have an ssh key paired with your git account you can do the `git clone` using the https url (`git clone https://github.ibm.com/amkippin/lparlist`). `cd` into the directory. After doing so you'll need to `pip3 install pipenv`. This will install `pipenv`. Once pipenv is installed you'll be able to install dependencies using the `Pipfile` in the directory.

**Upon install, in the terminal run the command `pipenv install` to install the required packages.*

**When running the application pipenv creates a virtual environment to run in. To get into this virtual environment run the `pipenv shell` command. This command will needed whenever you'd like to run. Otherwise, this is not recommended, but if you don't want to run using a virtualenv you can `pipenv install --system`. This will install the packages directly on your system.*

**This is typically considered a poor package management practice in Python**

We've written several examples housed in the dev directory. Those examples are running based on the BaseApp.py file which houses the BaseApp class. BaseApp houses all of the methods we created to exploit the zHMC API's functionality. All of the scripts can be used with the following syntax `python lparScript.py -u USERNAME -p PASSWORD [options ...] HMC.HOSTNAME.IBM.COM`. Similarly the functionality can be accessed by importing the base class into your project.

## Compatible Option Flags

### The following table shows the compatible flags to use as options for the following files

File name| -j or --json | -l or --lparname | -m or --parameter | -a or --address | -c or --command
------------|------------|-------------|-------------|-------------|-------------
lparActivate.py|✅|✅|❌|❌|❌
lparCustomizationProfiles.py|✅|❌|❌|❌|❌
lparDeactivate.py|✅|✅|❌|❌|❌
lparIPL.py|✅|✅|❌|❌|❌
lparLoad.py|✅|✅|✅|✅|❌
lparMessageChannel.py|✅|✅|❌|❌|❌
lparSendOSCommand.py|✅|✅|❌|❌|✅
lparShutdown.py|✅|✅|❌|❌|❌
lparWeight.py|✅|✅|❌|❌|❌
randOpt.py|❌|✅|❌|❌|❌

**The `-u` and the `-p` flags are required for all files*

## Working with JSON files

In order to attempt to have this code be flexible enough to be applied on a server or locally we allow configurations to be written in JSON. To do so you can write a file and save it as `.json` file and reference it with the `-j` or `--json` flag and point it to the `.json` file

## Within our JSON file we can do several things

In the following file we're setting ourselves up to configure 3 different images, all on our example CEC E89. By starting a block out with `"E89:L75"`, we're stating that we want to bring up the image L75 on the CEC E89. From there we have 2 options. We can open up another block within that block called either `iplParms` or `imageAttributes`. `iplParms` holds the information needed for the load piece of our code and **is required**. `imageAttributes` holds information that'll be used to make changes to the activation profile before IPL. The `imageAttributes` portion is optional and is only needed if changes are going to be made to the activation profile. All of the attributes that can be set in the activation profile can be found in the [zHMC Documentation](https://www.ibm.com/support/pages/sites/default/files/inline-files/SC27-2638-02.pdf) starting on page 496.

```json
{
  "E89:L75":{
    "iplParms":{
      "load-address":"0A529",
      "load-parameter":"A5C037M"
    },
    "imageAttributes":{
      "number-shared-general-purpose-processors": 25,
      "number-shared-ziip-processors": 5,
      "initial-processing-weight": 500,
      "initial-ziip-processing-weight": 999
    }
  },
  "E89:L76":{
    "iplParms":{
      "load-address":"0A5AA",
      "load-parameter":"A5C027M"
    },
    "imageAttributes":{
      "number-shared-ziip-processors": 10,
      "workload-manager-enabled": false,
      "initial-processing-weight": 600
      "number-shared-ziip-processors": 10,
      "initial-ziip-processing-weight": 250
    }
  },
  "E89:L77":{
    "iplParms":{
      "load-address":"0A571",
      "load-parameter":"A5C017M"
    }
  }
}
```

**Work will be done to implement this as an API in the upcoming months.*

## Working with the [Robot Framework](http://robotframework.org)

One of the avenues that we wanted to venture down was the ability to write `.robot` scripts. Our hope is that the [Robot Framework](http://robotframework.org) in combination with our code can give us a way to write and implement tests using python. Robot gives us the ability to create test scenarios that are easily runnable without having to interact with the system.

**Further changes will be made to add in additional functionality to coincide with the System Test Org's vision for automation and universal testing.*
