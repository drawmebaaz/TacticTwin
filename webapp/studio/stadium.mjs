import * as T from './lib/three.js'
import { player, clamp } from './engine.mjs'
const V = (x, y, z) => new T.Vector3(x, y, z),
  UP = V(0, 1, 0)
const skin = ['#934f32', '#c17c4e', '#e29b6f', '#713f2b', '#6d3e2b', '#cf8556']
const night = '#0a101e'
function texture(canvas) {
  const map = new T.CanvasTexture(canvas)
  map.colorSpace = T.SRGBColorSpace
  map.anisotropy = 4
  return map
}
function paint(w, h, draw) {
  const c = document.createElement('canvas')
  c.width = w
  c.height = h
  draw(c.getContext('2d'), w, h)
  return texture(c)
}
function crowd() {
  return paint(2048, 256, (g, w, h) => {
    let n = 29
    const r = () => (n = (n * 16807) % 2147483647) / 2147483647
    g.fillStyle = night
    g.fillRect(0, 0, w, h)
    for (let y = 8; y < h - 14; y += 5)
      for (let x = 0; x < w; x += 4) {
        g.fillStyle = ['#af9380', '#d9dce4', '#314465', '#a6241f', '#697691'][Math.floor(r() * 5)]
        g.globalAlpha = 0.1 + r() * 0.72
        g.fillRect(x + r() * 2, y + r() * 2, 3, 3)
      }
    g.globalAlpha = 1
    for (const y of [56, 166, 239]) {
      g.fillStyle = '#070b13'
      g.fillRect(0, y, w, 11)
      g.fillStyle = '#af332e'
      g.fillRect(0, y + 5, w, 2)
    }
    g.fillStyle = '#d3ebff'
    for (let i = 0; i < 60; i++) g.fillRect(r() * w, r() * h, 2, 2)
  })
}
function football() {
  return paint(256, 128, (g, w, h) => {
    g.fillStyle = '#ffffed'
    g.fillRect(0, 0, w, h)
    g.fillStyle = '#132338'
    for (let i = 0; i < 4; i++)
      for (let j = 0; j < 8; j++) {
        g.beginPath()
        for (let k = 0; k < 5; k++)
          g.lineTo(
            j * 32 + (i % 2) * 16 + 10 * Math.cos(1.257 * k),
            i * 32 + 16 + 10 * Math.sin(1.257 * k),
          )
        g.fill()
      }
  })
}
class Bodies {
  constructor(scene) {
    this.matrix = new T.Matrix4()
    this.quat = new T.Quaternion()
    this.c = new T.Color()
    // Group all limbs by shape and instance them in four draws.
    this.sets = [
      new T.CylinderGeometry(0.81, 1, 1, 9),
      new T.SphereGeometry(1, 10, 8),
      new T.CylinderGeometry(1, 0.78, 1, 10),
      new T.SphereGeometry(1, 10, 6),
    ].map((geometry, i) => {
      const m = new T.InstancedMesh(
        geometry,
        i === 3
          ? new T.MeshBasicMaterial({ transparent: true, opacity: 0.32, depthWrite: false })
          : new T.MeshStandardMaterial({ roughness: 0.76 }),
        4200,
      )
      m.frustumCulled = false
      m.instanceMatrix.setUsage(T.DynamicDrawUsage)
      scene.add(m)
      return m
    })
  }
  start() {
    for (const m of this.sets) m.count = 0
  }
  add(type, center, rotation, scale, color) {
    const m = this.sets[type],
      i = m.count++
    this.matrix.compose(center, rotation, scale)
    m.setMatrixAt(i, this.matrix)
    m.setColorAt(i, this.c.set(color))
  }
  tube(a, b, width, color, type = 0) {
    const delta = b.clone().sub(a)
    const height = delta.length()
    this.add(
      type,
      a.clone().lerp(b, 0.5),
      this.quat.setFromUnitVectors(UP, delta.normalize()),
      V(width, height + 0.025, width),
      color,
    )
  }
  end() {
    for (const m of this.sets) {
      m.instanceMatrix.needsUpdate = true
      if (m.instanceColor) m.instanceColor.needsUpdate = true
    }
  }
  runner(p, q, i, kit, time, passer, angle, receiver) {
    const speed = Math.hypot(q.vx, q.vy),
      power = Math.min(speed / 5.5, 1)
    const kick = passer ? Math.max(0, 1 - time * 2.45) : 0
    const bearing = speed > 0.25 ? Math.atan2(-q.vy, q.vx) : p.team === 'home' ? 0 : Math.PI
    const heading = bearing + Math.atan2(Math.sin(angle - bearing), Math.cos(angle - bearing)) * kick
    const c = Math.cos(heading),
      s = Math.sin(heading)
    const pos = (forward, y, side = 0) =>
      V(q.x + c * forward - s * side, y, -q.y + s * forward + c * side)
    const turn = new T.Quaternion().setFromAxisAngle(UP, -heading)
    const blob = (pt, x, y, z, color, type = 1) => this.add(type, pt, turn, V(x, y, z), color)
    const skinColor = skin[(i * 7 + 1) % skin.length],
      gk = p.role === 'goalkeeper'
    const shirt = gk
      ? '#f69322'
      : p.team === 'home'
        ? kit.color
        : p.team === 'away'
          ? kit.away
          : '#1d2022'
    const shorts = gk ? '#1a2231' : p.team === 'home' && shirt !== '#f2f4ff' ? '#f2f0ea' : '#15233b'
    const boots = i % 3 === 1 ? '#fcb03d' : i % 3 === 2 ? '#efefdc' : '#14161b'
    const cycle = time * (7.3 + speed * 1.22) + i * 3.74
    const swing = Math.sin(cycle) * (0.08 + power * 0.59)
    const bob = 0.946 + Math.cos(cycle * 2) * 0.037 * power - 0.055 * kick
    const lean = 0.05 + 0.12 * power - 0.15 * kick
    const hip = pos(0, bob),
      chest = pos(lean, bob + 0.505)
    this.add(3, pos(0, 0.012), turn, V(0.48, 0.009, 0.29), '#08160f')
    this.add(
      3,
      V(q.x - 0.46, 0.013, -q.y + 0.46),
      new T.Quaternion().setFromAxisAngle(UP, 0.78),
      V(0.94, 0.009, 0.17),
      '#0d211c',
    )
    this.tube(hip, chest, 0.218, shirt, 2)
    blob(chest, 0.18, 0.105, 0.248, shirt)
    blob(hip, 0.157, 0.14, 0.188, shorts)
    this.tube(chest, pos(lean + 0.04, bob + 0.68), 0.084, skinColor)
    blob(pos(lean + 0.047, bob + 0.728), 0.116, 0.15, 0.11, skinColor)
    blob(pos(lean + 0.022, bob + 0.814), 0.126, 0.088, 0.114, i % 7 ? '#1e1714' : '#64432b')
    for (const side of [-1, 1]) {
      const stride = side * swing * (1 - kick) + (side === 1 ? 0.47 : -0.09) * kick
      const flex = Math.max(0, Math.cos(cycle) * side) * power * (1 - kick)
      const upper = stride + 0.25 + flex * 0.44
      const knee = pos(0.44 * Math.sin(upper), bob - 0.44 * Math.cos(upper), side * 0.116)
      const low = stride - 0.2 - flex * 0.97 + kick * (side === 1 ? 0.46 : 0)
      const ankle = pos(
        0.44 * Math.sin(upper) + 0.43 * Math.sin(low),
        Math.max(0.085, knee.y - 0.43 * Math.cos(low)),
        side * 0.129,
      )
      const thigh = pos(0, bob, side * 0.096)
      this.tube(thigh, knee, 0.091, skinColor)
      this.tube(thigh, thigh.clone().lerp(knee, 0.67), 0.124, shorts)
      blob(knee, 0.078, 0.075, 0.076, skinColor)
      this.tube(knee, ankle, 0.07, shirt)
      this.tube(knee.clone().lerp(ankle, 0.14), knee.clone().lerp(ankle, 0.22), 0.071, '#e9ede6')
      blob(ankle.clone().add(V(c * 0.062, -0.035, s * 0.062)), 0.142, 0.065, 0.066, boots)
      const arm = -side * swing * 0.31
      const spread = 0.29 + 0.24 * kick + (receiver ? 0.065 : 0)
      const shoulder = pos(lean, bob + 0.48, side * 0.215)
      const elbow = pos(lean + arm - 0.1, bob + 0.194 + 0.15 * kick, side * spread)
      const hand = pos(
        lean + arm * 1.8 + 0.1,
        bob + 0.079 + 0.25 * kick + arm * 0.78,
        side * (spread + 0.05 + 0.17 * kick),
      )
      this.tube(shoulder, elbow, 0.065, skinColor)
      this.tube(shoulder, shoulder.clone().lerp(elbow, 0.64), 0.098, shirt)
      this.tube(elbow, hand, 0.054, skinColor)
      blob(hand, 0.052, 0.064, 0.047, skinColor)
    }
  }
}
export class Stadium {
  constructor(canvas) {
    this.gl = new T.WebGLRenderer({
      canvas,
      antialias: true,
      alpha: false,
      powerPreference: 'high-performance',
    })
    this.gl.setPixelRatio(Math.min(1.6, devicePixelRatio))
    this.scene = new T.Scene()
    this.scene.background = new T.Color(night)
    this.scene.fog = new T.FogExp2(0x142238, 0.006)
    this.cam = new T.PerspectiveCamera(40, 1, 0.08, 310)
    this.scene.add(new T.HemisphereLight(0xe4eeff, 0x99ac8d, 2.1))
    const key = new T.DirectionalLight(0xfff9df, 2.35)
    key.position.set(15, 23, -16)
    this.scene.add(key)
    const fill = new T.DirectionalLight(0xc4deff, 1.3)
    fill.position.set(-9, 10, 13)
    this.scene.add(fill)
    this.bodies = new Bodies(this.scene)
    this.ball = new T.Mesh(
      new T.SphereGeometry(0.158, 18, 14),
      new T.MeshStandardMaterial({ map: football() }),
    )
    this.scene.add(this.ball)
    this.ray = new T.Raycaster()
    this.plane = new T.Plane(UP, 0)
  }
  resize(w, h) {
    this.w = w
    this.h = h
    this.gl.setSize(w, h, false)
    this.cam.aspect = w / h
    this.cam.updateProjectionMatrix()
  }
  build(f, grass, kit) {
    this.kit = kit
    if (this.field && this.grass === grass) return
    this.grass = grass
    if (this.field) {
      this.field.traverse((o) => {
        if (o.geometry) o.geometry.dispose()
        if (o.material) {
          o.material.map?.dispose()
          o.material.dispose()
        }
      })
      this.scene.remove(this.field)
    }
    const group = (this.field = new T.Group())
    this.scene.add(group)
    const L = f.pitch_length,
      W = f.pitch_width
    const mesh = (geom, mat, x, y, z, ry = 0) => {
      const o = new T.Mesh(geom, mat)
      o.position.set(x, y, z)
      o.rotation.y = ry
      group.add(o)
      return o
    }
    const surface = mesh(
      new T.PlaneGeometry(L + 12, W + 12),
      new T.MeshBasicMaterial({ map: texture(grass) }),
      0,
      0,
      0,
    )
    surface.rotation.x = -Math.PI / 2
    const white = new T.MeshBasicMaterial({ color: '#ebeee6' }),
      fans = crowd()
    const net = paint(128, 128, (g, w, h) => {
      g.strokeStyle = '#ffffff85'
      g.lineWidth = 1
      for (let i = 0; i < 128; i += 8) {
        g.strokeRect(i, 0, 8, h)
        g.strokeRect(0, i, w, 8)
      }
    })
    net.wrapS = T.RepeatWrapping
    net.repeat.x = 3
    const twine = new T.MeshBasicMaterial({ map: net, transparent: true, side: T.DoubleSide })
    for (let d of [-1, 1]) {
      const x = (d * L) / 2
      for (const sign of [-1, 1]) {
        mesh(new T.CylinderGeometry(0.072, 0.072, 2.44, 10), white, x, 1.22, sign * 3.66)
        mesh(new T.PlaneGeometry(2.1, 2.44), twine, x + d * 1.05, 1.22, sign * 3.66)
      }
      mesh(new T.CylinderGeometry(0.072, 0.072, 7.42, 10), white, x, 2.44, 0).rotation.x = Math.PI / 2
      mesh(new T.PlaneGeometry(7.32, 2.44), twine, x + d * 2.1, 1.22, 0, Math.PI / 2)
      mesh(new T.PlaneGeometry(2.1, 7.32), twine, x + d * 1.05, 2.44, 0).rotation.x = -Math.PI / 2
      for (const side of [true, false]) {
        const length = (side ? L : W) + 24,
          edge = (side ? W : L) / 2
        // Face the pitch. A camera behind a stand must see through its back
        // to the players, while the opposite stand stays visible.
        const inward = side ? (d > 0 ? Math.PI : 0) : -d * Math.PI / 2
        const wall = (offset, y, height, mat) =>
          mesh(
            new T.PlaneGeometry(length, height),
            mat,
            side ? 0 : d * (edge + offset),
            y,
            side ? d * (edge + offset) : 0,
            inward,
          )
        const stand = wall(11, 11, 26, new T.MeshBasicMaterial({ map: fans }))
        stand.rotateX(-0.46)
        wall(
          3.5,
          0.55,
          1.1,
          new T.MeshBasicMaterial({ color: side ? '#1c2842' : '#a72c25' }),
        )
      }
    }
  }
  project(p, z) {
    const q = V(p.x, z, -p.y).project(this.cam)
    return q.z > 1 ? [-1e4, -1e4] : [((1 + q.x) * this.w) / 2, ((1 - q.y) * this.h) / 2]
  }
  ground(x, y) {
    this.ray.setFromCamera({ x: (2 * x) / this.w - 1, y: 1 - (2 * y) / this.h }, this.cam)
    const point = this.ray.ray.intersectPlane(this.plane, V())
    return point && { x: point.x, y: -point.z }
  }
  draw(f, sim, frame, mode, pin) {
    const p = player(f, f.possession_id),
      ball = frame.ball
    const dir = Math.atan2(p.y - sim.end.y, sim.end.x - p.x)
    if (mode === 'follow') {
      const dx = Math.cos(dir),
        dz = Math.sin(dir)
      this.cam.position.set(ball.x - dx * 10 - dz * 3, 4.5 + ball.z * 0.6, -ball.y - dz * 10 + dx * 3)
      this.cam.lookAt(ball.x + 5 * dx, 0.65 + ball.z * 0.63, -ball.y + 5 * dz)
    } else {
      const pts = [p, sim.end]
      if (pin) pts.push(pin.end, pin.path[0].ball)
      const bounds = (k) => [Math.min(...pts.map((p) => p[k])), Math.max(...pts.map((p) => p[k]))]
      const [a, b] = bounds('x'),
        [c, d] = bounds('y')
      const x = (a + b) / 2,
        z = -(c + d) / 2
      let r = Math.max(34, ((b - a + 10) * 1.67) / this.cam.aspect, (d - c + 9) * 1.25)
      // Fit both branches even on a portrait viewport.
      for (let i = 0; i < 8; i++) {
        const drift = clamp(frame.t / sim.duration, 0, 1)
        this.cam.position.set(x - 6 + 2 * drift, r * 0.68, z + r * 0.73)
        this.cam.lookAt(x, 0.65, z)
        this.cam.updateMatrixWorld()
        if (
          pts.every((pt) => {
            const [u, v] = this.project(pt, 1)
            return u > this.w * 0.085 && u < this.w * 0.915 && v > this.h * 0.19 && v < this.h * 0.88
          })
        )
          break
        r *= 1.16
      }
    }
    this.bodies.start()
    f.players.forEach((pl, i) =>
      this.bodies.runner(
        pl,
        frame.positions[i],
        i,
        this.kit || { color: '#ee3020', away: '#fff' },
        frame.t,
        pl.id === p.id,
        dir,
        pl.id === sim.config.target,
      ),
    )
    this.ball.position.set(ball.x, Math.max(0.16, ball.z), -ball.y)
    this.ball.rotation.set(Math.sin(dir) * frame.t * 22, 0, -Math.cos(dir) * frame.t * 22)
    this.bodies.add(3, V(ball.x, 0.014, -ball.y), new T.Quaternion(), V(0.21, 0.012, 0.16), '#000000')
    this.bodies.end()
    this.gl.render(this.scene, this.cam)
  }
}
