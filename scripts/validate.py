"""Check generated Lab 8 artifacts without hardware or npm dependencies."""

import json
import re
from pathlib import Path

from generate import EXERCISES

ROOT = Path(__file__).resolve().parents[1]
SKETCH = (ROOT / "firmware" / "sketch.ino").read_text(encoding="utf-8")


def main():
    for name in EXERCISES:
        folder = ROOT / name
        config = (folder / "wokwi" / "config.h").read_text(encoding="utf-8")
        sketch = (folder / "wokwi" / "sketch.ino").read_text(encoding="utf-8")
        flow = json.loads((folder / "flows.json").read_text(encoding="utf-8"))
        diagram = json.loads((folder / "wokwi" / "diagram.json").read_text(encoding="utf-8"))
        assert sketch == SKETCH, name
        match = re.search(r'#define BASE_TOPIC "([^"]+)"', config)
        assert match, name
        base = match.group(1)
        ids = {node["id"] for node in flow}
        assert len(ids) == len(flow), f"duplicate flow id in {name}"
        base_nodes = [node for node in flow if node["type"] == "ui_base"]
        assert len(base_nodes) == 1 and base_nodes[0].get("theme", {}).get("name"), name
        for node in flow:
            for output in node.get("wires", []):
                assert set(output) <= ids, f"broken wire in {name}"
            if node["type"] == "mqtt in":
                assert node["topic"].startswith(base + "/"), name
        assert {n["topic"] for n in flow if n["type"] == "mqtt in"} == {
            base + "/v3/state", base + "/v5", base + "/v0", base + "/v1"
        }, name
        out = [n for n in flow if n["type"] == "mqtt out"]
        assert len(out) == 1 and out[0]["retain"] == "false", name
        switch = [n for n in flow if n["type"] == "ui_switch"]
        assert len(switch) == 1 and switch[0]["passthru"] is False, name
        parts = {part["id"] for part in diagram["parts"]}
        assert {"esp", "led", "btn", "dht"} <= parts, name
        for left, right, *_ in diagram["connections"]:
            for endpoint in (left, right):
                if not endpoint.startswith("$"):
                    assert endpoint.split(":", 1)[0] in parts, name
        print(f"{name}: OK ({len(flow)} flow nodes)")


if __name__ == "__main__":
    main()
