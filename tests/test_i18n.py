import json
import re

from app.config import get_settings
from tests.test_api import client  # noqa: F401

STATIC = get_settings().static_dir
HTML = (STATIC / "index.html").read_text(encoding="utf-8")
JS = (STATIC / "app.js").read_text(encoding="utf-8")


def _dicts() -> dict:
    m = re.search(r"const I18N=(\{.*?\});\n", JS, re.S)
    assert m, "I18N dictionary not found"
    return json.loads(m.group(1))


def _used_keys() -> set[str]:
    keys = set(re.findall(r'data-i18n="([^"]+)"', HTML))
    keys |= {a.split(":", 1)[1] for a in re.findall(r'data-i18n-attr="([^"]+)"', HTML)}
    keys |= set(re.findall(r'\bT\("([^"]+)"', JS))
    keys |= set(re.findall(r'"(e\.[\w.]+)"', JS.split("const SRV_KEYS=")[1].split("\n")[0]))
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
    assert 'localStorage.setItem("lang"' in JS


def test_catalog_has_english_texts():
    items = json.loads(get_settings().catalog_path.read_text(encoding="utf-8"))
    assert items and all(i.get("n_en") and i.get("d_en") for i in items)


def test_config_exposes_english_names(client):
    cakes = client.get("/api/config").json()["cakes"]
    assert all("n_en" in c for c in cakes)


def test_index_has_no_inline_script_or_handlers():
    """CSP forbids 'unsafe-inline' scripts: only external <script src> and no on* attributes."""
    scripts = re.findall(r"<script\b([^>]*)>(.*?)</script>", HTML, re.S | re.I)
    assert scripts, "app.js script tag missing"
    for attrs, body in scripts:
        assert "src=" in attrs and not body.strip(), f"inline script: {attrs!r} {body[:40]!r}"
    assert not re.search(r"<[^>]+\son[a-z]+\s*=", HTML, re.I), "inline event handler attribute"
    assert not re.search(r"javascript:", HTML, re.I)


def test_app_js_is_served(client):  # noqa: F811
    r = client.get("/static/app.js")
    assert r.status_code == 200 and "javascript" in r.headers["content-type"]


def test_fonts_are_self_hosted():
    assert "fonts.googleapis.com" not in HTML and "fonts.gstatic.com" not in HTML
    files = re.findall(r"url\(/static/fonts/([\w.-]+)\)", HTML)
    assert files and all((STATIC / "fonts" / f).is_file() for f in files)
    assert HTML.count("font-display:swap") == len(files)
    csp = next(
        line for line in (STATIC.parent / "deploy" / "nginx.conf").read_text().splitlines() if "Content-Security-Policy" in line
    )
    assert "font-src 'self';" in csp and "gstatic" not in csp and "googleapis" not in csp
