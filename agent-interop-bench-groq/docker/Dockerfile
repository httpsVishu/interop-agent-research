# One image holds every tool needed to build and test PJRmi.
# The agent never sees the internet, so everything must be installed here.
FROM ubuntu:24.04
ENV DEBIAN_FRONTEND=noninteractive

RUN apt-get update && apt-get install -y --no-install-recommends \
      openjdk-17-jdk maven git build-essential \
      python3 python3-pip python3-venv python3-dev \
    && rm -rf /var/lib/apt/lists/*

# Add every Python dependency PJRmi's tests need. Read PJRmi's README and
# its .github/workflows folder to see its real build and test setup.
RUN pip3 install --break-system-packages pytest numpy python-snappy psutil plumbum

# py3c is a header-only library that PJRmi's C extension includes.
RUN git clone --depth 1 https://github.com/encukou/py3c.git /tmp/py3c \
    && cp -r /tmp/py3c/include/* /usr/local/include/ \
    && rm -rf /tmp/py3c

WORKDIR /repo
CMD ["sleep", "infinity"]