// Exercise the production autosave queue without WebView2 or a user profile.
'use strict'
const fs = require('node:fs')
const path = require('node:path')
const vm = require('node:vm')
const assert = require('node:assert/strict')
const script = fs.readFileSync(path.join(__dirname, '../../src/ui/project_space.js'), 'utf8')
const next = () => new Promise(resolve => setImmediate(resolve))

function workspace(save) {
  const nodes = new Map([['spaceStatus', {}]])
  const el = (tag, text) => ({
    tag, text, children: [],
    setAttribute(){}, showModal(){this.open = true}, close(){this.open = false},
    remove(){nodes.delete(this.id)}, append(...items){this.children.push(...items)},
    replaceChildren(...items){this.children = items}
  })
  const ctx = {
    window: {}, clearTimeout, setTimeout, el, $: key => nodes.get(key),
    api: {workspace_save: save}, liveId: 1, active: false, switching: false,
    data: {groups: [[]]}, entry: 'first', spaceSnapshot: () => ({notes: [ctx.entry]}),
    document: { body: {append(node){nodes.set(node.id, node)}} }
  }
  vm.runInNewContext(script.slice(0,script.indexOf('function spaceReset')) +
    script.slice(script.indexOf('function spaceChanged'),script.indexOf('function drawSpaceStep')),ctx)
  return ctx
}

async function test() {
  // The first write is still creating the key. All later edits must reuse it.
  let first
  const calls = []
  const w = workspace((id,key,ui) => {
    calls.push([key,ui.notes[0],ui.seq])
    if (!key) return new Promise(resolve => { first = resolve })
    return {key}
  })
  const pending = w.saveSpace()
  await next()
  w.entry = 'second'
  w.spaceChanged()
  w.window.flushSpace101(true)
  assert.ok(w.$('closing101').open)
  assert.equal(w.window.flushResult101,'pending')
  first({key: 'created'})
  await pending
  await next()
  assert.deepEqual(calls, [['','first',1],['created','second',2]])
  assert.equal(w.window.flushResult101,'saved')
  w.entry = 'late change'
  w.spaceChanged()
  assert.equal(w.window.flushResult101,'changed')
  w.window.flushSpace101(true)
  await next()
  assert.equal(calls[2][1],'late change')
  assert.equal(w.window.flushResult101,'saved')
  w.window.releaseClose101()
  assert.equal(w.$('closing101'), undefined)
  // A rejected close must leave the editor usable and never overwrite the winner.
  w.api.workspace_save = async (id,key) => key ? {code:'concurrent',error:'newer version'} : {key:'copy'}
  w.entry = 'conflicting edit'
  w.window.flushSpace101(true)
  await next()
  assert.equal(w.window.flushResult101,'failed')
  assert.equal(w.$('closing101'), undefined)
  const copy = w.$('saveNotice101').children.at(-1)
  assert.equal(copy.text,'另存一份')
  await copy.onclick()
  assert.equal(w.$('saveNotice101'), undefined)
  const ids = []
  w.api.workspace_save = async (id,key) => {ids.push(key);throw Error('disk full')}
  w.entry = 'preserve me'
  w.window.flushSpace101(true)
  await next()
  assert.deepEqual(ids, ['copy'])
  assert.equal(w.window.flushResult101,'failed')
  assert.equal(w.$('closing101'), undefined)
  assert.equal(w.$('saveNotice101').children.at(-1).text,'重试保存')
  // A delayed acknowledgement must not close the editor after cancel/timeout.
  let finish
  w.api.workspace_save = () => new Promise(resolve => {finish = resolve})
  w.window.flushSpace101(true)
  await next()
  w.window.releaseClose101()
  finish({key:'copy'})
  await next()
  assert.notEqual(w.window.flushResult101,'saved')
  // Never apply an old queued save-as-copy or a late error to a new project.
  let unblock
  const ids110=[]
  const s=workspace((id,key,ui)=>{
    ids110.push([id,key,ui])
    return new Promise(resolve=>{unblock=resolve})
  })
  const notes=['original']
  s.spaceSnapshot=()=>({notes})
  const writing=s.saveSpace()
  await next()
  const copyOld=s.saveSpace(true)
  notes[0]='later'
  assert.equal(ids110[0][2].notes[0],'original')
  s.liveId=2;s.data={groups:[[]]}
  unblock({error:'outdated'})
  assert.equal(await writing,false)
  assert.equal(await copyOld,false)
  assert.equal(ids110.length,1)
  assert.equal(s.$('saveNotice101'),undefined)
  // Even without a browser change event a mutation during the write is dirty.
  const edit=s.saveSpace()
  await next()
  notes[0]='during request'
  unblock({key:'only'})
  assert.equal(await edit,true)
  assert.equal(s.$('spaceStatus').textContent,'仍有改动待保存')
  const retry=s.saveSpace()
  await next()
  assert.equal(ids110.at(-1)[1],'only')
  assert.equal(ids110.at(-1)[2].notes[0],'during request')
  unblock({key:'only'})
  await retry
  assert.equal(s.$('spaceStatus').textContent,'已保存到本机')
  console.log('close101: queued edits, conflict copy, I/O failure and late replies passed')
}
test().catch(e=>{console.error(e);process.exitCode=1})
