import { $, button, esc } from './common.mjs'
import { beyondLine, eligible, simulate, sweep, clamp } from './engine.mjs'

// Keep the main thread responsive while exploring a grid of pairwise matched trials.
export async function scan(frame, config, apply) {
  const dialog = $('scan'),
    grid = $('matrix')
  const speeds = [12, 16, 20, 24, 28]
  grid.replaceChildren()
  const heading = document.createElement('div')
  heading.className = 'matrixRow'
  heading.innerHTML = '<b>Player</b>' + speeds.map((n) => '<span>' + n + '</span>').join('')
  grid.append(heading)
  const players = eligible(frame)
  const info = $('scanNote'),
    run = $('suggest')
  run.disabled = true
  run.textContent = 'Finding passes…'
  info.textContent = 'Comparing ' + players.length + ' receivers at five speeds…'
  dialog.showModal()
  let stopped = false
  dialog.addEventListener('close', () => (stopped = true), { once: true })
  let best = null
  for (const p of players) {
    await new Promise((r) => setTimeout(r, 0))
    if (stopped) return
    const flagged = beyondLine(frame, p.id) !== null
    const row = document.createElement('div')
    row.className = 'matrixRow'
    row.innerHTML = '<b>#' + esc(p.id) + (flagged ? ' *' : '') + '</b>'
    for (const pace of speeds) {
      const c = { ...config, target: p.id, pace },
        s = simulate(frame, c),
        n = sweep(frame, c)
      const score = n + clamp(s.advance, -20, 28) * 0.38 + (s.result === 'Received' ? 6 : 0)
      const cell = button(n, () => {
        dialog.close()
        apply(c)
      })
      cell.setAttribute('aria-label', '#' + p.id + ' at ' + pace + ' m/s, ' + n + ' of 32 received')
      cell.title = cell.getAttribute('aria-label')
      cell.style.background = 'rgba(112,225,164,' + (0.04 + (0.84 * n) / 32) + ')'
      if (n > 17) cell.style.color = '#07150c'
      if (!flagged && (!best || score > best.score)) best = { score, n, s, cell, c }
      row.append(cell)
    }
    grid.append(row)
  }
  if (!best) {
    info.textContent = 'All options appear offside. Check team orientation and positions.'
    run.textContent = 'No onside suggestion'
    return
  }
  const { n, s, c, cell } = best
  cell.classList.add('winner')
  info.textContent =
    (players.length * speeds.length * 32).toLocaleString('en-US') +
    ' trials · #' +
    c.target +
    ' received ' +
    n +
    ' of 32 at ' +
    c.pace +
    ' m/s, with ' +
    Math.abs(s.advance).toFixed(1) +
    ' m ' +
    (s.advance >= 0 ? 'forward.' : 'backward.')
  if (players.some((p) => beyondLine(frame, p.id) !== null))
    info.textContent += ' * Possible offside, excluded from the suggestion.'
  run.disabled = false
  run.textContent = 'Compare with #' + c.target + ' at ' + c.pace + ' m/s'
  run.onclick = () => {
    dialog.close()
    apply(c)
  }
}
