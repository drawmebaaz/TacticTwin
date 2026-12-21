import { saveClip } from './clip.mjs'
import { scan } from './scan.mjs'
import { $, all, button, options, icon, fill, art, esc, local, api, toast, ambiance } from './common.mjs'
import {
  beyondLine,
  scenarios,
  fixture,
  defaults,
  eligible,
  player,
  simulate,
  sweep,
  clamp,
} from './engine.mjs'
import { Pitch } from './pitch.mjs'
import { videoPanel } from './video.mjs'

all('[data-i]').forEach((i) => (i.outerHTML = icon(i.dataset.i)))
ambiance()
const studio = new Pitch($('field'), $('ink'), choose, move)
const video = videoPanel(openDataset)
let view = '',
  slide = 0,
  filter = 'All scenarios',
  saved = [],
  frame,
  config,
  index = 0,
  original,
  originalConfig,
  title,
  brief,
  kit
let pin = null,
  sim,
  seconds = 0,
  playing = false,
  raf,
  startTime,
  source = null,
  seq = 0,
  loadTimer
try {
  saved = JSON.parse(localStorage.getItem('tt.plays.2') || '[]')
} catch {}
function persist() {
  try {
    localStorage.setItem('tt.plays.2', JSON.stringify(saved))
  } catch {
    toast('Storage unavailable. Export this play before closing the tab.')
  }
}
const slides = [
  [
    'Football intelligence',
    'Rewrite',
    'the game.',
    'Step inside a match, choose a pass and see how the game could have unfolded.',
  ],
  ['Through ball', 'Split', 'the line.', scenarios[1].desc],
  ['Wide overload', 'Switch', 'the play.', scenarios[2].desc],
  ['Final third', 'Find the', 'cutback.', scenarios[3].desc],
]
function changeSlide(delta) {
  slide = (slide + delta + 4) % 4
  const [label, a, b, desc] = slides[slide],
    hero = document.querySelector('.hero')
  $('heroArt').src = art(slide || -1)
  $('heroArt').alt = slide ? scenarios[slide].title : 'Number ten turns under the floodlights in the rain'
  hero.classList.toggle('alt', !!slide)
  $('heroArt').classList.toggle('alt', !!slide)
  $('eyebrow').textContent = label
  $('headline').innerHTML = a + '<br><em>' + b + '</em>'
  $('strap').textContent = desc
  $('slideNo').textContent = '0' + (slide + 1)
  document.querySelector('.line span').style.width = (slide + 1) * 25 + '%'
  if (!matchMedia('(prefers-reduced-motion:reduce)').matches) {
    for (const el of [$('heroArt'), $('headline'), $('strap')])
      el.animate([{ opacity: 0.25 }, { opacity: 1 }], { duration: 380 })
  }
}
$('prev').onclick = () => changeSlide(-1)
$('next').onclick = () => changeSlide(1)
$('enter').onclick = () => start(slide)
$('mobile').onclick = () => {
  const open = $('menu').classList.toggle('visible')
  $('mobile').setAttribute('aria-expanded', open)
  $('mobile').innerHTML = icon(open ? 'close' : 'menu')
}
$('guide').onclick = () => $('instructions').showModal()
$('classic').hidden = local
all('dialog:not(#recording)').forEach((d) => {
  d.querySelector('.close').onclick = () => d.close()
  d.onclick = (e) => {
    if (
      e.target === d &&
      !(
        e.clientX >= d.getBoundingClientRect().left &&
        e.clientX <= d.getBoundingClientRect().right &&
        e.clientY >= d.getBoundingClientRect().top &&
        e.clientY <= d.getBoundingClientRect().bottom
      )
    )
      d.close()
  }
})
$('filter').onclick = () => ($('filters').hidden = !$('filters').hidden)
for (const type of ['All scenarios', ...scenarios.map((s) => s.type)]) {
  $('filters').append(
    button(type, () => {
      filter = type
      $('filter').innerHTML = type + icon('down')
      $('filters').hidden = true
      renderCards()
    }),
  )
}
document.addEventListener('click', (e) => {
  if (!e.target.closest('#filter')) $('filters').hidden = true
  if (!e.target.closest('#mobile') && $('menu').classList.contains('visible')) $('mobile').click()
})
function card(item, key) {
  const tile = document.createElement('article')
  tile.className = 'tile'
  const i = item.index,
    scene = scenarios[i],
    exists = saved.some((s) => s.key === key)
  const label = item.title || scene.title
  const open = button('', () => (item.frame ? resume(item) : start(i)), 'open')
  open.innerHTML =
    '<span class="badge">' +
    icon('clock') +
    (item.frame ? 'Saved' : scene.clock) +
    '</span><div class="caption"><div><span class="tag">' +
    (item.frame ? 'Pass to ' + esc(item.config.target) : scene.type) +
    '</span><h3>' +
    esc(label) +
    '</h3></div>' +
    icon('arrow') +
    '</div>'
  const cover = new Image()
  cover.alt = ''
  cover.src = art(i)
  const mark = button(
    '',
    () => {
      if (exists) {
        saved = saved.filter((s) => s.key !== key)
        toast('Removed from Saved')
      } else {
        saved.unshift({ index: i, key })
        toast('Scenario saved')
      }
      persist()
      renderCards()
    },
    'bookmark',
  )
  mark.innerHTML = icon('bookmark')
  mark.setAttribute('aria-pressed', exists)
  mark.setAttribute('aria-label', (exists ? 'Remove ' : 'Bookmark ') + label)
  tile.append(cover, open, mark)
  return tile
}
function renderCards() {
  $('cards').replaceChildren(
    ...scenarios.flatMap((s, i) =>
      filter === 'All scenarios' || filter === s.type ? [card({ index: i }, 'scene' + i)] : [],
    ),
  )
  $('collection').replaceChildren(...saved.map((item) => card(item, item.key)))
  if (!saved.length)
    $('collection').append(button('Browse scenarios', () => (location.hash = 'home'), 'ghost'))
}
function switcher() {
  $('switcher').showModal()
  $('sources').replaceChildren(
    ...scenarios.map((s, i) => {
      const b = button(s.title, () => start(i))
      const img = new Image()
      img.src = art(i)
      img.alt = ''
      b.prepend(img)
      return b
    }),
  )
  $('datasets').replaceChildren()
  $('importNote').textContent = 'Use centred tracking data, or open an exported TacticTwin play.'
  if (!local)
    api('/api/datasets')
      .then((r) => {
        $('datasets').replaceChildren(
          ...r.datasets.map((s) =>
            button(s.id === 'demo' ? 'Synthetic tracking · 270 frames' : s.title, () =>
              openDataset(s.id),
            ),
          ),
        )
      })
      .catch((e) => ($('importNote').textContent = e.message))
}
$('pickFrame').onclick = $('importOpen').onclick = switcher
function route() {
  let next = location.hash.slice(1)
  if (next === 'content') return
  if (!['home', 'studio', 'analyze', 'saved'].includes(next)) next = 'home'
  pause()
  $('toast').hidden = true
  if (document.body.classList.contains('wide')) $('expand').click()
  view = next
  all('main>section').forEach((el) => (el.hidden = el.id !== next))
  document.body.classList.toggle('front', view === 'home')
  all('nav a').forEach((a) =>
    a.hash === '#' + next ? a.setAttribute('aria-current', 'page') : a.removeAttribute('aria-current'),
  )
  if (next === 'studio') {
    if (!frame) start(0)
    studio.init()
    studio.resize()
  }
  if (next === 'analyze') video.visit()
  else {
    $('footage').pause()
    $('processed').pause()
  }
  document.title =
    'TacticTwin · ' +
    { home: 'Football intelligence', studio: 'Film Room', analyze: 'Analyze', saved: 'Saved plays' }[next]
  scrollTo(0, 0)
}
function start(i) {
  const s = scenarios[i]
  resume({
    index: i,
    title: s.title,
    frame: fixture(i),
    config: { ...defaults, target: s.pick, chip: !!s.chip },
    brief: s.desc,
  })
}
function resume(item, tracking = null) {
  clearTimeout(loadTimer)
  ++seq
  source = tracking
  index = item.index
  title = item.title
  brief = item.brief
  kit = scenarios[index]
  frame = original = item.frame
  config = originalConfig = { ...item.config }
  pin = item.pin
    ? {
        frame: item.pin.frame,
        sim: simulate(item.pin.frame, item.pin.config),
        count: sweep(item.pin.frame, item.pin.config),
      }
    : null
  $('switcher').close()
  if (location.hash !== '#studio') location.hash = 'studio'
  $('tracking').hidden = !source
  const ref = $('refVideo')
  $('reference').hidden = !source?.clip
  if (source?.clip) {
    const align = () => {
      if (source === tracking) ref.currentTime = Math.max(0, frame.frame / frame.fps)
    }
    if (ref.getAttribute('src') !== source.clip) {
      ref.onloadedmetadata = align
      ref.src = source.clip
    } else if (ref.readyState >= 1) align()
    else ref.onloadedmetadata = align
  }
  $('source').textContent = source
    ? 'Tracking · ' + String(frame.source)
    : frame.source === 'scripted'
      ? kit.clock + '  /  ' + kit.type + '  /  Staged'
      : 'Saved tracking frame'
  $('playTitle').textContent = title
  $('brief').textContent = brief
  $('tip').textContent = 'Select a teammate or drag a player to move them. Press Space to play.'
  $('save').innerHTML = icon('bookmark') + 'Save play'
  const mates = eligible(frame)
  options(
    'target',
    mates.map((p) => [p.id, 'No. ' + p.id]),
    config.target,
  )
  refresh()
  if (!tracking) scrollTo(0, 0)
}
function refresh() {
  pause()
  seconds = 0
  $('target').value = config.target
  $('pace').value = config.pace
  $('lead').value = config.lead
  $('policy').value = config.policy
  sliders()
  all('[data-kind]').forEach((b) =>
    b.setAttribute('aria-pressed', (b.dataset.kind === 'chip') === config.chip),
  )
  const shown = eligible(frame).slice(0, 5)
  if (!shown.some((p) => p.id === config.target)) shown[4] = player(frame, config.target)
  $('targets').replaceChildren(
    ...shown.map((p) => {
      const b = button(p.id, () => choose(p.id))
      b.setAttribute('aria-pressed', p.id === config.target)
      return b
    }),
  )
  $('pin').innerHTML = icon('pin') + (pin ? 'Unpin A' : 'Pin A')
  $('pin').classList.toggle('active', !!pin)
  $('save').innerHTML = icon('bookmark') + 'Save play'
  sim = simulate(frame, config)
  playState()
  studio.set(frame, kit, sim, pin?.sim)
  const count = sweep(frame, config)
  $('results').innerHTML = (pin ? stat(pin.sim, pin.count, 'A') : '') + stat(sim, count, pin ? 'B' : '')
  const why = sim.cut
    ? 'Defender ' + sim.cut + ' cuts the pass after ' + sim.duration.toFixed(2) + ' s. '
    : sim.result === 'Received'
      ? 'The runner gets there in ' + sim.duration.toFixed(2) + ' s. '
      : 'The pass misses the runner. '
  const flag = beyondLine(frame, config.target) !== null
  $('explain').textContent =
    (flag ? 'Possible offside at release. Check the starting line. ' : '') +
    why +
    (sim.clearance != null
      ? 'Nearest defender to the original lane is ' + sim.clearance.toFixed(1) + ' m away. '
      : 'No defenders are visible. ') +
    'The 32 trials vary aim, pace and defensive response. Counts describe simulations only.'
  draw()
}
function stat(s, count, which) {
  const entries = [
    [which ? which + ' · Receiver' : 'Receiver', '#' + s.config.target],
    ['Planned pass', s.dist.toFixed(1) + ' m'],
    ['Received', count + ' / 32'],
    ['Replay', s.result],
  ]
  return (
    '<div class="statLine ' +
    (which === 'A' ? 'gold' : '') +
    '">' +
    entries.map(([a, b]) => '<div><span>' + a + '</span><b>' + esc(b) + '</b></div>').join('') +
    '</div>'
  )
}
function sliders() {
  $('paceLabel').textContent = $('pace').value + ' m/s'
  $('leadLabel').textContent = $('lead').value + '%'
  fill($('lead'))
  fill($('pace'))
}
function choose(id) {
  if (!eligible(frame).some((p) => p.id === id)) return toast('Choose a teammate of the ball carrier.')
  config = { ...config, target: id }
  refresh()
}
function move(id, pt) {
  if (seconds > 0.01) {
    toast('Rewind before moving a player.')
    return
  }
  const start = player(original, id)
  if (!start || Math.hypot(pt.x - start.x, pt.y - start.y) > 18) {
    toast('Keep the adjustment within 18 m of the start.')
    return
  }
  const x = clamp(pt.x, -frame.pitch_length / 2, frame.pitch_length / 2),
    y = clamp(pt.y, -frame.pitch_width / 2, frame.pitch_width / 2)
  frame = {
    ...frame,
    players: frame.players.map((p) => (p.id === id ? { ...p, x, y, provenance: 'hypothetical' } : p)),
  }
  if (id === frame.possession_id) frame.ball = [x, y]
  $('tip').textContent = 'Edited starting positions · Reset play restores the original shape.'
  refresh()
}
$('target').onchange = (e) => choose(e.target.value)
$('policy').onchange = (e) => {
  config = { ...config, policy: e.target.value }
  refresh()
}
for (const id of ['pace', 'lead']) {
  $(id).oninput = sliders
  $(id).onchange = (e) => {
    config = { ...config, [id]: Number(e.target.value) }
    refresh()
  }
}
all('[data-kind]').forEach(
  (b) =>
    (b.onclick = () => {
      config = { ...config, chip: b.dataset.kind === 'chip' }
      refresh()
    }),
)
$('pin').onclick = () => {
  pin = pin ? null : { frame, sim, count: sweep(frame, config) }
  if (pin) toast('Pass A pinned in gold. Change a pass to compare.')
  refresh()
}
$('tune').onclick = () => {
  pause()
  scan(frame, config, (c) => {
    if (!pin) pin = { frame, sim, count: sweep(frame, config) }
    config = c
    refresh()
    bringPitch()
  })
}
function bringPitch() {
  if ($('pitch').getBoundingClientRect().top < -30) $('pitch').scrollIntoView({ block: 'start' })
}
$('restore').onclick = () => {
  frame = original
  config = originalConfig
  pin = null
  $('tip').textContent = 'Select a teammate or drag a player to move them. Press Space to play.'
  refresh()
}
all('[data-cam]').forEach(
  (b) =>
    (b.onclick = () => {
      all('[data-cam]').forEach((n) => n.setAttribute('aria-pressed', n === b))
      studio.mode = b.dataset.cam
      draw()
    }),
)
$('expand').onclick = () => {
  const wide = document.body.classList.toggle('wide')
  $('expand').innerHTML = icon(wide ? 'close' : 'expand')
  $('expand').setAttribute('aria-label', wide ? 'Exit expanded pitch' : 'Expand pitch')
  studio.resize()
}
const total = () => Math.max(sim?.duration || 0, pin?.sim.duration || 0)
function draw() {
  if (!sim) return
  studio.draw(seconds)
  $('time').textContent = seconds.toFixed(2) + ' s'
  $('scrub').value = (seconds / total()) * 1000
  fill($('scrub'))
  $('verdict').textContent =
    seconds === 0 && beyondLine(frame, config.target) !== null
      ? 'Check offside position'
      : seconds >= total() - 0.001
        ? (pin ? 'A · ' + pin.sim.result + '   /   B · ' : '') +
          sim.result +
          (sim.cut ? ' · ' + sim.cut : '')
        : ''
}
function playState() {
  $('replay').innerHTML = icon(playing ? 'pause' : 'play')
  $('replay').setAttribute('aria-label', playing ? 'Pause' : 'Play pass')
  $('run').innerHTML =
    icon(playing ? 'pause' : 'play') + (playing ? 'Pause' : seconds >= total() ? 'Replay' : 'Play pass')
}
function pause() {
  cancelAnimationFrame(raf)
  playing = false
  playState()
}
function toggle() {
  if (!sim) return
  bringPitch()
  if (playing) {
    pause()
    return
  }
  if (seconds >= total()) seconds = 0
  playing = true
  playState()
  startTime = performance.now()
  const tick = (now) => {
    seconds = Math.min(
      total(),
      seconds + Math.max(0, Math.min(0.1, (now - startTime) / 1000)) * Number($('speed').value),
    )
    startTime = now
    draw()
    if (seconds >= total()) pause()
    else raf = requestAnimationFrame(tick)
  }
  raf = requestAnimationFrame(tick)
}
$('run').onclick = $('replay').onclick = toggle
$('reset').onclick = () => {
  seconds = 0
  pause()
  draw()
}
$('scrub').oninput = (e) => {
  seconds = (total() * e.target.value) / 1000
  pause()
  draw()
}
document.addEventListener('visibilitychange', () => {
  if (document.hidden) pause()
})
document.onkeydown = (e) => {
  if (document.querySelector('dialog[open]')) return
  if (e.key === 'Escape') {
    if (document.body.classList.contains('wide')) $('expand').click()
    if ($('menu').classList.contains('visible')) $('mobile').click()
    $('filters').hidden = true
  }
  if (view !== 'studio' || e.target.matches('input,select,textarea,button,a')) return
  if (e.code === 'Space') {
    e.preventDefault()
    toggle()
  }
  if (e.code === 'ArrowRight' || e.code === 'ArrowLeft') {
    seconds = clamp(seconds + (e.code === 'ArrowRight' ? 0.05 : -0.05), 0, total())
    pause()
    draw()
  }
}
function record() {
  return {
    version: 2,
    key: 'play' + Date.now(),
    frame,
    config,
    index,
    title,
    brief,
    pin: pin ? { frame: pin.frame, config: pin.sim.config } : null,
  }
}
$('save').onclick = () => {
  saved.unshift(record())
  persist()
  renderCards()
  $('save').innerHTML = icon('check') + 'Saved'
  toast('Saved in this browser.')
}
$('clip').onclick = async () => {
  pause()
  await saveClip(studio, title)
  draw()
}
$('export').onclick = () => {
  const link = document.createElement('a')
  const data = {
    ...record(),
    simulation: {
      outcome: sim.result,
      trials: 32,
      received: sweep(frame, config),
      timeline: sim.path,
      comparison: pin?.sim.path,
      warning: 'Staged model output only',
    },
  }
  link.href = URL.createObjectURL(new Blob([JSON.stringify(data)], { type: 'application/json' }))
  link.download = 'TacticTwin-play.json'
  link.click()
  setTimeout(() => URL.revokeObjectURL(link.href), 1500)
}
function checkFrame(f) {
  if (
    !Array.isArray(f?.players) ||
    !f.players.length ||
    f.players.length > 100 ||
    ![1, -1].includes(f.home_attacks) ||
    ![f.pitch_length, f.pitch_width].every((n) => Number.isFinite(n) && n > 15 && n < 200) ||
    f.pitch_length / f.pitch_width < 0.65 ||
    !f.players.every(
      (p) =>
        typeof p.id === 'string' &&
        p.id.length &&
        p.id.length <= 80 &&
        typeof p.team === 'string' &&
        [p.x, p.y, p.vx ?? 0, p.vy ?? 0].every((n) => Number.isFinite(n) && Math.abs(n) < 1000),
    ) ||
    new Set(f.players.map((p) => p.id)).size !== f.players.length
  )
    throw Error('Use a valid centred tracking frame with unique player IDs.')
  return f
}
function checkPlay(item) {
  checkFrame(item.frame)
  const c = item.config
  if (
    !c ||
    ![c.pace, c.lead].every(Number.isFinite) ||
    c.pace < 12 ||
    c.pace > 28 ||
    c.lead < 0 ||
    c.lead > 160 ||
    !['press', 'hold', 'cover'].includes(c.policy) ||
    typeof c.chip !== 'boolean' ||
    !eligible(item.frame).some((p) => p.id === c.target)
  )
    throw Error('Invalid pass settings.')
}
$('loadPlay').onclick = $('restoreFile').onclick = () => $('playFile').click()
$('playFile').onchange = async (e) => {
  const file = e.target.files[0]
  e.target.value = ''
  if (!file) return
  try {
    if (file.size > 12e6) throw Error('Play files must be under 12 MB.')
    const item = JSON.parse(await file.text())
    if (
      item.version !== 2 ||
      !Number.isInteger(item.index) ||
      !scenarios[item.index] ||
      typeof item.title !== 'string' ||
      typeof item.brief !== 'string'
    )
      throw Error('Choose a TacticTwin 2 play file.')
    checkPlay(item)
    if (item.pin) checkPlay(item.pin)
    resume(item)
  } catch (e) {
    notify(e.message)
  }
}
function notify(msg) {
  if ($('switcher').open) $('importNote').textContent = msg
  else toast(msg)
}
$('import').onclick = () => $('states').click()
$('states').onchange = async (e) => {
  const file = e.target.files[0]
  e.target.value = ''
  if (!file) return
  try {
    if (file.size > 40 * 1024 * 1024) throw Error('Use a JSONL file up to 40 MB.')
    notify('Reading tracking frames…')
    if (local) {
      const rows = (await file.text())
        .split(/\r?\n/)
        .filter((l) => l.trim())
        .slice(0, 3500)
        .map((l) => checkFrame(JSON.parse(l)))
      if (!rows.length) throw Error('No frames found.')
      await openDataset(null, rows)
    } else {
      const form = new FormData()
      form.append('file', file)
      const r = await api('/api/datasets/import', { method: 'POST', body: form })
      await openDataset(r.dataset_id)
    }
  } catch (e) {
    notify(e.message)
  }
}
async function openDataset(id, rows = null) {
  const token = ++seq
  try {
    const base = '/api/datasets/' + encodeURIComponent(id)
    const n = rows ? rows.length : (await api(base + '/meta')).frames
    if (token !== seq) return
    const clip = id?.startsWith('video_')
      ? '/api/jobs/' + encodeURIComponent(id.slice(6)) + '/artifacts/video'
      : null
    const data = { n, base, rows, current: 0, clip }
    await load(data, 0)
    if (source !== data || rows) return
    const { moments } = await api(base + '/moments')
    if (source !== data) return
    $('moments').replaceChildren(
      ...moments.map((m) =>
        button('Frame ' + m.frame + ' · ' + m.nearest_m.toFixed(1) + ' m', () => load(data, m.index)),
      ),
    )
    if (moments.length)
      $('tip').textContent =
        'Jump to a pressure moment above. Distance is from carrier to nearest defender.'
  } catch (e) {
    notify(e.message)
  }
}
async function load(data, i, override) {
  const ticket = ++seq
  try {
    const snap = data.rows
      ? { frame: data.rows[i] }
      : await api(
          data.base +
            '/frame?index=' +
            i +
            (override ? '&carrier_id=' + encodeURIComponent(override) : ''),
        )
    if (ticket !== seq) return
    let f = checkFrame(snap.frame)
    const carriers = f.players.filter(
      (p) =>
        ['home', 'away'].includes(p.team) &&
        p.role !== 'referee' &&
        eligible({ ...f, possession_id: p.id }).length,
    )
    if (!carriers.length)
      throw Error('No pair of teammates in this frame. Check the jersey clusters or try a later frame.')
    const holder = override || carriers.find((p) => p.id === f.possession_id)?.id || carriers[0].id
    const manual = !!override || f.possession_id !== holder
    if (manual)
      f = {
        ...f,
        possession_id: holder,
        ball_observed: false,
        ball: [player(f, holder).x, player(f, holder).y],
      }
    const mates = eligible(f)
    const target = mates.find((p) => p.id === snap.recommendations?.[0]?.receiver_id) || mates[0]
    if (source !== data) $('moments').replaceChildren()
    options(
      'holder',
      carriers.map((p) => [p.id, p.team + ' · ' + p.id]),
      holder,
    )
    data.current = i
    $('frameRange').max = data.n - 1
    $('frameRange').value = i
    fill($('frameRange'))
    $('frameCount').textContent = i + 1 + ' / ' + data.n
    const info = manual
      ? 'Carrier assigned manually. Verify possession before playing.'
      : snap.recommendations?.length
        ? 'Initial target ranked by the geometry heuristic. Verify team labels and possession.'
        : 'Verify the carrier and team labels.'
    resume(
      {
        index: 0,
        title: 'Frame ' + f.frame,
        config: { ...defaults, target: target.id },
        frame: f,
        brief: info,
      },
      data,
    )
  } catch (e) {
    if (ticket !== seq) return
    if (source !== data && i === 0 && data.n > 1) {
      // The first frames of a video may predate team clustering.
      const ids = data.rows
        ? data.rows.map((_, i) => i)
        : Array.from({ length: Math.min(50, data.n) }, (_, i) => i)
      if (!data.rows && data.n > 50)
        ids.push(...(await api(data.base + '/moments')).moments.map((m) => m.index))
      for (const j of ids.slice(1)) {
        const s = data.rows ? data.rows[j] : (await api(data.base + '/frame?index=' + j)).frame
        if (ticket !== seq) return
        if (s.players.some((p) => p.role !== 'referee' && eligible({ ...s, possession_id: p.id }).length))
          return load(data, j)
      }
    }
    if (source === data) {
      $('frameRange').value = data.current
      fill($('frameRange'))
      $('frameCount').textContent = data.current + 1 + ' / ' + data.n
    }
    notify(e.message)
  }
}
$('frameRange').oninput = (e) => {
  clearTimeout(loadTimer)
  ++seq
  fill(e.target)
  const i = Number(e.target.value)
  $('frameCount').textContent = i + 1 + ' / ' + source.n
  loadTimer = setTimeout(() => load(source, i), 100)
}
$('holder').onchange = (e) => load(source, +$('frameRange').value, e.target.value)
renderCards()
window.addEventListener('hashchange', route)
route()
