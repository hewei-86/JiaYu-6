import test from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync, readdirSync } from 'node:fs'
import { compileScript, parse } from 'vue/compiler-sfc'
import { createAdminData } from '../src/services/adminData.js'

function setup() {
  const calls = []
  const ctx = {
    request: (path, options) => new Promise((resolve, reject) => calls.push({path,options,resolve,reject})),
    pages:{users:{limit:20,page:1,total:0,busy:false}},
    userSearch:{value:''},userQuery:{value:''},lists:{users:{value:[]}},
    actionError:{value:''},loginError:{value:''},getToken:()=> 'local',
    logout:()=>{ctx.expired=true}
  }
  return {ctx,calls,...createAdminData(ctx)}
}

test('stale pages cannot overwrite the latest list or clear busy early',async()=>{
  const {ctx,calls,loadPage}=setup()
  const first=loadPage('users',1), second=loadPage('users',2)
  calls[0].resolve({total:40, users:['old']})
  await first
  assert.equal(ctx.pages.users.busy,true)
  calls[1].resolve({total:40, users:['new']})
  await second
  assert.deepEqual(ctx.lists.users.value,['new'])
  assert.equal(ctx.pages.users.page,2)
  assert.equal(ctx.pages.users.busy,false)
})

test('phone search uses body and expired session resets',async()=>{
  const {ctx,calls,goToPage}=setup()
  ctx.userQuery.value='13800000000'
  const pending=goToPage('users',1)
  assert.equal(calls[0].path,'/admin/users/phone-lookup')
  assert.equal(calls[0].options.body.phone,ctx.userQuery.value)
  calls[0].reject({status:401})
  await pending
  assert.equal(ctx.expired,true)
  assert.equal(ctx.pages.users.busy,false)
})

test('extracted pages resolve every template binding',()=>{
  for(const name of ['App.vue',...readdirSync('src/pages').map(x=>'pages/'+x)]){
    const {descriptor}=parse(readFileSync('src/'+name,'utf8'))
    const compiled=compileScript(descriptor,{id:name,inlineTemplate:true})
    assert.doesNotMatch(compiled.content,/_ctx\.\w+/)
  }
})
