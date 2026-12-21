export const $ = (id) => document.getElementById(id)
export const all = (q) => Array.from(document.querySelectorAll(q))
export const local = location.protocol === 'file:' || Boolean(window.TWIN_OFFLINE)
export const art = (i) =>
  window.TWIN_ART?.[i] || '/studio/media/' + (i < 0 ? 'hero' : 'play' + i) + '.webp'
const paths = {
  play: '<path d="M6 4Q6 2 8 3L21 11Q22 12 21 13L8 21Q6 22 6 20Z" stroke="none" fill="currentColor"/>',
  pause: '<path fill="currentColor" d="M6 5h3v14H6zM15 5h3v14h-3z"/>',
  mute: '<path d="M11 4 5.5 9H2v6h3.5l5.5 5zM16 10l5 5m0-5-5 5"/>',
  sound: '<path d="M11 4 5.5 9H2v6h3.5l5.5 5zM15 8q4 4 0 8m3-11q7 7 0 14"/>',
  upload: '<path d="M12 16V3m-5 5 5-5 5 5M4 14v5a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2v-5"/>',
  download: '<path d="M12 3v13m-5-5 5 5 5-5M4 16v3a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2v-3"/>',
  help: '<circle cx="12" cy="12" r="9.5"/><path d="M9.3 9a2.8 2.8 0 1 1 4 2.5c-1 .5-1.3 1.1-1.3 2m0 3h.01"/>',
  menu: '<path d="M3 7h18M3 12h18M3 17h18"/>',
  close: '<path d="m6 6 12 12M6 18 18 6"/>',
  left: '<path d="m15 6-6 6 6 6"/>',
  right: '<path d="m9 6 6 6-6 6"/>',
  down: '<path d="m6 9 6 6 6-6"/>',
  arrow: '<path d="M5 19 19 5M6 5h13v13"/>',
  clock: '<circle cx="12" cy="12" r="9"/><path d="M12 6v6l4 2"/>',
  bookmark: '<path d="M6 21V4q0-1 1-1h10q1 0 1 1v17l-6-4z"/>',
  check: '<path d="m4 12 5 5L20 6"/>',
  reset: '<path d="M3 4v6h6M3 10a9 9 0 1 1 2 8"/>',
  pin: '<path d="m15 3 6 6m-7-5-5 5-4 1 9 9 1-4 5-5M9 15l-6 6"/>',
  film: '<rect x="2" y="4" width="20" height="16" rx="2"/><path d="M6 4v16M18 4v16M2 9h4M2 15h4M18 9h4M18 15h4"/>',
  expand: '<path d="M4 9V4h5m6 0h5v5m0 6v5h-5M9 20H4v-5"/>',
  route:
    '<circle cx="5" cy="18" r="2.5"/><circle cx="19" cy="6" r="2.5"/><path d="M8 18h8a3 3 0 0 0 0-6H8a3 3 0 0 1 0-6h8"/>',
}
export const icon = (s) =>
  '<svg aria-hidden="true" viewBox="0 0 24 24" stroke="currentColor" fill="none" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">' +
  paths[s] +
  '</svg>'
export function button(text, onClick, cls = '') {
  const b = document.createElement('button')
  b.className = cls
  b.textContent = text
  b.onclick = onClick
  return b
}
export function options(id, list, value) {
  $(id).replaceChildren(...list.map(([k, v]) => new Option(v, k)))
  if (value != null) $(id).value = value
}
export const esc = (s) =>
  String(s)
    .replaceAll('&', '&amp;')
    .replaceAll('<', '&lt;')
    .replaceAll('>', '&gt;')
    .replaceAll('"', '&quot;')
export const fill = (el) =>
  el.style.setProperty('--fill', (100 * (el.value - el.min)) / Math.max(1, el.max - el.min) + '%')
let delay
export function toast(s) {
  clearTimeout(delay)
  const el = $('toast')
  el.textContent = s
  el.hidden = false
  delay = setTimeout(() => (el.hidden = true), 3900)
}
export async function api(url, opts = {}) {
  const res = await fetch(url, { cache: 'no-store', ...opts })
  const data = await res.json().catch(() => null)
  if (!res.ok || !data)
    throw Error(
      typeof data?.detail === 'string'
        ? data.detail
        : 'Check the input and local server (' + res.status + ').',
    )
  return data
}
export function ambiance() {
  const reduced = matchMedia('(prefers-reduced-motion: reduce)')
  const c = $('rain'),
    g = c.getContext('2d'),
    hero = document.querySelector('.hero')
  const drops = Array.from({ length: 160 }, () => [Math.random(), Math.random(), 0.3 + Math.random()])
  let last = 0,
    raf,
    visible = true
  function rain(t) {
    if (reduced.matches || !visible || document.hidden) {
      raf = null
      return
    }
    raf = requestAnimationFrame(rain)
    if (t - last < 32) return
    const w = c.width,
      h = c.height
    last = t
    g.clearRect(0, 0, w, h)
    g.strokeStyle = 'rgba(244,245,255,.38)'
    g.beginPath()
    for (const [a, b, z] of drops) {
      const y = (b * h + t * 0.41 * z) % (h + 35),
        x = a * (w + 160) - y * 0.19
      g.moveTo(x, y)
      g.lineTo(x - 2.1 * z, y + 12 * z)
    }
    g.stroke()
  }
  function start() {
    if (!raf) raf = requestAnimationFrame(rain)
  }
  new ResizeObserver(() => {
    c.width = hero.clientWidth
    c.height = hero.clientHeight
  }).observe(hero)
  new IntersectionObserver(([e]) => {
    visible = e.isIntersecting
    start()
  }).observe(hero)
  document.addEventListener('visibilitychange', start)
  reduced.onchange = start
  hero.onpointermove = (e) => {
    if (e.pointerType === 'mouse' && !reduced.matches)
      hero.style.setProperty('--px', (e.clientX / innerWidth - 0.5) * -15 + 'px')
  }
  addEventListener(
    'scroll',
    () => {
      if (!reduced.matches && visible) hero.style.setProperty('--py', Math.min(scrollY * 0.12, 66) + 'px')
    },
    { passive: true },
  )
  // Opt-in, locally synthesized stadium ambience. No remote audio required.
  let ctx
  $('audio').onclick = async () => {
    try {
      if (!ctx) {
        ctx = new AudioContext()
        const b = ctx.createBuffer(1, ctx.sampleRate * 7, ctx.sampleRate),
          a = b.getChannelData(0)
        let n = 0
        for (let i = 0; i < a.length; i++) {
          n = 0.92 * n + 0.08 * (2 * Math.random() - 1)
          a[i] = n * (0.44 + 0.14 * Math.cos((i / ctx.sampleRate) * 1.795))
        }
        const noise = ctx.createBufferSource()
        noise.buffer = b
        noise.loop = true
        for (const hz of [190, 330, 460, 980, 3400]) {
          const filter = ctx.createBiquadFilter()
          filter.type = 'bandpass'
          filter.frequency.value = hz
          filter.Q.value = hz === 3400 ? 1 : 5
          noise.connect(filter).connect(ctx.destination)
        }
        noise.start()
        await ctx.resume()
      } else if (ctx.state === 'running') await ctx.suspend()
      else await ctx.resume()
      const on = ctx.state === 'running'
      $('audio').setAttribute('aria-pressed', on)
      $('audio').setAttribute('aria-label', 'Turn stadium sound ' + (on ? 'off' : 'on'))
      $('audio').innerHTML = icon(on ? 'sound' : 'mute')
    } catch {
      toast('Stadium sound is unavailable in this browser.')
    }
  }
}
