const assert=require('node:assert/strict'),vm=require('node:vm'),fs=require('node:fs')
const ctx=vm.createContext({})
vm.runInContext(fs.readFileSync('src/ui/ledger61.js','utf8'),ctx)
const a={board66:'main',fingerprint57:'A'},b={board66:'display',fingerprint57:'B'}
const g={label:'0603',qty:2,refs:['C2','C1']}
const key=ctx.stockKey89(a,g)
assert.equal(key,ctx.stockKey89(a,{...g,refs:['C1','C2']}))
assert.notEqual(key,ctx.stockKey89(b,g))
for(const diff of [{qty:3},{label:'0805'},{refs:['C1','C3']}])
 assert.notEqual(key,ctx.stockKey89(a,{...g,...diff}))
const cart={material46:{evidence:a},bank66:[b],stock89:{[key]:true}}
ctx.change80(cart,[b,a],'test')
assert.equal(cart.stock89,undefined)
ctx.change80(cart,[a,b],'test')
assert.equal(cart.stock89[key],true)
ctx.supplement80(cart,{evidence:b})
assert.equal(cart.stock89,undefined)
console.log('stock89 OK')
