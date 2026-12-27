"""End-to-end offline checks for render --outputs markdown,text --clean-document."""
import itertools
import json
from pathlib import Path
import subprocess
import sys

from document import EXPECTED, TABLE, facts


def render(html, *options, clean=True):
    args = [str(Path(sys.argv[1]).resolve()), "render", "--outputs", "markdown,text",
            "--no-js", "--html", html, *options]
    if clean:
        args.append("--clean-document")
    result = json.loads(subprocess.check_output(args, text=True, timeout=10))
    if clean:
        assert set(result) == {"markdown", "text", "fallback", "warnings"}
        assert result["fallback"] == bool(result["warnings"])
    return result


def supports(result, quote, context):
    # A single representation must supply both parts. Never join fields.
    return not result["fallback"] and any(
        quote in result[key] and context in result[key] for key in ("markdown", "text"))


def check_partial_grids():
    hints = ["hidden", "class='hidden'", "aria-hidden='true'",
             "style='display:none'", "style='visibility:hidden'"]
    count = 0
    for width, hint, target in itertools.product([2, 3, 5, 8], hints, ["th", "td", "tbody", "tr"]):
        def attrs(tag):
            return hint if target == tag else ""

        def cells(tag):
            return "".join(f"<{tag} {attrs(tag) if i == 1 else ''}>Field {i}</{tag}>"
                           for i in range(width))

        result = render(f"<table><thead><tr>{cells('th')}</tr></thead>"
                        f"<tbody {attrs('tbody')}><tr {attrs('tr')}>{cells('td')}</tr></tbody></table>")
        assert "partial_grid" in result["warnings"] and not result["text"] and not result["markdown"]
        count += 1
    print(f"Withheld {count} partial grids")


def main():
    html = """<header>DECOY</header><main><h1>2020 Example</h1>
      <p>Measure <b>when cold</b> only.</p><a href="https://example.org/check">Method</a>
      <nav>DECOY</nav><form>DECOY</form><details><summary>Limits</summary>""" + TABLE + """
      </details><pre>Code<span class="hidden">DECOY</span></pre></main>"""
    pair = render(html)
    assert "DECOY" not in str(pair) and not pair["fallback"]
    assert facts(pair["markdown"]) == EXPECTED
    assert supports(pair, "Measure when cold only.", "2020 Example")
    assert supports(pair, r"| 2020 | 2.5 L | 4.8 qt | \-- |", "2020 Example")
    assert not supports(pair, "Measure when cold only.", "[Method](https://example.org/check)")
    assert not supports(pair, "2.0 L | 4.8 qt", "2020 Example")
    assert set(render(html, clean=False)) == {"text", "markdown"}

    hidden = "<dl><dt>DECOY</dt><dd>Other</dd></dl>"
    for hint in ["hidden", "class='hidden'", "aria-hidden='true'", "style='display:none'"]:
        result = render(f"<main>Right</main><div {hint}>{hidden}</div>")
        assert "hidden_structure" in result["warnings"] and "DECOY" not in str(result)
        assert not supports(result, "Right", "Right")
    assert "hidden_structure" in render("<p>Visible</p><div role='tabpanel' hidden>Alternate</div>")["warnings"]
    assert "filtered_structure" in render("<p>Visible</p><form>" + TABLE + "</form>")["warnings"]
    check_partial_grids()
    assert "relaxed_classes" in render("<div class='widget'>Recovered</div>")["warnings"]
    assert "hidden_prose" in render("<p>Keep</p><div hidden>" + "Text " * 40 + "</div>")["warnings"]
    assert "filtered_prose" in render("<p>Keep</p><div class='sidebar'>" + "Text " * 40 + "</div>")["warnings"]
    scoped = render(f"<main>Right</main><div hidden>{hidden}</div>", "--selector", "main")
    assert not scoped["fallback"] and scoped["text"] == "Right"
    for ancestor in ["class='hidden'", "hidden", "aria-hidden='true'", "role='navigation'"]:
        result = render(f"<div {ancestor}><p id='sub'>DECOY</p></div>", "--selector", "#sub")
        assert result["fallback"] and "DECOY" not in str(result)
    print("Passed: two views, scoped selection, complete rows, omission warnings, cross-view rejection and default compatibility")


if __name__ == "__main__":
    main()
