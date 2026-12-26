# Car Assistant Developer: the same app, built from the newest state of the `dev` branch of this repository.
# Home Assistant builds an add-on from its own folder only, so the source is fetched here at build time - just the folder of the app (about 5 MB:
# the whole repository is 60 MB, nearly all of it pictures of the manual). BUILD_VERSION changes with every dev version, which is what makes the
# download run again (an unchanged version reuses the cached layer).
# The build runs on the device of the user, and the step with the source (download + packages) runs again for EVERY dev version: each step that needs
# the internet is therefore tried again a few times (one lost connection must not end in "Unknown error, see supervisor logs").
# There is no "syntax" line at the top on purpose: it makes every build fetch a Dockerfile front end from Docker Hub first - one more place that can
# fail on the device, and nothing in this file needs it.
ARG BUILD_FROM=ghcr.io/home-assistant/base:3.23
FROM ${BUILD_FROM}

# The released app and this one share ONE MQTT broker and each has its own cars (numbered 1, 2, ...): this marks the Developer add-on, which then uses topics,
# IDs and an availability topic of its own (carassistant_dev...) and never takes an entity of the released app out of Home Assistant.
ENV CARASSISTANT_INSTANCE=dev

ARG BUILD_VERSION
ARG BUILD_ARCH
ARG SOURCE_BRANCH=dev

# retry (defined in each step that needs it): runs a command up to 5 times, with a growing pause in between
RUN retry() { n=0; until "$@"; do n=$((n + 1)); [ "$n" -ge 5 ] && return 1; echo "attempt $n failed, again in $((n * 5)) s: $*"; sleep $((n * 5)); done; } \
 && retry apk add --no-cache python3 py3-pip tzdata curl tesseract-ocr tesseract-ocr-data-deu tesseract-ocr-data-eng tesseract-ocr-data-osd tesseract-ocr-data-pol tesseract-ocr-data-fra \
 && python3 -m venv /opt/venv

RUN retry() { n=0; until "$@"; do n=$((n + 1)); [ "$n" -ge 5 ] && return 1; echo "attempt $n failed, again in $((n * 5)) s: $*"; sleep $((n * 5)); done; } \
 && echo "dev build ${BUILD_VERSION}" \
 && retry apk add --no-cache --virtual .source-deps git \
 && retry sh -c 'rm -rf /tmp/src && git clone --quiet --depth 1 --filter=blob:none --sparse --branch "$SOURCE_BRANCH" https://github.com/Matze89x/ha-car-assistant.git /tmp/src' \
 && retry git -C /tmp/src sparse-checkout set carassistant \
 && retry /opt/venv/bin/pip install --no-cache-dir --retries 8 --timeout 60 $(test -f /tmp/src/carassistant/constraints.txt && echo "-c /tmp/src/carassistant/constraints.txt") -r /tmp/src/carassistant/requirements.txt \
 && cp -r /tmp/src/carassistant/app /app \
 && cp /tmp/src/carassistant/run.sh /run.sh \
 && chmod a+x /run.sh \
 && rm -rf /tmp/src \
 && apk del .source-deps

# The number of this add-on as Home Assistant shows it (0.7.1.7): the source says only the release it is made for (0.7.0), but every page of the Developer add-on has to show
# the number it really has (config.app_version).
ENV CARASSISTANT_BUILD_VERSION=${BUILD_VERSION}

WORKDIR /app
CMD ["/run.sh"]

LABEL io.hass.type="app" \
      io.hass.version="${BUILD_VERSION}" \
      io.hass.arch="${BUILD_ARCH}" \
      org.opencontainers.image.title="Car Assistant Developer" \
      org.opencontainers.image.description="Car Assistant - the newest development state" \
      org.opencontainers.image.source="https://github.com/Matze89x/ha-car-assistant"
