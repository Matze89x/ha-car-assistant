"""The Channel Builder (docs/channel-builder.md): the starter package docs/examples/channel-builder passes the package check, its service delivers raw values
that show up converted in their channels, the page's plugin.json is one the app accepts, ``tools/new_plugin.py --channels`` makes the very same skeleton and the
two helpers of the SDK speak the two calls for rows."""

import io
import json
import re
import runpy
import sys
import zipfile
from pathlib import Path

import check_plugin  # tools/ is on the path (conftest)
import new_plugin
import pytest
from tests.test_plugin_dev import run_tool
from tests.test_web import create_vehicle, slug

from carassistant import addons, db, pluginsvc

ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT / "docs"
EXAMPLE = DOCS / "examples" / "channel-builder"
SDK = DOCS / "examples" / "sdk" / "carassistant_sdk.py"
KEY = "channels"


def _manifest(path: Path = EXAMPLE / "plugin.json") -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def _fields(manifest: dict) -> list[tuple[str, str]]:
    [setting] = [s for s in manifest["settings"] if s["type"] == "items"]
    return [(f["key"], f["type"]) for f in setting["custom"]["fields"]]


def test_the_example_passes_the_package_check_without_a_word_about_its_rows():
    errors, notes = check_plugin.check(EXAMPLE)
    assert errors == []
    assert not [n for n in notes if "Setting" in n], notes
    code = (EXAMPLE / "service" / "main.py").read_text(encoding="utf-8")
    compile(code, "main.py", "exec")  # (not py_compile: that would write into the example)
    assert (EXAMPLE / "service" / "carassistant_sdk.py").read_bytes() == SDK.read_bytes()  # the copy never drifts from the library


def test_every_text_of_the_example_is_there_in_the_four_languages():
    data = _manifest()
    [setting] = data["settings"]
    custom = setting["custom"]
    [source] = [f for f in custom["fields"] if f["key"] == "source"]
    translated = [(data, ("name", "description", "docs")), (setting, ("label", "help")), (custom, ("label",))]
    translated += [(f, ("label",)) for f in custom["fields"] if f["type"] == "text"]
    translated += [(entry, ("label", "hint")) for entry in source["search"]]
    for node, keys in translated:
        for lang in ("de", "pl", "fr"):
            for key in keys:
                assert node["l10n"][lang][key], (lang, key, node.get("key") or node.get("value"))


@pytest.mark.parametrize("page", ["channel-builder.md", "channel-builder.de.md"])
def test_the_plugin_json_of_the_page_is_a_package_with_the_rows_of_the_example(page, tmp_path):
    text = (DOCS / page).read_text(encoding="utf-8")
    [block] = re.findall(r"```json\n(\{\s*\"id\".*?)\n```", text, re.DOTALL)
    shown = json.loads(block)
    folder = tmp_path / shown["id"]
    folder.mkdir()
    (folder / "plugin.json").write_text(block, encoding="utf-8")
    (folder / "service").mkdir()
    (folder / "service" / "main.py").write_text("", encoding="utf-8")
    errors, notes = check_plugin.check(folder)
    assert errors == [] and not [n for n in notes if "Setting" in n], (errors, notes)
    assert shown["min_app"] == _manifest()["min_app"] and _fields(shown) == _fields(_manifest())


@pytest.mark.parametrize("extra", [[], ["--name", "My sensors"]])
def test_the_generator_makes_the_skeleton_of_the_example(tmp_path, extra):
    assert new_plugin.main(["my-sensors", "--channels", *extra, "--out", str(tmp_path)]) == 0
    folder = tmp_path / "plugins" / "my-sensors"
    made, example = _manifest(folder / "plugin.json"), _manifest()
    name = "My sensors"
    assert made["id"] == "my-sensors" and made["name"] == name and {t["name"] for t in made["l10n"].values()} == {name}
    for data in (made, example):  # apart from the id and the name it is the example, to the letter
        data.pop("id")
        data.pop("name")
        for texts in data["l10n"].values():
            texts.pop("name")
    assert made == example
    for part in ("main.py", "carassistant_sdk.py"):
        assert (folder / "service" / part).read_bytes() == (EXAMPLE / "service" / part).read_bytes()
    assert check_plugin.check(folder)[0] == ["package.zip is missing - run tools/build_plugin_package.py."]
    [line] = json.loads((tmp_path / "plugins" / "index.json").read_text(encoding="utf-8"))["packages"]
    assert line["id"] == "my-sensors" and line["name"] == name


@pytest.mark.parametrize("args", [["--kind", "integration"], ["--connector"], ["--no-service"], ["--login", "oauth"]])
def test_the_generator_refuses_what_does_not_go_with_the_channel_builder(tmp_path, args, capsys):
    assert new_plugin.main(["my-sensors", "--channels", *args, "--out", str(tmp_path)]) == 2
    assert "--channels" in capsys.readouterr().out and not (tmp_path / "plugins").exists()


