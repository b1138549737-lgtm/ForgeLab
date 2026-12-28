const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict')
const code=fs.readFileSync('src/ui/walk88.js','utf8')
const ctx={}
vm.runInNewContext(code.slice(code.indexOf('function firmware95'),code.indexOf('async function save95')),ctx)
const run=ctx.firmware95
const files=['lib/examples/main.cpp','.pio/a.bin','bootloader.bin','partition.bin','a/platformio.ini','a/src/main.cpp'].map(name=>({name,package:'A.zip'}))
const r=run(files)
assert.equal(r.images.length,0)
assert.equal(r.entries.length,1)
assert.equal(r.paired.name,'a/src/main.cpp')
assert.equal(run([...files,'b/platformio.ini']).cfg,null)
assert.equal(run(files,['platformio.ini · 256 字节']).configs.length,2)
files.at(-1).package='B.zip'
assert.ok(!run(files).paired)
console.log('Firmware entry and package isolation OK')
