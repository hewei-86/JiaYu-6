const { test } = require('node:test')
const { equal } = require('node:assert/strict')
const { getSalonDialNumber, shouldRefreshNearby } = require('../src/utils/nearbyLocation.ts')

const lastSearch = { lng: 116.39, lat: 39.90, requestedAt: 1_000 }
const farEnough = { lng: 116.39, lat: 39.904 }
const stillNearby = { lng: 116.39, lat: 39.901 }

test('the first fix can immediately query nearby shops', () => {
  equal(shouldRefreshNearby(null, lastSearch, 1_000), true)
})

test('automatic refresh requires both movement and a 30-second interval', () => {
  equal(shouldRefreshNearby(lastSearch, farEnough, 30_999), false)
  equal(shouldRefreshNearby(lastSearch, stillNearby, 61_000), false)
  equal(shouldRefreshNearby(lastSearch, farEnough, 31_000), true)
})

test('salon phones keep their area code and reject ambiguous directory entries', () => {
  equal(getSalonDialNumber('021-6258 0088'), '02162580088')
  equal(getSalonDialNumber('+86 (21) 6258 0088'), '+862162580088')
  equal(getSalonDialNumber('021-62580088 / 13800138000'), null)
  equal(getSalonDialNumber('暂无电话'), null)
  equal(getSalonDialNumber(null), null)
})
