const vm=require('node:vm'),fs=require('node:fs'),assert=require('node:assert/strict')
const source=fs.readFileSync('tools/view66/scene.js','utf8')
const pick=vm.runInNewContext('('+source.slice(source.indexOf('function boardIndex71'),source.indexOf('function coat71'))+')')
const box={x:-100,y:-20,width:200,height:50}
const board=[-25.4,-5.08,0,25.4,7.62,1.6]
assert.equal(pick([board],box),0)
assert.equal(pick([board,board],box),-1)
assert.equal(pick([[0,0,0,5,5,1],board],box),1)
assert.equal(pick([board],{...box,x:-85}),-1)
assert.equal(pick([[...board.slice(0,5),8]],box),-1)
console.log('Board registration OK')
