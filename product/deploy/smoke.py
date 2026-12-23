"""Exercise only synthetic fixtures against an already deployed demo."""

import argparse
import json
import re
from urllib.error import HTTPError
from urllib.request import Request, urlopen


def verify(origin: str) -> None:
    def request(path: str, payload=None, *, headers=None):
        data = None if payload is None else json.dumps(payload).encode()
        options = {"Origin": origin, "Sec-Fetch-Site": "same-origin"}
        if data is not None:
            options["Content-Type"] = "application/json"
        options.update(headers or {})
        with urlopen(Request(origin + path, data=data, headers=options), timeout=90) as response:
            return response.read(), response.headers

    def get_json(path: str, payload=None):
        return json.loads(request(path, payload)[0])

    assert get_json("/health")["status"] == "ok"
    html, headers = request("/")
    assert b'<div id="root">' in html
    assert "frame-ancestors 'none'" in headers["Content-Security-Policy"]
    assets = sorted(set(re.findall(
        r'(?:src|href)="(/assets/[^"\s]+\.(?:js|css))"', html.decode()
    )))
    assert any(asset.endswith(".js") for asset in assets), "Missing frontend entry script"
    assert any(asset.endswith(".css") for asset in assets), "Missing frontend stylesheet"
    for asset in assets:
        content, asset_headers = request(asset, headers={"Cache-Control": "no-cache"})
        expected_type = "javascript" if asset.endswith(".js") else "text/css"
        assert content and expected_type in asset_headers.get("Content-Type", ""), asset
    defaults = get_json("/api/v1/demo")["defaults"]
    path = "/api/v1/demo/recalculate"
    base = get_json(path, defaults)
    assert base["scenario"]["selected"] == ["B", "C"]
    assert base["scenario"]["profit_vnd"] == 205_000_000
    stress = get_json(path, defaults | {"cost_deltas_vnd": {"B": 70_000_000}})
    assert stress["scenario"]["selected"] == ["A", "C"]
    assert stress["scenario"]["profit_vnd"] == 160_000_000
    forced = get_json(path, defaults | {"forced_ids": ["A", "B"]})
    assert forced["scenario"]["status"] == "INFEASIBLE"
    withdrawal = get_json(path, defaults | {"withdrawn_ids": ["Y"]})
    assert withdrawal["consortium"]["options"][0]["member_ids"] == ["X", "Z"]
    analysis = get_json("/api/v1/demo/documents/sample-analysis")
    assert analysis["synthetic"] is True and len(analysis["pages"]) == 2
    try:
        request(path, defaults, headers={"Origin": "https://untrusted.example"})
    except HTTPError as error:
        assert error.code == 403
    else:
        raise AssertionError("Untrusted origin was accepted")
    print(json.dumps({
        "origin": origin,
        "status": "passed",
        "frontend_assets": assets,
        "baseline_profit_vnd": base["scenario"]["profit_vnd"],
        "pdf_pages": len(analysis["pages"]),
    }, indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("origin", help="HTTPS origin printed by modal deploy (no trailing slash)")
    verify(parser.parse_args().origin.rstrip("/"))
