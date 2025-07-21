# Licensed Materials - Property of IBM
# 5737-K97
# © Copyright IBM Corp. 2019, 2020
# US Government Users Restricted Rights -
# Use, duplication or disclosure restricted by
# GSA ADP Schedule Contract with IBM Corp.

PYPI_REPO_ALIAS            := nexus-lparlist
PYPI_REPO                  := avengers.pok.stglabs.ibm.com:30085/repository/
PROJECT                    := lparlist
VERSION                    := $(shell cat lparlist/__version__.py | sed -n -e "s/__version__.*=.*\"\\(.*\)\"/\1/p")
COLOR0                     :=  \033[0m
COLOR1                     :=  \033[33m
COLOR2                     :=  \033[36m

.PHONY: check-env
check-env:
	echo "PROJECT -> $(PROJECT) \nVERSION -> $(VERSION)" 

.PHONY: init
init: ## initializes environment by installing setuptools and wheel
init:
	python3 -m pip install --user --upgrade twine setuptools wheel

.PHONY: clean
clean: ## clean any left over build files
clean:
	-rm 
	-rm -rf ./build
	-rm -rf ./dist
	-rm -rf ./$(PROJECT).egg-info
	-rm -f *.log

.PHONY: build
build: ## build the lparlist python package
build:
	python3 setup.py sdist bdist_wheel

.PHONY: test
test: ## run unit and integration tests
test: test-unit test-it

.PHONY: test-it
test-unit: ## run integration tests
test-unit:
	pytest lparlist/it/unit

.PHONY: test-unit
test-unit: ## run unit tests
test-unit:
	pytest lparlist/test/unit

.PHONY: upload
upload: ## clean, build, and upload wheel
upload: clean build upload-wheel

.PHONY: upload-wheel
upload-wheel: ## upload the python wheel
upload-wheel:
	python3 -m twine upload --repository $(PYPI_REPO_ALIAS) dist/*

.PHONY: install
install: ## install the python package
install:
	python3 -m pip install .

.PHONY: uninstall
uninstall: ## uninstall the locally installed python package
uninstall:
	python3 -m pip uninstall $(PROJECT)==$(VERSION)

.PHONY: requirements
requirements: ## uninstall the locally installed python package
requirements:
	pipenv sync
	pipenv run pip freeze > requirements.txt

.PHONY: help
help: ## display helpful information
help:
	@IFS=$$'\n' ; \
	help_lines=(`fgrep -h "##" $(MAKEFILE_LIST) | fgrep -v fgrep | sed -e 's/\\$$//' | sed -e 's/##/:/' | sort`); \
	printf "$(COLOR1)Usage:$(COLOR0)\n"; \
	printf "  make [$(COLOR2)target$(COLOR0)]\n\n"; \
	printf "$(COLOR1)Targets:$(COLOR0)\n"; \
	for help_line in $${help_lines[@]}; do \
		IFS=$$':' ; \
		help_split=($$help_line) ; \
		help_command=`echo $${help_split[0]} | sed -e 's/^ *//' -e 's/ *$$//'` ; \
		help_info=`echo $${help_split[2]} | sed -e 's/^ *//' -e 's/ *$$//'` ; \
		printf "  $(COLOR2)%-30s$(COLOR0) %s\n" $$help_command $$help_info ; \
	done
