# The released app is built on GitHub and pulled ready-made (.github/workflows/release-image.yml, `image` in config.yaml). It can still be built on a device
# (a local copy without that line), from several internet sources (the base image, Alpine packages, PyPI): each step that needs the internet is therefore
# tried again a few times - one lost connection must not end in "Unknown error, see supervisor logs".
# There is no "syntax" line at the top on purpose: it makes every build fetch a Dockerfile front end from Docker Hub first - one more place that can fail
# on the device (a rate limit, a hiccup), and nothing in this file needs it.
ARG BUILD_FROM=ghcr.io/home-assistant/base:3.23
FROM ${BUILD_FROM}

ARG BUILD_VERSION
ARG BUILD_ARCH

# retry (defined in each step that needs it): runs a command up to 5 times, with a growing pause in between
RUN retry() { n=0; until "$@"; do n=$((n + 1)); [ "$n" -ge 5 ] && return 1; echo "attempt $n failed, again in $((n * 5)) s: $*"; sleep $((n * 5)); done; } \
 && retry apk add --no-cache python3 py3-pip tzdata curl tesseract-ocr tesseract-ocr-data-deu tesseract-ocr-data-eng tesseract-ocr-data-osd tesseract-ocr-data-pol tesseract-ocr-data-fra \
 && python3 -m venv /opt/venv

# constraints.txt: the exact version of EVERY package (the ones asked for and the ones they bring along): a new installation gets what the tests ran with
COPY requirements.txt constraints.txt /tmp/
RUN retry() { n=0; until "$@"; do n=$((n + 1)); [ "$n" -ge 5 ] && return 1; echo "attempt $n failed, again in $((n * 5)) s: $*"; sleep $((n * 5)); done; } \
 && retry /opt/venv/bin/pip install --no-cache-dir --retries 8 --timeout 60 -c /tmp/constraints.txt -r /tmp/requirements.txt && rm /tmp/requirements.txt /tmp/constraints.txt

COPY app /app
COPY run.sh /run.sh
RUN chmod a+x /run.sh

# The number of this app as Home Assistant shows it: every page shows it (config.app_version). Late in the file, so that the layers above stay cached from version to version.
ENV CARASSISTANT_BUILD_VERSION=${BUILD_VERSION}

WORKDIR /app
CMD ["/run.sh"]

LABEL io.hass.type="app" \
      io.hass.version="${BUILD_VERSION}" \
      io.hass.arch="${BUILD_ARCH}" \
      org.opencontainers.image.title="Car Assistant" \
      org.opencontainers.image.description="Vehicle logbook for Home Assistant" \
      org.opencontainers.image.source="https://github.com/Matze89x/ha-car-assistant"
