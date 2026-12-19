import json
import re

from app.config import get_settings
from tests.test_api import client  # noqa: F401

HTML = (get_settings().static_dir / "index.html").read_text(encoding="utf-8")


def _dicts() -> dict:
    m = re.search(r"const I18N=(\{.*?\});\n", HTML, re.S)
    assert m, "I18N dictionary not found"
    return json.loads(m.group(1))


def _used_keys() -> set[str]:
    keys = set(re.findall(r'data-i18n="([^"]+)"', HTML))
    keys |= {a.split(":", 1)[1] for a in re.findall(r'data-i18n-attr="([^"]+)"', HTML)}
    keys |= set(re.findall(r'\bT\("([^"]+)"', HTML))
    keys |= set(re.findall(r'"(e\.[\w.]+)"', HTML.split("const SRV_KEYS=")[1].split("\n")[0]))
    return keys


def test_languages_have_identical_keys():
    d = _dicts()
    assert set(d) == {"sr", "en"}
    assert d["sr"].keys() == d["en"].keys()


def test_every_used_key_is_translated():
    d = _dicts()
    missing = {k for k in _used_keys() if k not in d["sr"] or k not in d["en"]}
    assert not missing


def test_no_empty_translations():
    for lang, tr in _dicts().items():
        assert all(v.strip() for v in tr.values()), lang


def test_toggle_present_and_persisted():
    assert 'data-lang="sr"' in HTML and 'data-lang="en"' in HTML
    assert 'localStorage.setItem("lang"' in HTML


def test_catalog_has_english_texts():
    items = json.loads(get_settings().catalog_path.read_text(encoding="utf-8"))
    assert items and all(i.get("n_en") and i.get("d_en") for i in items)


def test_config_exposes_english_names(client):
    cakes = client.get("/api/config").json()["cakes"]
    assert all("n_en" in c for c in cakes)
