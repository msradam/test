FROM python:3.7.4

RUN mkdir -p /usr/src/lparlist
WORKDIR /usr/src/lparlist

COPY . /usr/src/lparlist/

RUN pip3 install --upgrade pip
RUN pip3 install --no-cache-dir .

CMD ["python3"]
