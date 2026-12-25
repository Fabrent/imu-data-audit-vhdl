"""Build index.html from the editable template view.html and the verified capture.

Deterministic: the same inputs always give the same bytes (the tests and CI rebuild and compare).
"""

import json

from imu import ROOT, verified


def render():
    """Return the page text: view.html with CAPTURE replaced by the verified rows as JSON."""
    template = (ROOT / "view.html").read_text(encoding="utf-8")
    if template.count("CAPTURE") != 1:
        raise ValueError("view.html must contain the CAPTURE placeholder exactly once")
    return template.replace("CAPTURE", json.dumps(list(verified()), separators=(",", ":")))


if __name__ == "__main__":
    (ROOT / "index.html").write_text(render(), encoding="utf-8", newline="\n")
