// Run locally: node tests/smoke/article.mjs out/bin/blood-browser
// No external pages or network requests. All specifications are invented.
import assert from 'node:assert/strict';
import { execFileSync } from 'node:child_process';
import { resolve } from 'node:path';

const binary = resolve(process.argv[2] ?? 'out/bin/blood-browser');
const modes = [
  ['text'],
  ['markdown'],
  ['markdown', '--main-only'],
  ['markdown', '--article-only'],
];
const noise = [
  '', '<nav>DATE</nav>', '<aside>DATE</aside>', '<footer>DATE</footer>',
  '<script>DATE</script>', '<template>DATE</template>', '<p hidden>DATE</p>',
  '<p style="display:none">DATE</p>', '<form>DATE</form>', '<select><option>DATE</option></select>',
];
const table = `<table><thead><tr><th>Type</th><th>Capacity</th></tr></thead>
  <tbody><tr><td>A</td><td>4.2 L</td></tr><tr><td>B</td><td>4.8 L</td></tr></tbody></table>`;
const quote = 'Only below 75 °C — měření P0126.';
const decoy = '2018 Example P0300';
function read(mode, html) {
  return execFileSync(binary, [...mode, '--html', html, '--no-js'], {encoding: 'utf8', timeout: 10000});
}
for (const mode of modes) {
  let exact = 0, clean = 0, rows = 0;
  for (const sample of noise) {
    const html = `<main><h1>2020 Example</h1><p>${quote}</p>
      ${'<p>Sample prose for measurement only.</p>'.repeat(27)}
      ${sample.replace('DATE', decoy)}${table}</main>`;
    const out = read(mode, html);
    if (out.includes(quote) && out.includes('2020 Example')) exact++;
    if (!out.includes('P0300')) clean++;
    if (out.includes('| A | 4.2 L |') && out.includes('| B | 4.8 L |')) rows++;
  }
  console.log(mode.join(' '), {pages: noise.length, exact, clean, rows});
  if (mode.includes('--article-only')) {
    assert.deepEqual([exact, clean, rows], [10, 10, 10]);
  }
}

const mode = modes.at(-1);
for (const html of [
  '<div>No declared region</div>',
  '<main>First</main><main>Second</main>',
  '<main><article>A</article><article>B</article></main>',
  '<form><article>Form only</article></form>',
]) {
  assert.equal(read(mode, html).trim(), '');
}
const siblings = `<main><h1>2020 Example</h1><article><p>${quote}</p>
  <a href="https://example.org/notice">Notice</a></article>${table}</main>`;
const md = read(mode, siblings);
for (const text of [quote, '2020 Example', '[Notice](https://example.org/notice)', '| B | 4.8 L |']) {
  assert.ok(md.includes(text), text);
}
console.log('4 abstentions and sibling context passed');
