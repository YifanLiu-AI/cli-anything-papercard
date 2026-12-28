import fs from 'node:fs';
import path from 'node:path';
import { createRequire } from 'node:module';
import { execFileSync } from 'node:child_process';
import { fileURLToPath } from 'node:url';
const resources = path.dirname(fileURLToPath(import.meta.url)),
  p = path.resolve(process.argv[2]),
  base = path.resolve(process.argv[3]),
  ui = path.join(resources, 'ui'),
  require = createRequire(path.join(base, 'package.json')),
  esbuild = require('esbuild');
await esbuild.build({
  entryPoints: [path.join(p, 'src/cards.tsx')],
  outfile: path.join(p, 'cards.js'),
  bundle: true,
  minify: true,
  format: 'iife',
  platform: 'browser',
  jsx: 'automatic',
  alias: { '@vendor': ui, cn: path.join(resources, 'cn.ts') },
  nodePaths: [path.join(base, 'node_modules')],
  define: { 'process.env.NODE_ENV': '"production"' },
  logLevel: 'warning',
});
const tw = fs
  .readFileSync(path.join(resources, 'tailwind.css'), 'utf8')
  .replace(
    '@import "tailwindcss" source(none);',
    '@import "' + path.join(base, 'node_modules/tailwindcss') + '" source(none);',
  )
  .replace('../vendor/typeset.css', path.join(ui, 'typeset.css'))
  .replace('../vendor/*.tsx', path.join(ui, '*.tsx'))
  .replace('./*.tsx', path.join(p, 'src/*.tsx'));
fs.writeFileSync(path.join(p, 'src/tailwind.css'), tw);
execFileSync(
  path.join(base, 'node_modules/.bin/tailwindcss'),
  ['-i', path.join(p, 'src/tailwind.css'), '-o', path.join(p, 'styles.css'), '--minify'],
  { cwd: base, stdio: 'inherit' },
);
const css =
  fs.readFileSync(path.join(p, 'styles.css'), 'utf8') +
  '\n' +
  fs.readFileSync(path.join(p, 'src/cards.css'), 'utf8') +
  '\n' +
  fs.readFileSync(path.join(p, 'src/density.css'), 'utf8');
const images = Object.fromEntries(
  JSON.parse(fs.readFileSync(path.join(p, 'src/papers.json'), 'utf8')).map((x) => [
    x.id,
    'data:image/png;base64,' + fs.readFileSync(path.join(p, x.id + '.png')).toString('base64'),
  ]),
);
const figureUrls = Object.fromEntries(
  Object.entries(JSON.parse(fs.readFileSync(path.join(p, 'assets.json'), 'utf8'))).map(([id, a]) => [
    id,
    a.url,
  ]),
);
const js = fs.readFileSync(path.join(p, 'cards.js'), 'utf8').replace(/<\/script/gi, '<\\/script');
const fallback =
  '@layer paper-defaults{:where(:root){color-scheme:light dark;--background:light-dark(#faf9f5,#262624);--foreground:light-dark(#24231f,#eeeae1);--muted:light-dark(#eeece4,#343430);--muted-foreground:light-dark(#68675f,#b9b6aa);--card:light-dark(#fffefa,#30302c);--popover:var(--card);--border:light-dark(#dedbd2,#4a4941);--ring:light-dark(#9e593b,#dda181);--primary:var(--ring);--primary-foreground:light-dark(#fff,#24231f);--secondary:var(--muted);--secondary-foreground:var(--foreground);--accent:var(--muted);--accent-foreground:var(--foreground);--radius:10px}}';
const page = (standalone = false) =>
  '<!doctype html><html lang="zh-CN"' +
  (standalone ? ' data-standalone="true"' : '') +
  '><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>论文精读卡片</title><style>' +
  fallback +
  css +
  '</style></head><body><div id="root"></div><script>window.PAPER_IMAGES=' +
  JSON.stringify(images) +
  ';window.PAPER_FIGURE_URLS=' +
  JSON.stringify(figureUrls) +
  ';window.PAPER_ERRORS=[];window.addEventListener("error",e=>window.PAPER_ERRORS.push(e.message));</script><script>' +
  js +
  '</script></body></html>';
// Unlayered host tokens take precedence over the portable fallback palette.
fs.writeFileSync(path.join(p, 'inline.html'), page());
fs.writeFileSync(path.join(p, '论文卡片.html'), page(true));
console.log('Built self-contained paper cards');
