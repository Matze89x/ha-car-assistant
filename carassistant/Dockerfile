# syntax=docker/dockerfile:1
ARG BUILD_FROM=ghcr.io/home-assistant/base:3.23
FROM ${BUILD_FROM}

ARG BUILD_VERSION
ARG BUILD_ARCH

RUN apk add --no-cache python3 py3-pip tzdata tesseract-ocr tesseract-ocr-data-deu tesseract-ocr-data-eng \
 && python3 -m venv /opt/venv

COPY requirements.txt /tmp/requirements.txt
RUN /opt/venv/bin/pip install --no-cache-dir -r /tmp/requirements.txt && rm /tmp/requirements.txt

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
