const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict')
const api=vm.createContext({})
vm.runInContext(fs.readFileSync('src/ui/ledger61.js','utf8'),api)
const a={board66:'pcb_main',fingerprint57:'v1'}
const b={board66:'pcb_disp',fingerprint57:'v1'}
const cart={material46:{evidence:a},bank66:[b],plan83:{step:3}}
const key=api.branches84(cart)[0].key
assert.ok(api.record84(cart,key,'已焊接',true))
assert.ok(api.record84(cart,key,'note','private memo'))
assert.equal(cart.plan83,undefined)
assert.ok(!JSON.stringify(api.materials84(cart)).includes('private memo'))
api.change80(cart,[b,a],'example')
const restored=api.branches84(JSON.parse(JSON.stringify(cart)))
assert.equal(restored[0].done.length,0)
assert.equal(restored[1].note,'private memo')
assert.equal(restored[1].done[0],'已焊接')
a.fingerprint57='v2'
assert.equal(api.branches84(cart)[1].done.length,0)
assert.equal(api.record84(cart,key,'已焊接',false),false)
console.log('Board memory isolation OK')
