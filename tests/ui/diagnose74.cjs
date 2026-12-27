const vm=require('node:vm'),fs=require('node:fs'),assert=require('node:assert/strict')
const ctx={}
for(const name of ['meter73','diagnose74'])vm.runInNewContext(fs.readFileSync('src/ui/'+name+'.js','utf8'),ctx)
const s={rail:{kind:'升压',target:12},values:[]}
ctx.restore74(s,'模拟输入=5V，输出=0.18V。')
assert.match(ctx.judge74(s.values,s),/启动/)
assert.match(ctx.judge74([0],s),/上游/)
assert.match(ctx.judge74([5,12],s),/不能据此/)
assert.match(ctx.judge74([-2],s),/暂停/)
s.rail={kind:'降压',target:5}
assert.match(ctx.judge74([12,.18],s),/反馈/)
assert.match(ctx.judge74([12,5],s),/符合/)
assert.equal(ctx.plan74({rails74:[]},'U1'),null)
console.log('diagnose74 OK')
