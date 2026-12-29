const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict')
const js=fs.readFileSync('src/ui/walk88.js','utf8'), ctx={}
vm.runInNewContext(js.slice(js.indexOf('function firmware95'),js.indexOf('function flash88')),ctx)
function route(files,chip='',routes97=[],url=''){
 return ctx.route97(ctx.firmware95(files),{esp:true,url,routes97,ev:{groups61:[{label:chip}]}})
}
const uf={name:'keys.uf2',chip:'RP2040',status:'UF2 块标记一致'}
assert.match(route([uf],'RP2040')[0],/下载盘/)
assert.match(route([uf],'RP2350')[0],/不一致/)
assert.match(route([{...uf,chip:''}],'RP2040')[0],/板型/)
assert.match(route([{...uf,status:'格式异常'}],'RP2040')[0],/重新获取/)
assert.match(route([uf,uf])[0],/先选/)
assert.match(route([],'',['skip'])[0],/无需/)
assert.equal(route([],'STM32',['skip']),null)
assert.match(route([],'',['web'])[0],/网页/)
assert.match(route(['game.bin'],'CH32V003',['probe','WCHLINKE'])[0],/WCH-LinkE/)
assert.equal(route(['platformio.ini'],'ESP32-C3'),null)
assert.equal(route(['a.bin'],'ESP32-S3')[2],'esp')
assert.equal(route(['a.bin'],'ESP32-C3',[],'https://oshwhub.com/kakaka/3Plus'),null)
assert.match(route([{name:'a.bin',chip:'ESP32-C3'}],'ESP32-S3')[0],/不一致/)
const model={esp:true,url:'',ev:{groups61:[{label:'ESP32-C3'}]}}
const image=ctx.firmware95(['unknown.bin'])
for(const level of ['review','unknown','conflict']){
 assert.equal(ctx.route97(image,{...model,fit101:{level}}),null)
}
assert.equal(ctx.route97(image,{...model,fit101:{level:'match'}})[2],'esp')
console.log('17 route checks passed')
