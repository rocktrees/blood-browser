# Single-article Markdown (fork experiment)

This fork adds `--article-only` to the `markdown` command and
`"article_only": true` to `POST /v1/markdown`. Build from this branch.
The upstream installer downloads a release that does not include the flag.

```sh
./install.sh build --prefix "$PWD/out"
out/bin/blood-browser markdown --no-js --article-only \
  --html '<main><h1>Model X</h1><article>Check cold.<form>Other models</form></article><table><tr><th>Code</th><th>Amount</th></tr><tr><td>A</td><td>4.2 L</td></tr></table></main>'
```

For the HTTP service supply the same HTML as the `html` string. Set
`javascript: false` separately to prevent page scripts from running.
This option only controls extraction. It does not restrict network access.

## Selection

Consider the visible content under the requested root, excluding the
existing main-content filter's navigation, sidebars and other boilerplate.
Also exclude `form`, `search`, `button` and the ARIA roles `search`,
`form`, `menu`, `menubar` and `dialog`.

- Select one `main` or `role="main"` with at most one article inside.
  Keep sibling context inside that main: section headings, units, caveats
  and tables can sit outside the article.
- If there is no main, select a single `article` or `role="article"`.
- Missing or competing landmarks produce **empty Markdown**. Treat this
  as a reason to try another extractor. When the intended article is
  already known, use `--selector` to restrict the search.

The normal Markdown writer handles table rows, links and escaping.
`main_only` uses a different selection policy based on prose density.
`article_only` cannot be combined with `main_only` or `prefer_markdown`.
Other output modes reject the flag. All default settings are unchanged.

This deliberately conservative policy can omit useful information inside
forms, miss nonsemantic layouts or discard a valid page with related
articles. A nonempty result alone cannot establish completeness or the
applicability of a quoted fact. Check the source, individual values, units
and dates before replacing another extraction path.

## Offline checks

```sh
blood test extract -k 'article only'
blood test app -k 'article only'
node tests/smoke/article.mjs out/bin/blood-browser
node tests/smoke/smoke.mjs out/bin/blood-browser --js
```

The comparison uses synthetic HTML. It counts exact text, unrelated
dates and Markdown row associations independently. It also checks four
ambiguous or unsupported layouts and an article with a sibling table.
All vehicle labels and measurements in the fixtures are illustrative.
