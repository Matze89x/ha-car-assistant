"""The service of a plugin with the Channel Builder (docs/channel-builder.md): the person adds rows on the settings page - a name, a source, a channel and a
conversion - and this program only delivers the raw values. It converts nothing.

Replace read_source() with your device or web service and name your sources in plugin.json (the list "search" of the field "source").
Try it on your computer with:  python tools/plugin_dev.py <the folder of the plugin>
"""

import carassistant_sdk as ca

api = ca.Api()  # the Plugin API of Car Assistant, with the token and the car of this service
SETTING = "channels"  # the key of the "items" setting in plugin.json


def read_source() -> dict:
    """TODO: read your device or web service and return {source: raw value}, just as it arrives. A source that has nothing to say is left out."""
    return {"temperature": 3632, "level": 128, "door": "closed"}  # made-up raw values, so that you see something arrive


def rows() -> list[dict]:
    """The rows the person added: {"id", "label", "source", "target" (the channel, absent while Disconnected), "unit"}."""
    stored = ca.settings().get(SETTING) or {}
    return [row for row in stored.get("_custom", []) if row.get("kind") != "header"]  # (a heading is no row)


def body_for(channel: str, value) -> dict:
    """The body of POST data for one channel: "doors.front_left" is the part front_left of doors; a name that starts with "car." is one name."""
    field, dot, part = channel.partition(".")
    if not dot or channel.startswith("car."):
        return {channel: value}
    return {field: {part: value}}


def poll():
    """Every minute: a row with a channel is sent under the channel's name, a row without one as the raw value of the row."""
    raw = read_source()
    without_channel = {}
    for row in rows():
        source = row.get("source")
        if source not in raw:
            continue
        channel = row.get("target")
        if not channel:
            without_channel[row["id"]] = raw[source]
            continue
        try:
            api.send(body_for(channel, raw[source]))  # one call per channel: a value the app refuses holds back no other one
        except ca.ApiError as exc:
            if exc.status != 422:
                raise
            ca.log(f"{channel} refused ({exc.message}): write a conversion in the row", "warn")
    if without_channel:
        api.send_rows(without_channel)


ca.run(poll, every=60)
