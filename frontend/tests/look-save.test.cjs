const {test} = require('node:test')
const {equal} = require('node:assert/strict')
const {conflictCopy} = require('../src/utils/lookConflict.ts')
test('conflict copy preserves design without sharing identity',()=>{
  const source={name:'design',id:'old',version:2,publishedPostId:'12',hands:{left:[{size:32}]}}
  const copy=conflictCopy(source,'new')
  equal(copy.version,undefined)
  equal(copy.publishedPostId,undefined)
  equal(copy.hands.left[0].size,32)
  copy.hands.left[0].size=15
  equal(source.hands.left[0].size,32)
})

test('failed writes never report success and offline snapshots survive reload',()=>{
  const {saveLocal}=require('../src/utils/lookConflict.ts')
  equal(saveLocal(()=>false,true),'local_failed')
  let raw
  const local={pendingLookIds:['draft'],savedLooks:[{id:'draft',version:2}]}
  equal(saveLocal(()=>{raw=JSON.stringify(local);return true},false),'offline_pending')
  equal(JSON.parse(raw).savedLooks[0].version,2)
  equal(JSON.parse(raw).pendingLookIds[0],'draft')
})
