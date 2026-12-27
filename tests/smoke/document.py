"""Offline Markdown checks. All vehicle labels, data and URLs are synthetic."""
import argparse
import json
import pathlib
import re
import subprocess


IMAGE = "ghcr.io/firecrawl/firecrawl@sha256:23fa63a43fb26413e00770edbd15556ffa7b171e12b8bd5634accc83184eeea6"
# Use the installed APIs in an optional isolated reference container. No browser,
# API credentials, remote pages or model calls. Retry only an empty conversion.
REFERENCE = """
const {htmlTransform} = require('./dist/src/scraper/scrapeURL/lib/removeUnwantedElements');
const {parseMarkdown} = require('./dist/src/lib/html-to-markdown');
async function convert(html, main) {
    const cleaned = await htmlTransform(html, 'https://example.org/', {onlyMainContent: main});
    return parseMarkdown(cleaned);
}
(async () => {
    const results = [];
    for (const html of JSON.parse(require('fs').readFileSync(0,'utf8'))) {
        const first = await convert(html,true);
        results.push(first.trim() ? first : await convert(html,false));
    }
    console.log('RESULT ' + JSON.stringify(results));
})().catch(err => {console.error(err); process.exitCode = 1});
"""
TABLE = """<table><tr><th>Year</th><th>Engine</th><th>Capacity</th><th>Minimum</th></tr>
<tr><td rowspan="2">2020</td><td>2.0 L</td><td>4.2 qt</td><td>-40 °C</td></tr>
<tr><td>2.5 L</td><td>4.8 qt</td><td>--</td></tr></table>"""
EXPECTED = [
    ["Year", "Engine", "Capacity", "Minimum"],
    ["2020", "2.0 L", "4.2 qt", "-40 °C"],
    ["2020", "2.5 L", "4.8 qt", "--"],
]
CASES = [
    ("siblings", "<article>Model X</article><article>Check cold</article>" + TABLE,
     ["Model X", "Check cold"], True),
    ("disclosure", "<details><summary>Specifications</summary>" + TABLE +
     "<p hidden>DECOY</p><p style='display:none'>DECOY</p></details>", ["Specifications"], True),
    ("nested header", "<header>DECOY</header><article><header>Model X</header>Check cold</article>",
     ["Model X", "Check cold"], False),
    ("noise", "<div>Model X</div><nav>DECOY</nav><aside>DECOY</aside><form>DECOY</form>"
     "<footer>DECOY</footer><div class='panel sidebar'>DECOY</div>", ["Model X"], False),
    ("retry", "<div class='widget'>Check cold<nav>DECOY</nav></div>", ["Check cold"], False),
    ("links", "<a href='https://example.org/x'>A</a><a href='https://example.org/y'>B</a>",
     ["[A](https://example.org/x)\n[B](https://example.org/y)"], False),
    ("cell class", TABLE.replace("<td>2.0", "<td class='widget'>2.0"), [], True),
    ("simple table", TABLE.replace(' rowspan="2"', '').replace('<td>2.5', '<td>2020</td><td>2.5'),
     [], True),
]


def facts(md):
    # Small oracle for these known pipe-free cells only. Preserve position,
    # signs, units, capitalization and missing data; ignore padding and \-.
    rows = []
    for line in md.splitlines():
        if not line.startswith("|") or not line.endswith("|"):
            continue
        cells = [c.strip().replace(r"\-", "-") for c in line[1:-1].split("|")]
        if not all(re.fullmatch(r":?-{2,}:?", c) for c in cells):
            rows.append(cells)
    return rows


def check(label, results):
    passed = tables = quotes = 0
    failed = []
    assert len(results) == len(CASES)
    for (name, _, context, table), text in zip(CASES, results):
        correct = facts(text) == EXPECTED
        if table:
            tables += correct
            quotes += r"| 2020 | 2.5 L | 4.8 qt | \-- |" in " ".join(text.split())
        if (correct or not table) and all(s in text for s in context) and "DECOY" not in text:
            passed += 1
        else:
            failed.append(name)
    print(label, f"cases={passed}/{len(CASES)} facts={tables}/4 row_quotes={quotes}/4", failed)
    if label == "--clean-document":
        assert not failed and quotes == 4
        original = results[0]
        for wrong in [original.replace("2020", "2018"), original.replace("qt", "L"),
                      original.replace("-40", "40"), original.replace("2.5 L", "2.0 L"),
                      original.replace("4.2", "tmp").replace("4.8", "4.2").replace("tmp", "4.8")]:
            assert facts(wrong) != EXPECTED
        print("Rejected five altered fact sets")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("binary", type=pathlib.Path)
    parser.add_argument("--firecrawl", action="store_true", help="requires the pinned image already in Docker")
    args = parser.parse_args()
    for flag in ["", "--main-only", "--article-only", "--clean-document"]:
        command = [str(args.binary.resolve()), "markdown", "--no-js"] + ([flag] if flag else [])
        check(flag or "markdown", [subprocess.check_output(command + ["--html", html],
              text=True, timeout=10) for _, html, _, _ in CASES])
    if args.firecrawl:
        result = subprocess.check_output([
            "docker", "run", "--pull=never", "-i", "--rm", "--network=none", "--read-only",
            "--user=1000:1000", "--cap-drop=ALL", "--memory=1g", "--entrypoint=node",
            IMAGE, "-e", REFERENCE], input=json.dumps([c[1] for c in CASES]), text=True, timeout=45)
        check("Firecrawl transform", json.loads(next(line[7:] for line in result.splitlines()
                                                       if line.startswith("RESULT "))))


if __name__ == "__main__":
    main()
