const { test } = require('node:test')
const { deepEqual, equal } = require('node:assert/strict')
const { preset, readMagnet, beamStyle, styles } = require('../src/utils/magnet.ts')

test('eight magnetic finishes retain independent geometry after serialization', () => {
  const beams = new Set()
  for (let i = 0; i < styles.length; i++) {
    const m = { ...preset(i), x: 22, y: 67 }
    const restored = readMagnet(JSON.parse(JSON.stringify(m)))
    deepEqual(restored, m)
    equal(beamStyle(restored).left, '22%')
    equal(beamStyle(restored).top, '67%')
    beams.add(JSON.stringify(beamStyle(restored)))
  }
  equal(beams.size, 8)
})

test('legacy and malformed data are safe', () => {
  equal(readMagnet(null), undefined)
  deepEqual(readMagnet({ kind: 9, width: -1, x: Infinity, y: 111, angle: 'abc' }),
    { ...preset(), width: 10, y: 100 })
})