class _Installed:
    """The example installed for a car of the test app, its service loaded the way the add-on starts it - the Plugin API answered by the test client."""

    def __init__(self, client, tmp_path, monkeypatch):
        self.client, self.vid = client, create_vehicle(client)
        manifest = addons.parse_package((EXAMPLE / "plugin.json").read_bytes())
        with db.tx() as conn:
            source = conn.execute("SELECT id FROM sources LIMIT 1").fetchone()["id"]
            packed = io.BytesIO()
            with zipfile.ZipFile(packed, "w") as z:
                z.write(EXAMPLE / "service" / "main.py", "service/main.py")
            pluginsvc.store_package(manifest["id"], packed.getvalue(), "0" * 64, manifest["service"]["entry"], None, None)
            self.pk = addons.add(conn, self.vid, manifest, source, "0" * 64)
            conn.execute("UPDATE vehicle_addons SET active = 1 WHERE id = ?", (self.pk,))
            token = addons.new_token(conn, self.vid, addons.get(conn, self.vid, self.pk))
        self.headers = {"Authorization": f"Bearer {token}"}
        self.data = tmp_path / "service-data"
        self.data.mkdir()
        for key, value in {"CA_DATA_DIR": str(self.data), "CA_API_TOKEN": token, "CA_VEHICLE_ID": str(self.vid)}.items():
            monkeypatch.setenv(key, value)
        monkeypatch.syspath_prepend(str(EXAMPLE / "service"))
        monkeypatch.setattr(sys, "dont_write_bytecode", True)  # nothing of a test run lands in the example
        sys.modules.pop("carassistant_sdk", None)
        import carassistant_sdk as ca

        installed = self

        def call(api, method, path, body=None):
            answer = installed.client.request(method, f"/api/v1/vehicles/{installed.vid}{path}", json=body, headers=installed.headers)
            if answer.status_code >= 400:
                raise ca.ApiError(answer.status_code, answer.json().get("error", ""), answer.json().get("message", ""))
            return answer.json()

        monkeypatch.setattr(ca.Api, "_call", call)
        monkeypatch.setattr(ca, "run", lambda poll=None, every=None: None)
        self.logged: list[tuple[str, str]] = []
        monkeypatch.setattr(ca, "log", lambda message, level="info": self.logged.append((level, message)))
        ca._settings_seen.update(stamp=None, data={})
        self.ca, self.api = ca, ca.Api()
        self.service = runpy.run_path(str(EXAMPLE / "service" / "main.py"), run_name="plugin_main")

    def save(self, rows: list[dict], rules: dict[str, str] | None = None) -> None:
        """What the person does on the settings page: rows with name, source and channel, and the conversions; then Save."""
        form = {f"{KEY}__items": "1"}
        for n, own in enumerate(rows):
            form |= {f"{KEY}__~{n}__{k}": v for k, v in own.items()}
        form |= {f"r__{field}": rule for field, rule in (rules or {}).items()}
        assert self.client.post(f"/v/{slug(self.vid)}/plugins/{self.pk}/setup", data=form).status_code == 303
        with db.tx() as conn:  # what the add-on writes into settings.json of the service
            held = pluginsvc._settings_for_service(conn, addons.get(conn, self.vid, self.pk))
        (self.data / "settings.json").write_text(json.dumps(held), encoding="utf-8")
        self.ca._settings_seen.update(stamp=None, data={})

    def page(self) -> str:
        return self.client.get(f"/v/{slug(self.vid)}/plugins/{self.pk}/settings").text

    def car(self) -> dict:
        return self.client.get(f"/api/v1/vehicles/{self.vid}/data", headers=self.headers).json()["data"]


ROWS = [
    {"label": "Oil", "source": "temperature", "target": "oil_temp_c"},
    {"label": "Tank", "source": "level", "target": "fuel_level_pct"},
    {"label": "Door", "source": "door", "target": "doors.front_left"},
    {"label": "Own level", "source": "level", "target": "", "unit": "%"},
]
RULES = {
    "oil_temp_c": "value | float / 10 - 273.15",
    "fuel_level_pct": "value | float / 255 * 100",
    "doors.front_left": 'value == "open"',
    "row.~channels~3": "value | float / 2",  # (a new row has no id yet: the page names its conversion after its place)
}


@pytest.fixture()
def installed(client, tmp_path, monkeypatch):
    yield _Installed(client, tmp_path, monkeypatch)
    sys.modules.pop("carassistant_sdk", None)


