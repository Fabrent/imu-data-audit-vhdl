import json
from imu import ROOT, verified

page = (
    (ROOT / "view.html")
    .read_text()
    .replace("CAPTURE", json.dumps(list(verified()), separators=(",", ":")))
)
(ROOT / "index.html").write_text(page)
