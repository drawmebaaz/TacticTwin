// Optional rebuild for the single-file edition. The Python app serves source ES modules.
import { readFileSync as read, writeFileSync } from 'node:fs'
import { buildSync } from 'esbuild'
const src = 'webapp/studio/'
const get = (file) => read(src + file, 'utf8')
const inline = (file) =>
  'data:' +
  (file.endsWith('.woff2') ? 'font/woff2' : 'image/webp') +
  ';base64,' +
  read(src + 'media/' + file).toString('base64')
const images = Object.fromEntries(
  [-1, 0, 1, 2, 3].map((i) => [i, inline(i === -1 ? 'hero.webp' : 'play' + i + '.webp')]),
)
const css = get('studio.css').replace(/\/studio\/media\/([a-z0-9.]+)/gi, (_, name) => inline(name))
const bundle = buildSync({
  entryPoints: [src + 'main.mjs'],
  bundle: true,
  minify: true,
  format: 'iife',
  target: 'es2022',
  write: false,
  legalComments: 'inline',
}).outputFiles[0].text
const licenses = ['media/Anton-OFL.txt', 'media/Manrope-OFL.txt', 'lib/THREE-LICENSE.txt']
  .map(get)
  .join('\n')
const html = get('index.html')
  .replace('<link rel="stylesheet" href="/studio/studio.css">', () => '<style>' + css + '</style>')
  .replace('/studio/media/hero.webp', images[-1])
  .replace(
    '<script type="module" src="/studio/main.mjs"></script>',
    () =>
      '<script>window.TWIN_OFFLINE=true;window.TWIN_ART=' +
      JSON.stringify(images) +
      ';' +
      bundle.replaceAll('</script', '<\\/script') +
      '</script>\n<!-- ' +
      licenses +
      ' -->',
  )
writeFileSync('TacticTwin_Demo.html', html)
