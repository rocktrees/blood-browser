# Table records from independent sections

Use this experimental fork mode for a labeled, rectangular table or sibling
`<section>` elements with one table each. A hidden cell can shift a value to
the wrong column. This mode withholds an uncertain table while retaining
the records of an independently labeled sibling. The full document still
requires fallback.

```sh
./install.sh build --prefix "$PWD/out"
out/bin/blood-browser render --no-js --clean-document --outputs markdown,text,tables \
  --html '<section><h2>North</h2><table><tr><th>Code</th><th>Count</th></tr><tr><td>007</td><td>02</td></tr></table></section><section><h2>South</h2><table><tr><th>Code</th><th>Count</th></tr><tr><td hidden>008</td><td>03</td></tr></table></section>'
```

For `POST /v1/render` set `outputs` to `["markdown","text","tables"]`
in any order, `clean_document` to `true` and `javascript` to `false` for
static input. Set the usual `html` or `url` and optional `selector`. The
request uses the same styled DOM and expanded disclosures as the
[paired renderer](PAIRED-RENDER.md). Network controls are separate.

## Reading the response

In the example, `fallback` is true, `warnings` includes `partial_grid`
and `held_table`, and both full-page strings are empty. `tables[0]`
has heading `North`, headers `["Code","Count"]`, and one row whose
`values` are `["007","02"]`. `tables[1]` has warnings and no rows.

- `section_node`, `table_node` and each row's `node` are DOM indexes
  within that one snapshot. Store the source identity and content digest
  separately. Never look up these indexes in a different snapshot.
- `heading` and `caption` preserve the visible labels. A held table may
  have blank labels. `headers` and each row's `values` are ordered
  strings. Whitespace is collapsed. Leading zeros, empty cells and
  repeated values are preserved. Do not deduplicate by a single column.
- If the task needs the whole page, honor `fallback`. If the task needs
  a specific independent table, require an empty local `warnings` array,
  exact expected labels and headers, and independent source and scope
  checks. Structural completeness cannot establish applicability. Never
  fill missing headers or values from a sibling or another representation.

## What gets held

The reader accepts one heading before the table or a caption, a first
row of at least two distinct nonempty `th` cells and equally wide rows of
`td` cells. Without explicit sections, the selected root is one scope.
An explicit selector must match exactly one element before disclosure
expansion, including any hidden matches. Selectors exclude context outside
their boundary. Use one only when its scope is independently known.

| Condition | Behavior |
| --- | --- |
| Hidden or removed cells, rows or content; non-visible or complex fields | Withhold the affected section. Never guess the missing value. |
| Adjacent text nodes with no separating whitespace, multiple links in one field or zero-size field text | Withhold the section. Joining two codes can create a different identifier. This may also reject valid identifiers with inline formatting. |
| Missing labels, late or repeated headings, duplicate headers, spans, explicit header references, extra header rows, footers, multiple tables, nested sections, irregular widths | Withhold the section. Use the regular `tables` command for inspection of spanned layouts. |
| Matching section labels after whitespace collapse and lowercasing | Withhold every matching section. Other labels must still be checked for semantic conflicts. |
| Unassigned text or omissions outside explicit sections | `unbound_context` withholds all records. A shared qualifier could affect any table. |
| More than 64 columns, 4,096 data rows or 1,000,000 field text bytes per section | `record_limit` withholds that section. More than 128 table sections holds the document. |
| No table in scope, excluded root or relaxed class retry | No records. |

If any table is held, both full-document outputs are withheld. Select
`markdown,text` alone for the earlier pair contract. The normal `tables`
command still returns matrices. This mode adds a traversal to read records;
it does not load another page. It does not evaluate general CSS occlusion,
infer unexpressed labels or supply original byte offsets. Missing stylesheets
and content requiring interaction remain risks.

## Offline checks

```sh
blood test extract
blood test app -k 'record tables'
python3 -B tests/smoke/records.py out/bin/blood-browser
python3 -B tests/smoke/paired.py out/bin/blood-browser
```
