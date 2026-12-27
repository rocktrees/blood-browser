"""Offline omission contract. Pass an optional previous binary for pair parity."""
import itertools
import json
from pathlib import Path
import subprocess
import sys


def render(program, source, outputs, *args):
    cmd = [program, "render", "--no-js", "--clean-document", "--outputs", outputs,
           "--html", source, *args]
    return json.loads(subprocess.check_output(cmd, timeout=15))


def main(program, baseline):
    def compare(source, *args, outputs="markdown,text,omissions"):
        report = render(program, source, outputs, *args)
        expected = render(baseline, source, "markdown,text", *args)
        assert set(expected) == {"markdown", "text", "warnings", "fallback"}
        assert set(report) == set(expected) | {"omissions", "omissions_truncated"}
        assert {k: report[k] for k in expected} == expected
        assert "PRIVATE" not in json.dumps(report)
        for entry in report["omissions"]:
            assert set(entry) == {"node", "scope_node", "scope_kind", "warnings"}
            assert type(entry["node"]) is int and type(entry["scope_node"]) is int
            assert entry["warnings"] and set(entry["warnings"]) <= set(expected["warnings"])
        return report

    panel = "<div hidden role=tabpanel data-key='PRIVATE'>PRIVATE</div>"
    for order in itertools.permutations(["markdown", "text", "omissions"]):
        report = compare(f"<main><section>A{panel}{panel}</section><section>B{panel}</section></main>",
                         outputs=",".join(order))
        a, b, c = report["omissions"]
        assert a["scope_node"] == b["scope_node"] != c["scope_node"]
        assert len({x["node"] for x in (a, b, c)}) == 3
        assert all(x["scope_kind"] == "section" for x in (a, b, c))
        assert report["warnings"] == ["hidden_structure"] and report["fallback"]

    report = compare(f"<main>{panel}<div id=chosen><details>Open{panel}</details></div></main>",
                     "--selector", "#chosen")
    assert "Open" in report["text"] and len(report["omissions"]) == 1
    assert report["omissions"][0]["scope_kind"] == "root"
    excluded = compare(f"<div hidden><section>{panel}</section></div>", "--selector", "section")
    assert excluded["warnings"] == ["excluded_root"] and not excluded["omissions"]
    for attr in ["hidden", "aria-hidden=true", "class=hidden", "style='display:none'",
                 "style='visibility:hidden'", "style='visibility:hidden' aria-hidden=true"]:
        report = compare(f"<article><table><tr><td>01<td {attr}>PRIVATE</table></article>")
        assert not report["text"] and not report["markdown"]
        item, = report["omissions"]
        assert item["scope_kind"] == "article" and "partial_grid" in item["warnings"]

    for length in (159, 160, 161):
        report = compare("<main>Keep<div hidden>" + "x" * length + "</div></main>")
        assert bool(report["omissions"]) == (length >= 160)
    for n in (0, 127, 128, 129):
        report = compare("<p>Keep</p>" + panel * n)
        assert len(report["omissions"]) == min(n, 128)
        assert report["omissions_truncated"] is (n > 128)
    report = compare("<p>Keep</p>" + panel * 128 + "<table><tr><td hidden>PRIVATE</table>")
    assert report["omissions_truncated"] and "partial_grid" in report["warnings"]
    assert report["fallback"] and not report["text"] and not report["markdown"]
    for scope in ("section", "article", "main"):
        site, = compare(f"<{scope}><div>Shown{panel}</div></{scope}>")["omissions"]
        assert site["scope_kind"] == scope
    a, b, c = compare(f"<div>A{panel}<div>B{panel}</div>{panel}</div>")["omissions"]
    assert a["scope_kind"] == b["scope_kind"] == "div"
    assert a["scope_node"] == c["scope_node"] != b["scope_node"]
    table, = compare("<div><table><tr><td hidden>PRIVATE<td>02</table></div>")["omissions"]
    assert table["scope_kind"] == "table" and "partial_grid" in table["warnings"]
    root, = compare(f"<article><div id=chosen>Shown{panel}</div></article>", "--selector", "#chosen")["omissions"]
    assert root["scope_kind"] == "root"
    print("28 paired comparisons passed: output order, scope, containment, disclosure, visibility, thresholds and limits")


if __name__ == "__main__":
    if len(sys.argv) not in (2, 3):
        raise SystemExit("usage: omissions.py BINARY [BASELINE_BINARY]")
    main(Path(sys.argv[1]).resolve(), Path(sys.argv[-1]).resolve())
