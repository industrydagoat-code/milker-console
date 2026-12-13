"""Export an offline, non-updating evidence viewer. No outbound requests."""

from app import ROOT
from pathlib import Path
from store import unpack
import json, base64, sqlite3, sys


def export(state, db, out):
    c = sqlite3.connect(Path(db).resolve().as_uri() + "?mode=ro", uri=True)
    data = {
        "state": state,
        "records": [
            unpack(v) | dict(rowid=i)
            for i, v in c.execute(
                "select rowid,payload from events where ts<=? order by rowid",
                (state["frame"]["ts"],),
            )
        ],
        "frames": {
            str(t): unpack(v)
            for t, v in c.execute(
                "select ts,evidence from frames where ts<=?", (state["frame"]["ts"],)
            )
        },
    }
    c.close()
    for k, f in [
        ("comparison", "evidence/comparison.json"),
        ("runs", "history/legacy.json"),
        ("studies", "history/btc03.json"),
        ("historical", "evidence/historical.json"),
        ("trial", "evidence/forward.json"),
    ]:
        data[k] = json.loads((ROOT / f).read_text())
    data["state"]["delivery"] = {}
    web = ROOT / "web"
    s = (
        (web / "index.html")
        .read_text()
        .replace(
            '<link rel="stylesheet" href="/style.css" />',
            "<style>" + (web / "style.css").read_text() + "</style>",
        )
    )
    s = s.replace(
        "/mascot.svg",
        "data:image/svg+xml;base64,"
        + base64.b64encode((web / "mascot.svg").read_bytes()).decode(),
    )
    s = s.replace(
        '<script src="/charts.js"></script>',
        "<script>window.CAPTURE="
        + json.dumps(data, separators=(",", ":")).replace("<", r"\u003c")
        + "</script><script>"
        + (web / "charts.js").read_text()
        + "</script>",
    )
    s = s.replace(
        '<script src="/ui.js"></script>',
        "<script>" + (web / "ui.js").read_text() + "</script>",
    )
    Path(out).write_text(s)


if __name__ == "__main__":
    export(json.loads(Path(sys.argv[1]).read_text()), sys.argv[2], sys.argv[3])
