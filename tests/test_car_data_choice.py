"""The *Vehicle data* widget: every Plugin API channel has an icon, and the person ticks which values it shows (1 to 20)."""

from carassistant import connectors, i18n, status, widgets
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
    rows = status.car_data(LIVE, i18n.translator("en"))
    assert shown(rows) == ["speed", "battery12"]
    assert {"fuel_level_pct", "range_km", "locked"} <= {r["id"] for r in rows}


def test_the_ticked_rows_show_and_no_more_than_thirty():
    t = i18n.translator("de")
    assert shown(status.car_data(LIVE, t, chosen="range_km,locked")) == ["range_km", "locked"]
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
    ids = ",".join(r["id"] for r in status.car_data(live, t))
    assert ids.count(",") >= status.CAR_DATA_MAX
    assert len(shown(status.car_data(live, t, chosen=ids))) == status.CAR_DATA_MAX


def test_the_choice_is_kept_per_car_and_auto_clears_it():
    base = widgets.BY_KEY["car_data"]
    assert base.opts["channels"] == ""
    picked = widgets._chosen(base, {"channels": "range_km,locked"}, base)
    assert picked == {"channels": "range_km,locked"}
    old = widgets.replace(base, values=tuple(picked.items()))
    assert widgets._chosen(base, {"channels": ""}, old) == picked  # nothing asked: kept
    assert widgets._chosen(base, {"channels": "<x>"}, old) == picked
    assert widgets._chosen(base, {"channels": "auto"}, old) == {"channels": ""}
