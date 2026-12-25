"""Field patterns real job sites use are read, filled and, for uploads, seen.

Needs Chromium (python -m playwright install chromium); skipped without it.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from sushi import directfill          # noqa: E402

PAGE = """<form>
<x-f></x-f><x-f></x-f>
<input placeholder="Full name"><input placeholder="Email address">
<p>Resume</p><button type=button>Attach</button><input type=file style="display:none">
<p id=q>Do you require sponsorship? *</p>
<div role=group aria-labelledby=q><button type=button>Yes</button><button type=button id=no>No</button></div>
<p id=r>About you</p><div contenteditable=true role=textbox aria-labelledby=r></div>
</form><script>
customElements.define('x-f', class extends HTMLElement { constructor() { super();
  this.attachShadow({mode:'open'}).innerHTML = '<label for=i>First name</label><input id=i>'; } });
document.getElementById('no').onclick = e => window.picked = e.target.innerText;
</script>"""


def test_hard_fields_are_read_and_written():
    sync_api = pytest.importorskip("playwright.sync_api")
    with sync_api.sync_playwright() as pw:
        try:
            browser = pw.chromium.launch()
        except sync_api.Error as exc:
            pytest.skip(f"no Chromium: {exc}")
        page = browser.new_page()
        page.set_content(PAGE)
        fields = json.loads(page.evaluate(directfill.READ_JS))["fields"]
        labels = [f["label"] for f in fields]
        for wanted in ("First name", "Full name", "Email address", "Resume",
                       "Do you require sponsorship? *", "About you"):
            assert wanted in labels, (wanted, labels)
        assert len({f["key"] for f in fields}) == len(fields), "keys repeat"

        by = {f["label"]: f for f in fields}
        plan = directfill.Plan()
        for label, value in (("Full name", "Maya"), ("About you", "Hello"),
                             ("Do you require sponsorship? *", "No")):
            f = by[label]
            plan.fills.append(directfill.Filled(
                key=f["key"], label=label, value=value, source="profile",
                widget=f.get("widget", "")))
        done = json.loads(page.evaluate(directfill.fill_script(plan)))
        assert len(done["filled"]) == 3, done
        assert page.evaluate("window.picked") == "No"
        after = {f["label"]: f["value"]
                 for f in json.loads(page.evaluate(directfill.READ_JS))["fields"]}
        assert after["Full name"] == "Maya" and after["About you"] == "Hello"
        assert after["Do you require sponsorship? *"] == "No"
        browser.close()


def test_a_phone_code_list_takes_the_numbers_own_code():
    options = ["+1 United States", "+1 Canada", "+44 United Kingdom", "+4 Elsewhere"]
    assert directfill._closest_option("+44 7700 900482", options) == "+44 United Kingdom"
    assert directfill._closest_option("+1 212 555 0100", options) == ""
