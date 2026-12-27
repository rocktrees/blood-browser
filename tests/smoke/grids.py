"""Offline wire contract for structural tables. No site schema or live URLs."""
import itertools
import json
from pathlib import Path
import subprocess
import sys


def render(source, outputs="grids", *args):
    command = [str(Path(sys.argv[1]).resolve()), "render", "--no-js", "--clean-document",
               "--outputs", outputs, "--html", source, *args]
    return json.loads(subprocess.check_output(command, text=True, timeout=10))


def fixture(width, height):
    headings = "".join(f"<th scope=col>T{i}</th>" for i in range(width))
    body = ""
    for i in range(height):
        label = f"<th scope=row rowspan={height}>North</th>" if not i else ""
        cells = "".join(f"<td>{i:02}-{j:02}</td>" for j in range(width))
        body += f"<tr>{label}{cells}</tr>"
    return (f"<h2 id='region'>Schedule</h2><table aria-labelledby='region'>"
            f"<thead><tr><th rowspan=2>Zone</th><th colspan={width}>Period</th></tr>"
            f"<tr>{headings}</tr></thead><tbody>{body}</tbody>"
            f"<tfoot><tr><td colspan={width + 1}>End<br>Notes</td></tr></tfoot></table>")


def check(table, width, height):
    assert not table["warnings"] and not table["context_warnings"]
    assert table["header_rows"] == 2 and table["heading"] == "Schedule"
    assert len(table["rows"]) == height + 3 and len(table["columns"]) == width + 1
    assert table["rows"][-1]["kind"] == "foot"
    cells = table["cells"]
    assert len(cells) == len({c["node"] for c in cells}) == width * height + width + 4
    occupied = {}
    for cell in cells:
        for r in range(cell["row"], cell["row"] + cell["rowspan"]):
            for c in range(cell["column"], cell["column"] + cell["colspan"]):
                assert (r, c) not in occupied
                occupied[r, c] = cell
    assert set(occupied) == set(itertools.product(range(height + 3), range(width + 1)))
    for j in range(1, width + 1):
        assert table["columns"][j]["column_headers"] == [occupied[0, j]["node"], occupied[1, j]["node"]]
        assert occupied[1, j]["value"] == f"T{j-1}"
        for i in range(height):
            assert table["rows"][i + 2]["row_headers"] == [occupied[2, 0]["node"]]
            assert occupied[i + 2, j]["value"] == f"{i:02}-{j-1:02}"
    assert cells[-1]["value"] == "End\nNotes"


def main():
    for w, h in itertools.product([1, 2, 3, 5, 12], [1, 2, 4, 8]):
        source = "<details>" + fixture(w, h) + "</details>"
        result = render(source)
        assert set(result) == {"grids", "grid_warnings"} and not result["grid_warnings"]
        check(result["grids"][0], w, h)
        bundle = render(source, "grids,text,markdown")
        pair = render(source, "markdown,text")
        assert bundle == {**result, **pair}
    good = fixture(2, 3)
    for damaged in ["<tr><td hidden>42", "<tr><td rowspan=2>42", "<tr><td colspan=0>42",
                    "<tr><td>1<span hidden>0</span>2", "<tr><td style='opacity:0'>42",
                    "<tr><td><a>1</a><a>2</a>", "<tr><td colspan=9999999999>42",
                    "<tr><td>1<td rowspan=2>2<td>3<tr><td colspan=2>4<td>5"]:
        doc = render(f"<table>{damaged}</table>" + good)
        held, clean = doc["grids"]
        check(clean, 2, 3)
        assert "held_grid" in doc["grid_warnings"] and held["warnings"]
        assert not held["cells"] and not held["columns"] and not held["rows"]
    scoped = render(good, "grids", "--selector", "table")
    assert scoped["grids"][0]["heading"] == ""
    assert "unresolved_label" in scoped["grids"][0]["context_warnings"]
    duplicate = render("<h3 id='region' hidden>Old</h3>" + good)
    assert not duplicate["grids"][0]["heading"] and "Old" not in str(duplicate)
    assert not render("<div style='opacity:0'>" + good + "</div>")["grids"]
    source = ("<table><thead><tr><th>Room<th id='start'>Open</thead><tbody>"
              "<tr><th scope='rowgroup' rowspan=2 id='west'>West<td headers='start west'>09"
              "<tr><td headers='west start'>14</table>")
    cells = render(source)["grids"][0]["cells"]
    assert cells[3]["explicit_headers"] == [cells[1]["node"], cells[2]["node"]]
    assert cells[4]["explicit_headers"] == cells[3]["explicit_headers"][::-1]
    for invalid in ["<p id='west' hidden></p>" + source, source.replace("west start", "start"),
                    source.replace("west start", "start start"), source.replace("west start", "west other"),
                    source.replace("west start", ""), source.replace("rowspan=2", "rowspan=1")]:
        assert not render(invalid)["grids"][0]["cells"]
    print("20 span layouts and paired comparisons, 8 isolated failures, explicit references, scope and visibility passed")


if __name__ == "__main__":
    main()
