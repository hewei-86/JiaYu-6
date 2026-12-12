const {test}=require('node:test')
const assert=require('node:assert/strict')
const {serializeDomain,feedback}=require('../src/utils/storageDomains.ts')
test('dragging never serializes studio or unrelated history',()=>{
  let writes=0
  const state={currentLook:{toJSON(){writes++;return 1}},get threads(){throw Error('history')}}
  for(let i=0;i<300;i++) assert.equal(serializeDomain(state,'studio',true),undefined)
  assert.equal(writes,0)
  serializeDomain(state,'studio')
  assert.equal(writes,1)
})
test('recovery messages distinguish failure categories',()=>{
  assert.equal(new Set(Object.values(feedback)).size,6)
  assert.match(feedback.payment,/订单/)
  assert.match(feedback.storage,/空间/)
  assert.match(feedback.image,/重试/)
})
