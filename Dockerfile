# Everything the generators and checks need, for local use and CI.
#
#   docker build -t tuple .
#   docker run --rm -v "$PWD":/work tuple python3 -m tuple_kb --help
FROM ubuntu:24.04

ENV DEBIAN_FRONTEND=noninteractive PYTHONDONTWRITEBYTECODE=1

# KiCad from its own archive, which has 10.0 for x86 and ARM, and only the newest of it: an exact version would be gone with the next one.
# Last tried with 10.0.9
ARG KICAD_VERSION=10.0.*
RUN apt-get update && apt-get install -y --no-install-recommends ca-certificates curl gnupg software-properties-common \
    && add-apt-repository -y ppa:kicad/kicad-10.0-releases \
    && apt-get install -y --no-install-recommends \
        "kicad=${KICAD_VERSION}" kicad-footprints ngspice gcc libc6-dev python3-pip git fonts-dejavu-core \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt /tmp/requirements.txt
RUN pip3 install --no-cache-dir --break-system-packages -r /tmp/requirements.txt

RUN python3 -c "import cadquery, pcbnew, shapely, vtk; print('KiCad', pcbnew.Version())" && ngspice --version > /dev/null
WORKDIR /work
