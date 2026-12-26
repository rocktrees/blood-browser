# Clean document Markdown (fork experiment)

Use `markdown --clean-document` or `POST /v1/markdown` with
`"clean_document":true` for a page with multiple content regions or no
article landmark. The option defaults to false. It conflicts with
`main_only`, `article_only` and `prefer_markdown`.

To obtain a second representation and omission warnings in one request,
see [paired render](PAIRED-RENDER.md). The single Markdown command still
returns only Markdown.

```sh
./install.sh build --prefix "$PWD/out"
out/bin/blood-browser markdown --clean-document --no-js \
  --html '<nav>Other years</nav><article>2020 Example</article><details><summary>Range</summary><p>Check when cold.</p></details>'
```

## What the comparison suggested

We inspected the following parts of Firecrawl at revision
`1a37707303568ba93e10e160834370e27bd06468`. The links point to the
reference implementation. The fork uses its own Blood code and existing
Markdown writer. No Firecrawl code or runtime dependency was added to the browser.

- [HTML cleanup](https://github.com/firecrawl/firecrawl/blob/1a37707303568ba93e10e160834370e27bd06468/apps/api/native/crates/firecrawl-core/src/html.rs#L1164-L1398)
  filters elements within the document and resolves relative references.
  This can preserve siblings that a single prose region would omit.
  Blood already resolves URLs. The new option walks the selected subtree
  and excludes structural noise, forms and common boilerplate tokens.
  Class matches are whole tokens. Table cells, rows and groups are exempt
  from this filter to avoid moving values to a different column.
- [Transform orchestration](https://github.com/firecrawl/firecrawl/blob/1a37707303568ba93e10e160834370e27bd06468/apps/api/src/scraper/scrapeURL/transformers/index.ts#L157-L189)
  retries an empty main-content result with full content. Our retry relaxes
  only five ambiguous class/ID tokens (`widget`, `sidebar`, `comments`,
  `popup`, `overlay`). It runs once, within the same selector. Navigation,
  interactive controls and visibility checks still apply.
- [Markdown conversion](https://github.com/firecrawl/firecrawl/blob/1a37707303568ba93e10e160834370e27bd06468/apps/api/src/lib/html-to-markdown.ts#L119-L199)
  has multiple backends. The tested configuration uses Turndown and its
  GFM plugin. We observed separate adjacent links and escaped leading
  hyphens in table cells. The fork separates adjacent anchors, writes
  `\-40` and `\--` in body cells, and recognizes short plain data tables.
  Blood's grid continues to handle row spans and stacked headers.
- The reference converter receives static HTML, including closed disclosures
  and sometimes hidden text. The fork opens closed `<details>` in a temporary
  DOM copy and recomputes styles for that copy. This adds work on pages with
  disclosures. It leaves the live page unchanged. A caller of the low-level
  `extract.markdown_at` function supplies its own DOM and computed styles;
  the CLI/HTTP rendering layer makes the expanded copy.

## Reproduce the comparison

```sh
blood test extract
blood test app -k 'clean document'
node tests/smoke/smoke.mjs out/bin/blood-browser --js
python3 tests/smoke/document.py out/bin/blood-browser
# Optional reference: requires Docker on PATH and a local image.
docker pull ghcr.io/firecrawl/firecrawl@sha256:23fa63a43fb26413e00770edbd15556ffa7b171e12b8bd5634accc83184eeea6
python3 tests/smoke/document.py out/bin/blood-browser --firecrawl
```

The optional reference uses the image's own `htmlTransform` and `parseMarkdown`
functions with the empty-result retry. The container runs without network
access. The fixtures use invented data and no external resources.

| Mode | All checks per case | Correct table facts | Matching Markdown row |
|---|---:|---:|---:|
| Ordinary Markdown | 3/8 | 3/4 | 0/4 |
| Main only | 4/8 | 3/4 | 0/4 |
| Article only | 1/8 | 0/4 | 0/4 |
| Clean document | 8/8 | 4/4 | 4/4 |
| Firecrawl HTML transform + Markdown | 2/8 | 1/4 | 1/4 |

The exact row check requires the escaped placeholder and normalizes
whitespace. The separate table check compares all headers and ordered
cells after unescaping hyphens. It rejects changed years, engines, units,
signs and swapped capacities. An ordinary Markdown table can pass that
check even if the citation string differs. In the merged-row fixture,
Firecrawl omitted the year cell in row two, leaving a shorter row.

These are targeted regression cases, with three variants of one merged-row
table. They do not predict average website accuracy. This mode can combine
different vehicles, lose content inside forms or include related material.
It does not infer applicability, validate arbitrary facts, run a second
page load or discover data missing from the supplied DOM. Continue to check
source context and use a fallback. Omit the flag to restore normal output.
