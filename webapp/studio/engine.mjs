// The studio simulation shares one deterministic kernel across replay, comparison
// and parameter sweeps. Coordinates are metres, centred on the halfway line.
export const clamp = (x, a, b) => Math.min(b, Math.max(a, x))
const len = (x, y) => Math.hypot(x, y)
const distance = (a, b) => len(a.x - b.x, a.y - b.y)
export const player = (f, id) => f.players.find((p) => p.id === id)
export const eligible = (f) => {
  const holder = player(f, f.possession_id)
  return holder && ['home', 'away'].includes(holder.team)
    ? f.players.filter((p) => p.team === holder.team && p.id !== holder.id && p.role !== 'referee')
    : []
}
export const scenarios = [
  {
    title: 'Break the press',
    clock: '72:14',
    type: 'Transition',
    desc: 'Two defenders are closing on the ten. Can you slip the ball through before the gap shuts?',
    color: '#ef3127',
    away: '#e8f2fe',
    pick: '9',
    home: [
      [10, 13, -6, 2.4, 1],
      [9, 30, 3, 4.3, 0.9],
      [11, 22, -20, 5, 1.2],
      [7, 18, 17, 3, -1],
      [8, 6, 7, 2, -1],
      [6, 0, -14, 1, 1],
      [3, -8, 21, 2, 0],
      [2, -14, -21, 1, 0],
      [4, -20, 6, 1, 0],
      [5, -21, -8, 1, 0],
      [1, -46, 0, 0, 0],
    ],
    rivals: [
      [1, 49, 1],
      [2, 25, 14, -1, -1],
      [3, 32, -16, -1, 1],
      [4, 34, 7, -1, -1],
      [5, 27, -4, -2, 0],
      [6, 18, 1, -2, -1],
      [8, 11, -10, 1, 2],
      [7, 0, 15],
      [9, -13, 0],
      [10, 1, -3],
      [11, 3, -22],
    ],
  },
  {
    title: 'Split the line',
    clock: '38:06',
    type: 'Through ball',
    desc: 'The striker is on the shoulder of the last defender. Try a first-time ball into space.',
    color: '#ffca27',
    away: '#1355cb',
    pick: '11',
    home: [
      [10, 23, 6, 2, -1],
      [11, 34, -3, 5, -1.4],
      [7, 29, 19, 4, -2],
      [9, 31, 8, 4, 1],
      [8, 20, -14, 3, 2],
      [6, 6, -4, 1, 0],
      [3, 7, 19, 1, 0],
      [2, 3, -21],
      [4, -9, 6],
      [5, -12, -4],
      [1, -43, 1],
    ],
    rivals: [
      [1, 48, 0],
      [2, 35, 17, -1, 0],
      [3, 36, -12, -1, 1],
      [4, 37, 5, 0, 1],
      [5, 32, -1, 1, -1],
      [6, 26, 11, -1, -1],
      [8, 18, 3, 2, 1],
      [7, 13, 18],
      [9, 0, -2],
      [10, 9, -12],
      [11, 16, -22],
    ],
  },
  {
    title: 'Switch the play',
    clock: '61:47',
    type: 'Wide overload',
    desc: 'The blue shirts have drawn everyone to the left. Find the free winger on the other side.',
    color: '#1956e5',
    away: '#fff5de',
    pick: '7',
    chip: true,
    home: [
      [10, 7, 17, 2, -1],
      [9, 27, 3, 4, 1],
      [7, 20, -23, 3.5, 1],
      [11, 18, 25, 3, -1],
      [8, 13, 6, 1, 1],
      [6, -1, 3, 1, 1],
      [3, -6, 19],
      [2, -9, -21],
      [4, -20, 6],
      [5, -13, -7],
      [1, -48, 1],
    ],
    rivals: [
      [1, 49, 2],
      [2, 24, 19, -1, 1],
      [3, 29, -12, 0, 1],
      [4, 29, 7, -1, 2],
      [5, 24, 1, 0, 2],
      [6, 11, 13, -1, 1],
      [8, 9, 21, -1, -1],
      [7, 1, 15],
      [9, -11, 0],
      [10, 13, -4, 2, 1],
      [11, 0, -11],
    ],
  },
  {
    title: 'The cutback',
    clock: '89:52',
    type: 'Final third',
    desc: 'The keeper has covered the near post. Pick out a runner arriving at the edge of the box.',
    color: '#f2f4ff',
    away: '#3165be',
    pick: '8',
    home: [
      [10, 44, -15, 2, 2],
      [9, 43, -3, 4, 0],
      [7, 39, 9, 3, -2],
      [11, 35, -21, 3, 1],
      [8, 31, 0, 4, -1],
      [6, 21, 4, 1, 0],
      [3, 17, 21],
      [2, 16, -15],
      [4, 3, 6],
      [5, 2, -9],
      [1, -43, 1],
    ],
    rivals: [
      [1, 50, -2, 0, -1],
      [2, 42, 7, 1, -1],
      [3, 46, -10, -1, -2],
      [4, 46, 2, 0, -1],
      [5, 42, -6, 1, 0],
      [6, 38, 2, 0, -1],
      [8, 32, -12, 3, 1],
      [7, 30, 17],
      [9, 1, 0],
      [10, 19, -4],
      [11, 24, -22],
    ],
  },
]
export function fixture(i) {
  const s = scenarios[i]
  const squad = (data, team) =>
    data.map(([n, x, y, vx = 0, vy = 0]) => ({
      id: (team === 'home' ? '' : 'D') + n,
      team,
      x,
      y,
      vx,
      vy,
      role: n === 1 ? 'goalkeeper' : 'player',
    }))
  return {
    players: [...squad(s.home, 'home'), ...squad(s.rivals, 'away')],
    possession_id: '10',
    pitch_width: 68,
    pitch_length: 105,
    home_attacks: 1,
    source: 'scripted',
    match_id: s.title,
    frame: 0,
    period: 1,
    fps: 25,
  }
}
function cap(p, max) {
  const v = len(p.vx, p.vy)
  if (v > max) {
    p.vx *= max / v
    p.vy *= max / v
  }
}
function contain(p, f) {
  p.x = clamp(p.x, -f.pitch_length / 2, f.pitch_length / 2)
  p.y = clamp(p.y, -f.pitch_width / 2, f.pitch_width / 2)
  return p
}
export const defaults = { pace: 18, lead: 100, policy: 'cover', chip: false }
const nominal = { reaction: 0.28, speed: 7.1, reach: 0.98, pace: 1, error: 0 }
const step = 1 / 40
function steer(p, x, y, limit, dt) {
  const d = len(x - p.x, y - p.y)
  const scale = Math.min(limit / Math.max(0.001, d), 5)
  const ax = (x - p.x) * scale - p.vx,
    ay = (y - p.y) * scale - p.vy
  const fraction = Math.min(1, (dt * 7) / Math.max(0.001, len(ax, ay)))
  p.vx += ax * fraction
  p.vy += ay * fraction
  cap(p, limit)
}
// Constant drag coefficient approximates turf resistance. The chip is a
// simplified ballistic arc with a specified landing point and gravity.
export function simulate(f, config, params = nominal, record = true) {
  const source = player(f, f.possession_id),
    to = player(f, config.target)
  if (!source || !to || source.id === to.id || to.team !== source.team) throw Error('Select a teammate.')
  const players = f.players.map((p) => ({ ...p, vx: p.vx || 0, vy: p.vy || 0 }))
  players.forEach((p) => cap(p, 8.5))
  const runner = players.find((p) => p.id === to.id)
  const press = players.filter((p) => p.team !== source.team && p.team !== 'unknown')
  const speed = config.pace * params.pace,
    drag = config.chip ? 0 : 0.19
  const time = (d) => (drag ? Math.expm1((drag * d) / speed) / drag : d / speed)
  const along = (t) => (drag ? (Math.log1p(drag * t) * speed) / drag : speed * t)
  let end = { x: to.x, y: to.y }
  for (let i = 0; i < 8; i++) {
    const secs = (Math.min(6, time(distance(source, end))) * config.lead) / 100
    end = contain({ x: to.x + runner.vx * secs, y: to.y + runner.vy * secs }, f)
  }
  const heading = Math.atan2(end.y - source.y, end.x - source.x) + params.error
  const dx = Math.cos(heading),
    dy = Math.sin(heading),
    dist = distance(source, end)
  const duration = time(dist)
  function project(p) {
    return clamp((p.x - source.x) * dx + (p.y - source.y) * dy, 0, dist)
  }
  function lane(p) {
    const t = project(p)
    return len(p.x - source.x - t * dx, p.y - source.y - t * dy)
  }
  const closest = press.slice().sort((a, b) => lane(a) - lane(b))[0]
  const first = press.slice().sort((a, b) => distance(a, source) - distance(b, source))[0]
  const active = new Set(
    press
      .filter((p) => lane(p) < 13)
      .sort((a, b) => lane(a) - lane(b))
      .slice(0, 3),
  )
  let t = 0,
    ball = { x: source.x, y: source.y, z: 0.115 },
    result = 'Loose ball',
    cut = null
  const path = []
  function save() {
    if (record) path.push({ t, ball, positions: players.map(({ x, y, vx, vy }) => ({ x, y, vx, vy })) })
  }
  save()
  const finish = Math.min(6, Math.max(0.015, duration))
  let space = Infinity
  while (t < finish - 1e-9) {
    const dt = Math.min(step, finish - t)
    t += dt
    const travel = Math.min(dist, along(t))
    ball = {
      x: source.x + dx * travel,
      y: source.y + dy * travel,
      z: 0.115 + (config.chip ? Math.max(0, 4.905 * t * (Math.min(3, duration) - t)) : 0),
    }
    for (const p of players) {
      if (p === runner) {
        // Temper acceleration near the rendezvous instead of teleporting on reception.
        const left = Math.max(dt, duration - t + dt)
        steer(p, end.x, end.y, Math.min(8.5, distance(p, end) / left), dt)
      } else if (p.id === source.id) {
        p.vx *= Math.exp(-1.8 * dt)
        p.vy *= Math.exp(-1.8 * dt)
      } else if (t >= params.reaction) {
        if (config.policy === 'press' && p === first) steer(p, source.x, source.y, params.speed, dt)
        else if (config.policy === 'cover' && active.has(p)) {
          const u = config.chip ? dist : clamp(project(p) + 1, travel, dist)
          steer(p, source.x + u * dx, source.y + u * dy, params.speed, dt)
        }
      }
      p.x += p.vx * dt
      p.y += p.vy * dt
      contain(p, f)
    }
    save()
    if (Math.abs(ball.x) > f.pitch_length / 2 + 0.01 || Math.abs(ball.y) > f.pitch_width / 2 + 0.01) {
      result = 'Out of play'
      break
    }
    if (ball.z < 1.95) {
      for (const p of press) {
        const gap = distance(p, ball)
        space = Math.min(space, gap)
        if (gap < params.reach) {
          cut = p.id
          result = 'Intercepted'
          break
        }
      }
    }
    if (cut) break
    if (t >= duration - 0.00001 && distance(runner, ball) <= 1.35) result = 'Received'
  }
  return {
    result,
    cut,
    dist,
    duration: t,
    path,
    end,
    space,
    actors: record ? players.map((p) => p.id) : null,
    nearest: closest?.id,
    clearance: closest ? lane(closest) : null,
    advance: (end.x - source.x) * (source.team === 'home' ? 1 : -1) * f.home_attacks,
    config: { ...config },
  }
}
// Each candidate faces exactly the same samples. A count is a sensitivity test,
// never a frequency learned from match outcomes.
function draws() {
  let seed = 84517
  const rand = () => (seed = (Math.imul(1664525, seed) + 1013904223) >>> 0) / 4294967296
  return Array.from({ length: 32 }, () => ({
    speed: 5.5 + rand() * 2.7,
    reach: 0.72 + rand() * 0.6,
    reaction: 0.14 + rand() * 0.36,
    pace: 0.89 + rand() * 0.22,
    error: (rand() - 0.5) * 0.115,
  }))
}
const trials = draws()
export function sweep(f, c) {
  let count = 0
  for (const test of trials) if (simulate(f, c, test, false).result === 'Received') count++
  return count
}
export function sample(sim, t) {
  const path = sim.path
  if (t <= 0) return path[0]
  if (t >= sim.duration) return path.at(-1)
  const i = Math.min(path.length - 2, Math.floor(t / step)),
    a = path[i],
    b = path[i + 1],
    k = (t - a.t) / (b.t - a.t)
  const mix = (u, v) => u + (v - u) * k
  const xy = (p, q) => ({ x: mix(p.x, q.x), y: mix(p.y, q.y) })
  return {
    t,
    ball: { ...xy(a.ball, b.ball), z: mix(a.ball.z, b.ball.z) },
    positions: a.positions.map((p, j) => {
      const q = b.positions[j]
      return { ...xy(p, q), vx: mix(p.vx, q.vx), vy: mix(p.vy, q.vy) }
    }),
  }
}

// Conservative open-play flag only. The frame stores centres rather than
// playable body parts. Missing opponents make the line unknowable.
export function beyondLine(f, id) {
  const from = player(f, f.possession_id),
    to = player(f, id)
  if (!from || !to) return null
  const dir = f.home_attacks * (from.team === 'home' ? 1 : -1)
  const defenders = f.players.filter(
    (p) => p.team === (from.team === 'home' ? 'away' : 'home') && p.role !== 'referee',
  )
  if (defenders.length !== 11) return null
  const xs = defenders.map((p) => dir * p.x).sort((a, b) => b - a)
  const line = Math.max(0, dir * from.x, xs[1])
  return dir * to.x > line + 0.05 ? dir * line : null
}
