const test = require('node:test')
const assert = require('node:assert/strict')
test('compiled designs match shared catalog', () => {
  const {COLORS, FINISH_ORDER} = require('../src/data/catalog.ts')
  assert.deepEqual(COLORS,require('../../design-catalog/colors.json').items)
  assert.deepEqual(FINISH_ORDER,require('../../design-catalog/finishes.json').order)
  assert.deepEqual(require('../src/data/ornaments.ts').ORNAMENTS,require('../../design-catalog/ornaments.json').names)
})