def test_a_raw_value_sent_by_the_example_shows_up_converted_in_its_channel(installed):
    installed.save(ROWS, RULES)
    read = installed.client.get(f"/api/v1/vehicles/{installed.vid}/plugin-settings", headers=installed.headers).json()["settings"]
    assert read[KEY]["_custom"] == [  # the shape the page shows a script of one's own
        {"id": "row_1", "label": "Oil", "source": "temperature", "target": "oil_temp_c"},
        {"id": "row_2", "label": "Tank", "source": "level", "target": "fuel_level_pct"},
        {"id": "row_3", "label": "Door", "source": "door", "target": "doors.front_left"},
        {"id": "row_4", "label": "Own level", "source": "level", "unit": "%"},
    ]
    installed.service["poll"]()
    car = installed.car()
    assert car["oil_temp_c"] == pytest.approx(90.05) and car["fuel_level_pct"] == pytest.approx(50, abs=1)
    assert car["doors"]["front_left"] is False
    own = installed.api.rows()  # the helper that reads the rows: every row, after the conversion
    assert own["row_1"]["channel"] == "oil_temp_c" and own["row_1"]["value"] == pytest.approx(90.05) and own["row_1"]["unit"] == "°C"
    assert own["row_4"] == {**own["row_4"], "raw": "128", "value": 64, "unit": "%", "channel": "", "error": "", "skipped": False}
    page = installed.page()
    assert 'data-conv="oil_temp_c"' in page and "3632" in page and "90.05" in page and 'data-conv="row.row_4"' in page
    assert not [m for level, m in installed.logged if level != "info"]


def test_before_the_conversion_is_written_the_refused_raw_value_is_on_the_row_and_holds_back_nothing(installed):
    installed.save(ROWS)  # no conversion yet: 3632 is no oil temperature, "closed" is no yes / no
    installed.service["poll"]()
    assert "oil_temp_c" not in installed.car() and "fuel_level_pct" not in installed.car()  # both are out of range as they are
    page = installed.page()
    assert "3632" in page and "closed" in page  # the person sees what came and can write the conversion
    refused = [m for level, m in installed.logged if level == "warn"]
    assert any("oil_temp_c" in m for m in refused), refused
    assert installed.api.rows()["row_4"]["value"] == 128  # the row without channel got its value, whatever the others did
    with pytest.raises(installed.ca.ApiError) as refusal:  # why the service sends one channel a call: one refused value refuses them all
        installed.api.send({"oil_temp_c": 3632, "speed_kmh": 10})
    assert refusal.value.status == 422 and "speed_kmh" not in installed.car()


def test_nothing_is_sent_before_the_person_added_a_row(installed):
    installed.service["poll"]()
    assert installed.api.rows() == {} and not installed.logged


def test_the_helpers_for_rows_speak_the_two_calls_of_the_plugin_api(installed):
    installed.save([{"label": "Own level", "source": "level", "target": ""}])
    answer = installed.api.send_rows({"row_1": "7", "stranger": 1})
    assert answer["rows"]["row_1"]["raw"] == "7" and answer["rejected"] == {"stranger": "unknown_row"}
    assert installed.api.rows()["row_1"]["value"] == 7
    installed.api.send_rows({"row_1": None})
    assert installed.api.rows()["row_1"]["raw"] is None


def test_the_example_runs_in_a_real_app_and_delivers_a_row(tmp_path):
    assert new_plugin.main(["demo-channels", "--channels", "--out", str(tmp_path)]) == 0
    row = {"label": "Heading", "source": "level", "target": "heading_deg"}
    sets = [f"--set={KEY}__items=1", *(f"--set={KEY}__~0__{k}={v}" for k, v in row.items())]
    done = run_tool(str(tmp_path / "plugins" / "demo-channels"), "--once", "--no-watch", *sets)
    assert done.returncode == 0, done.stdout + done.stderr
    assert "POST /data -> 200" in done.stdout and "heading_deg" in done.stdout


@pytest.mark.parametrize("name", ["README", "start-here", "plugin-guide", "plugin-ai", "plugins", "conversion"])
@pytest.mark.parametrize("end", [".md", ".de.md"])
def test_the_pages_a_plugin_author_reads_lead_to_the_channel_builder(name, end):
    assert f"channel-builder{end}" in (DOCS / f"{name}{end}").read_text(encoding="utf-8")
    assert "channel-builder.md" in (DOCS / "llms.txt").read_text(encoding="utf-8")


def test_the_checker_hints_at_rows_that_pick_a_channel_but_say_no_source(tmp_path):
    data = _manifest()
    [setting] = data["settings"]
    setting["custom"]["fields"] = [f for f in setting["custom"]["fields"] if f["key"] != "source"]
    folder = tmp_path / "channel-builder"
    folder.mkdir()
    (folder / "plugin.json").write_text(json.dumps(data), encoding="utf-8")
    [hint] = [n for n in check_plugin.check(folder)[1] if "Setting" in n]
    assert "'source'" in hint and "docs/channel-builder.md" in hint
    setting["custom"]["fields"].append({"key": "address", "type": "text", "label": "Address"})  # any field that says where will do
    (folder / "plugin.json").write_text(json.dumps(data), encoding="utf-8")
    assert not [n for n in check_plugin.check(folder)[1] if "Setting" in n]


def test_the_checker_asks_for_min_app_and_names_the_page(tmp_path):
    data = _manifest()
    data.pop("min_app")
    folder = tmp_path / "channel-builder"
    folder.mkdir()
    (folder / "plugin.json").write_text(json.dumps(data), encoding="utf-8")
    notes = "\n".join(check_plugin.check(folder)[1])
    assert "set 'min_app'" in notes and "docs/channel-builder.md" in notes
