import { test } from 'node:test'
import assert from 'node:assert/strict'
import * as T from '../webapp/studio/lib/three.js'
import { Stadium } from '../webapp/studio/stadium.mjs'
import {
  fixture,
  simulate,
  scenarios,
  eligible,
  defaults,
  sample,
  sweep,
  player,
} from '../webapp/studio/engine.mjs'
const params = { ...defaults, target: '9' }

test('Near-side seats and boards never block play, but remain visible from the pitch', () => {
  // Exercise the actual mesh orientations and materials without a WebGL context.
  const stadium = Object.assign(Object.create(Stadium.prototype), { scene: new T.Scene() })
  const original = globalThis.document
  try {
    globalThis.document = { createElement: () => ({ getContext: () => ({ fillRect() {}, strokeRect() {} }) }) }
    stadium.build(fixture(0), {}, {})
  } finally {
    if (original === undefined) delete globalThis.document
    else globalThis.document = original
  }
  stadium.field.updateMatrixWorld()
  for (const axis of ['x', 'z']) {
    const edge = (axis === 'x' ? fixture(0).pitch_length : fixture(0).pitch_width) / 2
    for (const sign of [-1, 1]) {
      for (const height of [0.55, 11]) {
        const inside = new T.Vector3(12, height, 12)
        inside[axis] = sign * (edge - 3)
        const outside = inside.clone()
        outside[axis] = sign * (edge + 25)
        const direction = outside.clone().sub(inside).normalize()
        const outward = new T.Raycaster(inside, direction, 0, 28)
        assert.ok(outward.intersectObject(stadium.field).length > 0)
        const inward = new T.Raycaster(outside, direction.clone().negate(), 0, 28)
        assert.equal(inward.intersectObject(stadium.field).length, 0)
      }
    }
  }
})

test('Each scenario has two complete teams and a legal target', () => {
  for (let i = 0; i < 4; i++) {
    const f = fixture(i)
    assert.equal(new Set(f.players.map((p) => p.id)).size, 22)
    assert.equal(eligible(f).length, 10)
    assert.ok(eligible(f).some((p) => p.id === scenarios[i].pick))
  }
})
test('A pass can be intercepted or completed at the same starting frame', () => {
  const f = fixture(0),
    before = structuredClone(f)
  const a = simulate(f, params)
  const b = simulate(f, { ...params, target: '8' })
  assert.equal(a.result, 'Intercepted')
  assert.equal(b.result, 'Received')
  assert.deepEqual(f, before)
  assert.equal(a.path[0].t, 0)
  assert.equal(sample(a, 99).t, a.duration)
  assert.equal(sample(a, 0.05).ball.x, a.path[2].ball.x)
})
test('Search results are reproducible with the same nuisance samples', () => {
  const f = fixture(0)
  assert.equal(sweep(f, params), 6)
  assert.equal(sweep(f, { ...params, target: '11', pace: 24 }), 32)
  assert.equal(sweep(f, params), 6)
})
test('The interception check applies to both feet and aerial passes', () => {
  const f = fixture(0)
  f.players = [
    { id: '10', team: 'home', x: 0, y: 0 },
    { id: '9', team: 'home', x: 30, y: 0 },
    { id: 'D', team: 'away', x: 13, y: 0 },
  ]
  assert.equal(simulate(f, { ...params, policy: 'hold' }).cut, 'D')
  const chip = simulate(f, { ...params, chip: true, policy: 'hold' })
  assert.equal(chip.result, 'Received')
  assert.ok(Math.max(...chip.path.map((p) => p.ball.z)) > 2)
  assert.ok(chip.path.at(-1).ball.z < 0.12)
  assert.throws(() => simulate(f, { ...params, target: 'D' }))
  assert.throws(() => simulate(f, { ...params, target: '10' }))
})
test('Leading an active runner alters the meeting point', () => {
  const f = fixture(0)
  assert.equal(simulate(f, { ...params, lead: 0 }).end.x, player(f, '9').x)
  assert.ok(simulate(f, params).end.x > player(f, '9').x)
})
test('No NaN, teleportation, out-of-bounds players or inconsistent fast trial', () => {
  for (let i = 0; i < 4; i++) {
    const f = fixture(i)
    for (const p of eligible(f))
      for (const policy of ['cover', 'press', 'hold'])
        for (const chip of [true, false]) {
          const c = { ...params, target: p.id, policy, chip }
          const s = simulate(f, c),
            quick = simulate(f, c, undefined, false)
          assert.equal(quick.path.length, 0)
          assert.equal(quick.result, s.result)
          assert.equal(quick.duration, s.duration)
          for (let j = 1; j < s.path.length; j++) {
            const a = s.path[j - 1],
              b = s.path[j]
            assert.ok(b.t > a.t && b.t <= 6.001 && Number.isFinite(b.ball.z))
            b.positions.forEach((q, k) => {
              assert.ok(Math.abs(q.x) <= 52.5 && Math.abs(q.y) <= 34)
              const r = a.positions[k]
              assert.ok(Math.hypot(q.x - r.x, q.y - r.y) <= 8.5 * (b.t - a.t) + 1e-5)
            })
          }
        }
  }
})

import { beyondLine } from '../webapp/studio/engine.mjs'
test('Open-play line check ignores incomplete defensive tracking and mirrors correctly', () => {
  const f = fixture(0)
  assert.equal(beyondLine(f, '9'), null)
  player(f, '9').x = 45
  assert.equal(beyondLine(f, '9'), 34)
  f.home_attacks = -1
  f.players.forEach((p) => (p.x = -p.x))
  assert.equal(beyondLine(f, '9'), -34)
  f.players.pop()
  assert.equal(beyondLine(f, '9'), null)
})
