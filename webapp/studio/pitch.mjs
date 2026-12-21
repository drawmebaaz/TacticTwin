import { beyondLine, clamp, player, sample } from './engine.mjs'
const tau = 2 * Math.PI
export function turf(f) {
  const board = document.createElement('canvas')
  const L = f.pitch_length,
    W = f.pitch_width
  board.width = 2048
  board.height = Math.round((2048 * (W + 12)) / (L + 12))
  const g = board.getContext('2d')
  let seed = 779
  const rand = () => (seed = (seed * 16807) % 2147483647) / 2147483647
  g.save()
  g.translate(board.width / 2, board.height / 2)
  g.scale(board.width / (L + 12), board.height / (W + 12))
  g.fillStyle = '#336c43'
  g.fillRect(-L, -W, L * 2, W * 2)
  for (let i = -2; i <= 18; i++) {
    g.fillStyle = i % 2 ? '#347746' : '#40864d'
    g.fillRect((i / 16 - 0.5) * L, -W / 2 - 1, L / 16 + 0.1, W + 2)
  }
  g.lineWidth = 0.14
  g.strokeStyle = 'rgba(243,255,224,.87)'
  g.fillStyle = g.strokeStyle
  g.strokeRect(-L / 2, -W / 2, L, W)
  g.beginPath()
  g.moveTo(0, -W / 2)
  g.lineTo(0, W / 2)
  g.stroke()
  const arc = (x, y, r, a = 0, b = tau) => {
    g.beginPath()
    g.arc(x, y, r, a, b)
    r < 0.3 ? g.fill() : g.stroke()
  }
  arc(0, 0, 9.15)
  arc(0, 0, 0.2)
  for (let sign of [-1, 1]) {
    g.save()
    g.scale(sign, 1)
    const a = L / 2
    g.strokeRect(a - 16.5, -20.16, 16.5, 40.32)
    g.strokeRect(a - 5.5, -9.16, 5.5, 18.32)
    arc(a - 11, 0, 0.2)
    arc(a - 11, 0, 9.15, 2.216, 4.067)
    arc(a, W / 2, 1, Math.PI, Math.PI * 1.5)
    arc(a, -W / 2, 1, Math.PI / 2, Math.PI)
    g.restore()
  }
  for (let i = 0; i < 15000; i++) {
    g.fillStyle = i % 2 ? '#fff5b607' : '#08151109'
    g.fillRect((rand() - 0.5) * L, (rand() - 0.5) * W, rand() * 0.32, rand() * 0.46)
  }
  g.restore()
  const px = g.getImageData(0, 0, board.width, board.height)
  for (let i = 0; i < px.data.length; i += 4) {
    let n = rand() * 23 - 11
    for (let j = 0; j < 3; j++) px.data[i + j] += n
  }
  g.putImageData(px, 0, 0)
  const light = g.createRadialGradient(
    board.width * 0.65,
    board.height * 0.4,
    50,
    board.width * 0.56,
    board.height * 0.55,
    1360,
  )
  light.addColorStop(0, '#ffe48308')
  light.addColorStop(0.65, '#05141b33')
  light.addColorStop(1, '#00070baa')
  g.fillStyle = light
  g.fillRect(0, 0, board.width, board.height)
  return board
}
export class Pitch {
  constructor(canvas, ink, onSelect, onDrag) {
    this.canvas = canvas
    this.ink = ink
    this.g = ink.getContext('2d')
    this.onSelect = onSelect
    this.onDrag = onDrag
    this.mode = 'broadcast'
    new ResizeObserver(() => this.resize()).observe(ink)
    const pointer = (e) => {
      const box = ink.getBoundingClientRect()
      return [e.clientX - box.left, e.clientY - box.top]
    }
    ink.onpointerdown = (e) => {
      if (!this.sim) return
      const [x, y] = pointer(e)
      const hits = this.hits
        .map((p) => ({ ...p, d: Math.hypot(p.x - x, p.y - y) }))
        .sort((a, b) => a.d - b.d)
      if (hits[0]?.d < 24) {
        this.drag = { id: hits[0].id, from: [x, y] }
        ink.setPointerCapture(e.pointerId)
      }
    }
    ink.onpointermove = (e) => {
      if (!this.drag) return
      const [x, y] = pointer(e)
      if (Math.hypot(x - this.drag.from[0], y - this.drag.from[1]) > 7) {
        this.drag.at = [x, y]
        this.draw(this.t)
      }
    }
    ink.onpointercancel = () => {
      this.drag = null
      this.draw(this.t)
    }
    ink.onpointerup = () => {
      const d = this.drag
      this.drag = null
      if (!d) return
      if (d.at) {
        const pt = this.unproject(...d.at)
        if (pt) this.onDrag(d.id, pt)
      } else this.onSelect(d.id)
      this.draw(this.t)
    }
  }
  async init() {
    if (this.scene || this.loading || this.unavailable) return
    this.loading = true
    try {
      const { Stadium } = await import('./stadium.mjs')
      this.scene = new Stadium(this.canvas)
      if (this.f) this.scene.build(this.f, this.grass, this.kit)
      this.resize()
      this.canvas.addEventListener('webglcontextlost', () => this.fallback())
    } catch (e) {
      console.warn('Tactical view selected', e)
      this.fallback()
    } finally {
      this.loading = false
    }
  }
  fallback() {
    this.scene = null
    this.unavailable = true
    this.mode = 'map'
    this.draw(this.t)
    document.querySelectorAll('[data-cam]').forEach((b) => {
      b.disabled = b.dataset.cam !== 'map'
      b.setAttribute('aria-pressed', !b.disabled)
    })
  }
  set(f, kit, sim, pin) {
    if (!this.grass || this.f?.pitch_length !== f.pitch_length || this.f?.pitch_width !== f.pitch_width)
      this.grass = turf(f)
    if (!this.f || this.kit !== kit || this.f !== f) this.scene?.build(f, this.grass, kit)
    this.f = f
    this.kit = kit
    this.sim = sim
    this.pin = pin
    this.t = 0
    this.resize()
  }
  resize() {
    const w = this.ink.clientWidth,
      h = this.ink.clientHeight
    if (!w || !h) return
    this.w = w
    this.h = h
    const ratio = Math.min(2, devicePixelRatio)
    this.ink.width = w * ratio
    this.ink.height = h * ratio
    this.g.setTransform(ratio, 0, 0, ratio, 0, 0)
    this.scene?.resize(w, h)
    this.draw(this.t)
  }
  draw(t) {
    if (!this.sim || !this.w || !this.ink.clientWidth) return
    this.t = t
    const { f, kit, g, w, h, sim, pin } = this,
      copy = sample(sim, t)
    const ghost = pin && sample(pin, t)
    const src = player(f, f.possession_id)
    const flat = this.mode === 'map' || !this.scene
    const scale = Math.min(w / (f.pitch_length + 5), (h - 62) / (f.pitch_width + 4))
    this.canvas.hidden = flat
    g.clearRect(0, 0, w, h)
    if (flat) {
      g.fillStyle = '#112321'
      g.fillRect(0, 0, w, h)
      const a = (f.pitch_length + 12) * scale,
        b = (f.pitch_width + 12) * scale
      g.drawImage(this.grass, (w - a) / 2, (h - b) / 2 + 13, a, b)
    } else this.scene.draw(f, sim, copy, this.mode, pin)
    const xy = (p, z = 0) =>
      flat ? [w / 2 + p.x * scale, h / 2 + 13 - p.y * scale] : this.scene.project(p, z)
    this.unproject = (x, y) =>
      flat ? { x: (x - w / 2) / scale, y: (h / 2 + 13 - y) / scale } : this.scene.ground(x, y)
    this.hits = []
    function circle(x, y, r, color, fill = true, ry = r) {
      g.beginPath()
      g.ellipse(x, y, r, ry, 0, 0, tau)
      if (fill) {
        g.fillStyle = color
        g.fill()
      } else {
        g.strokeStyle = color
        g.stroke()
      }
    }
    function route(s, color, origin, ballPoint) {
      const path = s.path
      const dest = xy(s.end)
      if (dest[0] === -1e4) return
      let start = xy(origin)
      if (start[0] === -1e4) start = xy({ x: ballPoint.x, y: ballPoint.y }, ballPoint.z)
      if (start[0] === -1e4) return
      g.save()
      g.lineCap = 'round'
      g.strokeStyle = color
      g.lineWidth = 1.9
      g.setLineDash([6, 7])
      g.beginPath()
      g.moveTo(...start)
      if (s.config.chip) {
        for (let i = 1; i < path.length; i++) {
          const p = path[i].ball
          const screen = xy(p, p.z)
          if (screen[0] !== -1e4 && path[i].t >= t) g.lineTo(...screen)
        }
      }
      g.lineTo(...dest)
      g.stroke()
      g.setLineDash([])
      g.translate(...dest)
      g.rotate(Math.atan2(dest[1] - start[1], dest[0] - start[0]))
      g.fillStyle = color
      g.beginPath()
      g.moveTo(0, 0)
      g.lineTo(-11, -5)
      g.lineTo(-9, 0)
      g.lineTo(-11, 5)
      g.fill()
      g.restore()
    }
    if (pin) {
      route(pin, '#ffcf66', ghost.ball, ghost.ball)
      // Distinguish the alternative runner and first interceptor at matching times.
      ;[this.pin.config.target, this.pin.cut].forEach((id) => {
        const k = this.pin.actors.indexOf(id)
        if (k < 0) return
        const q = ghost.positions[k]
        const [x, y] = xy(q)
        const [u, v] = xy(q, 1.7)
        if (x < 0 || x > w || y < 0 || y > h) return
        const here = copy.positions[f.players.findIndex((p) => p.id === id)]
        if (here && Math.hypot(here.x - q.x, here.y - q.y) < 0.65) return
        g.save()
        g.lineWidth = 1.6
        g.setLineDash([3, 3])
        circle(x, y, 9, '#ffcf66', false, flat ? 9 : 5)
        g.fillStyle = '#ffcf66'
        g.font = 'bold 11px Arial'
        g.textAlign = 'center'
        g.fillText('A', u, v - 8)
        g.restore()
      })
    }
    route(sim, '#ffffffca', copy.ball, copy.ball)
    const line = beyondLine(f, sim.config.target)
    if (line !== null) {
      const [x1, y1] = xy({ x: line, y: f.pitch_width / 2 }),
        [x2, y2] = xy({ x: line, y: -f.pitch_width / 2 })
      if (x1 !== -1e4 && x2 !== -1e4) {
        g.lineWidth = 2
        g.strokeStyle = '#ff9557'
        g.beginPath()
        g.moveTo(x1, y1)
        g.lineTo(x2, y2)
        g.stroke()
      }
    }
    const red = src.team === 'home' ? kit.color : kit.away
    f.players.forEach((p, i) => {
      const q = copy.positions[i]
      const [x, y] = xy(q),
        [u, v] = xy(q, 1.8)
      if (x < 0 || y < 0 || x > w || y > h || !Number.isFinite(x + y)) return
      const mate = p.team === src.team,
        chosen = p.id === sim.config.target,
        owner = p.id === src.id
      const col =
        p.team === 'unknown' ? '#161819' : mate ? red : src.team === 'home' ? kit.away : kit.color
      const size = flat ? clamp(w / 95, 5, 11) : clamp(Math.abs(v - y) * 0.5, 8, 30)
      if (chosen || owner || (p.id === sim.cut && t >= sim.duration)) {
        g.lineWidth = 2
        circle(
          x,
          y,
          size + 5,
          owner ? '#fff' : chosen ? '#e7ff74' : '#ffa05f',
          false,
          flat ? size + 5 : size * 0.55,
        )
      }
      if (flat) {
        circle(x, y, size + 1.3, '#08151caa')
        circle(x, y, size, col)
      }
      this.hits.push({ x, y, id: p.id }, { x: u, y: v, id: p.id })
      if ((mate || (p.id === sim.cut && t >= sim.duration)) && (chosen || owner || !flat || w > 570)) {
        const name = p.id.length <= 7 ? p.id : p.id.slice(0, 6) + '…'
        g.font = 'bold ' + (w < 600 ? 10 : 12) + 'px Arial'
        g.textAlign = 'center'
        g.textBaseline = 'middle'
        const tx = u,
          ty = v - (flat ? size + 12 : 13),
          r = g.measureText(name).width / 2 + 6
        const bg = chosen ? '#ebff81' : owner ? '#fff' : '#090d11b0'
        g.fillStyle = bg
        g.beginPath()
        g.roundRect(tx - r, ty - 9, r * 2, 18, 4)
        g.fill()
        g.fillStyle = owner || chosen ? '#0b0e0f' : '#fff'
        g.fillText(name, tx, ty + 0.5)
        this.hits.push({ x: tx, y: ty, id: p.id })
      }
    })
    function trail(s, ball, color, isGhost) {
      const points = s.path.filter((p) => p.t <= t && p.t >= Math.min(t, s.duration) - 0.27)
      if (points.length > 1) {
        g.beginPath()
        points.forEach((p) => {
          const dot = xy(p.ball, p.ball.z)
          if (dot[0] !== -1e4) g.lineTo(...dot)
        })
        g.lineWidth = 3
        g.strokeStyle = color + 'a8'
        g.stroke()
      }
      let [x, y] = xy(ball, ball.z)
      if (flat || isGhost) {
        circle(x, y, 6, '#0b1117ac')
        circle(x, y, 4.6, color)
      }
      if (!flat && !isGhost) {
        g.lineWidth = 1.4
        circle(x, y, 6.8, '#ffffff95', false)
      }
    }
    if (ghost) trail(pin, ghost.ball, '#ffcf66', true)
    trail(sim, copy.ball, '#ffffff', false)
    if (this.drag?.at) {
      g.lineWidth = 2
      circle(...this.drag.at, 14, '#fff', false)
    }
    const v = g.createLinearGradient(0, 0, 0, h)
    v.addColorStop(0, '#03070d70')
    v.addColorStop(0.18, '#00000000')
    v.addColorStop(0.85, '#00000000')
    v.addColorStop(1, '#03070d70')
    g.fillStyle = v
    g.fillRect(0, 0, w, h)
  }
}
