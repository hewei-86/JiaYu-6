const test = require('node:test')
const assert = require('node:assert/strict')
const fs = require('node:fs')
const ts = require('typescript')
test('bounded history preserves ornament changes and clears stale redo', () => {
  const source = fs.readFileSync(require.resolve('../src/composables/useNailHistory.ts'),'utf8')
  const mod = {}
  new Function('exports','require',ts.transpileModule(source,{compilerOptions:{module:1,target:8}}).outputText)(mod,
    id => id==='vue'?require('vue'):{cloneLook: look => JSON.parse(JSON.stringify(look))})
  const state={currentLook:{items:[{x:20}]}}
  const h=mod.useNailHistory(state,1)
  h.snapshot()
  state.currentLook.items[0].x=80
  h.undo()
  assert.equal(state.currentLook.items[0].x,20)
  h.redo()
  assert.equal(state.currentLook.items[0].x,80)
  h.undo()
  h.snapshot()
  assert.equal(h.canRedo.value,false)
})
