const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict')
const api=vm.createContext({})
vm.runInContext(fs.readFileSync('src/ui/ledger61.js','utf8'),api)
const main={board66:'main',fingerprint57:'a'},disp={board66:'disp',fingerprint57:'b'}
const cart={material46:{evidence:main},bank66:[disp],
 agent82:{board:'main',ref:'FPC1',fp:'a',extra:0,project:0}}
assert.equal(api.memory82(cart).ref,'FPC1')
api.change80(cart,[disp,main],'url')
assert.equal(api.memory82(cart),null)
api.change80(cart,[main,disp],'url')
assert.equal(api.memory82(JSON.parse(JSON.stringify(cart))).ref,'FPC1')
api.supplement80(cart,{evidence:main,note:'updated'})
assert.equal(api.memory82(cart),null)
console.log('Agent scoped focus OK')
