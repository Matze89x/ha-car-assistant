"""The *Vehicle data* widget: every Plugin API channel has an icon, and the person ticks which values it shows (1 to all of them)."""

from carassistant import cardata, connectors, i18n, status, widgets
from carassistant.icons import ICONS

LIVE = {
    k: (v, None) for k, v in {"speed_kmh": "50", "fuel_level": "40", "range_km": "300", "battery_12v_v": "13.8", "locked": "locked"}.items()
}


def shown(rows):
    return [r["id"] for r in rows if r["on"]]


def test_every_channel_has_an_icon():
    missing = connectors.CLAIMABLE - {"measured_at"} - set(status.CHANNEL_ICONS)
    assert not missing
    assert set(status.CHANNEL_ICONS.values()) <= set(ICONS)


def test_without_a_choice_the_classic_rows_show():
    rows = cardata.rows(LIVE, i18n.translator("en"))
    assert shown(rows) == ["speed", "battery12"]
    assert {"fuel_level_pct", "range_km", "locked"} <= {r["id"] for r in rows}


def test_the_ticked_rows_show_and_no_more_than_the_limit():
    t = i18n.translator("de")
    assert shown(cardata.rows(LIVE, t, chosen="range_km,locked")) == ["range_km", "locked"]
    live = {key: ("1", None) for key in ("speed_kmh", "outside_temp_c", "coolant_temp_c", "oil_temp_c", "consumption", "consumption_kwh")}
    live |= {key: ("1", None) for key in ("battery_12v_v", "battery_pct", "speed_limit_kmh", "oil_level_pct", "odometer_km", "fuel_level")}
    live |= {key: ("1", None) for key in ("range_km", "electric_range_km", "heading_deg", "charge_voltage_v", "charge_current_a")}
    live |= {key: ("1", None) for key in ("charge_phases", "charge_total_kwh", "charge_temp_c", "charge_session_kwh", "fuel_amount")}
    live |= {
        key: ("1", None)
        for key in ("charge_current_limit_a", "dpf_soot_g", "dpf_regen_km_since", "dpf_regen_h_since", "dpf_regen_aborted", "oil_ash_g")
    }
    live |= {key: ("on", None) for key in ("ignition",)} | {
        key: ("Town", None) for key in ("place", "street", "charge_mode", "charge_fault")
    }
    ids = ",".join(r["id"] for r in cardata.rows(live, t))
    assert len(shown(cardata.rows(live, t, chosen=ids))) == ids.count(",") + 1
    many = [{"id": f"own.x.{i}", "icon": "gauge", "label": str(i), "value": "1", "group": "own:x"} for i in range(cardata.MAX_ROWS + 5)]
    assert len(shown(cardata.rows(live, t, chosen="all", own=many))) == cardata.MAX_ROWS


def test_every_channel_with_a_value_has_a_row_of_its_own():
    """A new channel of the Plugin API belongs into the widget, too: each name that can be read or claimed."""
    live = {key: ("1", None) for key, _lo, _hi in connectors.NUMBERS.values()}
    live |= {key: ("no", None) for key in connectors.BOOLS} | {live_key: ("x", None) for live_key, _n, _w in connectors.TEXTS.values()}
    live |= {"charge_state": ("charging", None), "alarm_state": ("armed", None), "ignition": ("off", None), "locked": ("locked", None)}
    live |= {"odometer_km": ("1000", None), "vin": ("EXAMPLE1234567890", None), "position": ("52.1,9.2", None), "warnings": ("{}", None)}
    live |= {
        "doors": (
            '{"front_left": true, "front_right": false, "rear_left": false, "rear_right": false, "trunk": false, "hood": false}',
            None,
        ),
        "windows": ('{"front_left": false, "front_right": false, "rear_left": false, "rear_right": false, "sunroof": true}', None),
        "tyre_pressure_bar": ('{"fl": 2.4, "fr": 2.4, "rl": 2.2, "rr": 2.2}', None),
        "lights": ('{"low_beam": false, "high_beam": false, "hazard": false, "parking": false, "fog": false}', None),
    }
    rows = cardata.rows(live, i18n.translator("de"), chosen="all")
    ids = [r["id"] for r in rows]
    assert len(ids) == len(set(ids))
    # the channels whose value stands in a row that has another name
    other = {
        "fuel_level_pct": "fuel_level_pct",
        "speed_kmh": "speed",
        "speed_limit_kmh": "speed_limit",
        "battery_12v_v": "battery12",
        "battery_12v_pct": "battery12_pct",
    }
    other |= {"outside_temp_c": "outside", "cabin_temp_c": "cabin", "coolant_temp_c": "coolant", "oil_temp_c": "oil_temp"}
    other |= {"consumption_l_100km": "consumption", "consumption_kwh_100km": "consumption_kwh", "battery_pct": "battery"}
    other |= {"adblue_level_pct": "adblue", "adblue_range_km": "adblue", "oil_level_pct": "oil_level", "additive_level_pct": "additive"}
    other |= {
        "service_due_days": "service",
        "service_due_km": "service",
        "oil_change_due_days": "oil_change",
        "oil_change_due_km": "oil_change",
    }
    other |= {"charging": "charging", "washer_low": "washer", "brake_pad_warning": "brake", "coolant_low": "coolant_lvl"}
    other |= {"brake_fluid_low": "brake_fluid", "tyre_pressure_bar": "tyres", "lights": "lights"}
    # the diagnosis channels are about the plug, not about the car: left out of the widget on purpose (owner, 2026-12-24)
    missing = [n for n in sorted(connectors.CLAIMABLE - {"measured_at", *connectors.DIAG_CHANNELS}) if other.get(n, n) not in ids]
    assert not set(connectors.DIAG_CHANNELS) & set(ids)
    assert not missing
    assert shown(rows) == ids
    assert not {"doors.front_left", "tyre_pressure_bar.fl"} & set(shown(cardata.rows(live, i18n.translator("de"))))  # not by itself


def test_the_choice_is_kept_per_car_and_auto_clears_it():
    base = widgets.BY_KEY["car_data"]
    assert base.opts["channels"] == ""
    picked = widgets._chosen(base, {"channels": "range_km,locked"}, base)
    assert picked == {"channels": "range_km,locked"}
    old = widgets.replace(base, values=tuple(picked.items()))
    assert widgets._chosen(base, {"channels": ""}, old) == picked  # nothing asked: kept
    assert widgets._chosen(base, {"channels": "<x>"}, old) == picked
    assert widgets._chosen(base, {"channels": "auto"}, old) == {"channels": ""}
