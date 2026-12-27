"""Offline conformance checks for the experimental clean render with tables."""
import itertools
import json
from pathlib import Path
import subprocess
import sys


def section(label, count=2):
    rows = "".join(f"<tr><td>00{i // 2}</td><td>{i:03}</td><td></td></tr>"
                   for i in range(count))
    return (f"<section><h2>{label}</h2><table><caption>Inventory</caption><thead>"
            "<tr><th scope='col'>Code</th><th>Position</th><th>Notes</th></tr>"
            f"</thead><tbody>{rows}</tbody></table></section>")


def records(source, *args):
    command = [str(Path(sys.argv[1]).resolve()), "render", "--outputs", "text,tables,markdown",
               "--clean-document", "--no-js", "--html", source, *args]
    result = json.loads(subprocess.check_output(command, text=True, timeout=10))
    assert set(result) == {"markdown", "text", "fallback", "warnings", "tables"}
    assert result["fallback"] == bool(result["warnings"])
    for table in result["tables"]:
        if table["warnings"]:
            assert result["fallback"] and not table["rows"] and not table["headers"]
            assert not result["markdown"] and not result["text"]
    return result


def main():
    a, b = section("North"), section("South")
    result = records("<details>" + a + b + "</details>")
    assert not result["fallback"] and len(result["tables"]) == 2
    for table, heading in zip(result["tables"], ["North", "South"]):
        assert table["heading"] == heading and table["caption"] == "Inventory"
        assert table["headers"] == ["Code", "Position", "Notes"]
        assert [r["values"] for r in table["rows"]] == [["000", "000", ""], ["000", "001", ""]]
        ids = [table["section_node"], table["table_node"], *(r["node"] for r in table["rows"])]
        assert len(set(ids)) == 4

    cases = 0
    for hint, target, first in itertools.product(
            ["hidden", "aria-hidden='true'", "class='hidden'", "style='display:none'",
             "style='visibility:hidden'", "style='opacity:0'"],
            ["th", "td", "tr", "thead", "tbody"], [True, False]):
        damaged = b.replace("<" + target + ">", f"<{target} {hint}>", 1)
        assert damaged != b
        out = records(damaged + a if first else a + damaged)
        good, bad = out["tables"][int(first)], out["tables"][int(not first)]
        assert good["heading"] == "North" and len(good["rows"]) == 2 and not good["warnings"]
        assert bad["warnings"] and not bad["rows"]
        cases += 1

    for extra in ["<span hidden>2</span>", "<select><option>2</option></select>", "<s>2</s>",
                  "<span style='display:block'>2</span>", "<script>2</script>", "<style></style>",
                  "<span style='text-transform:uppercase'>old</span>", "<img alt='2'>"]:
        out = records(a.replace("000", f"0{extra}1", 1))
        assert out["tables"][0]["warnings"]
    for field in ["<a href='/a'>001</a><a href='/b'>002</a>", "<span style='font-size:0'>003</span>",
                  "<span>00</span><span>4</span>"]:
        out = records(a.replace("000", field, 1) + b)
        assert out["tables"][0]["warnings"] and len(out["tables"][1]["rows"]) == 2
    assert not records(a.replace("000", "<a href='/a'>00&amp;1</a>", 1))["fallback"]
    for altered in [a.replace("Notes", "code"), a.replace("<td>", "<td rowspan='2'>", 1),
                    a.replace("<td></td>", "", 1), a.replace("<th>Notes", "<td>Notes"),
                    a.replace("<table>", "<table role='PRESENTATION'>"), a.replace("North", ""),
                    a.replace("tbody", "tfoot"), a.replace("</thead><tbody>", "").replace("</tbody>", "</thead>"),
                    a.replace("<table>", "<p>only in winter</p><table>")]:
        assert records(altered)["tables"][0]["warnings"]
    for src in [a + section("NORTH"), "<p>except winter</p>" + a + b,
                a + "<div hidden>except winter</div>" + b, a + b + "<p>except winter</p>",
                "<section>" + a + b + "</section>"]:
        out = records(src)
        assert out["fallback"] and all(t["warnings"] for t in out["tables"])
    scoped = records("<p>Outside</p><main>" + a + "</main>", "--selector", "main")
    assert not scoped["fallback"] and "Outside" not in scoped["text"]
    for selector in ["section", "article"]:
        rejected = subprocess.run([str(Path(sys.argv[1]).resolve()), "render", "--no-js",
                                   "--outputs", "text,tables,markdown", "--clean-document",
                                   "--selector", selector, "--html", a + b], capture_output=True, timeout=10)
        assert rejected.returncode and b"North" not in rejected.stdout
    hidden = records("<div style='opacity:0'>" + b + "</div>", "--selector", "section")
    assert hidden["fallback"] and not hidden["tables"] and "South" not in str(hidden)
    many = records("".join(section(str(i)) for i in range(129)))
    assert "record_limit" in many["warnings"] and all(not t["rows"] for t in many["tables"])
    print(f"Passed {cases} sibling isolation cases, field and scope checks, ordering and bounds")


if __name__ == "__main__":
    main()
