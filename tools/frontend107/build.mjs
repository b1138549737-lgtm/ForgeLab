import { build } from 'esbuild'
import { readFileSync, writeFileSync, readdirSync } from 'node:fs'
const result = await build({ entryPoints:['main.tsx'], bundle:true, minify:true,
  jsx:'automatic', target:'chrome110', metafile:true, legalComments:'inline',
  outfile:'../../src/ui/frontend107.js' })
const read = path => readFileSync(path,'utf8')
const dirs = new Set(['node_modules/tailwindcss'])
for (const file of Object.keys(result.metafile.inputs)) {
  const match = file.match(/^node_modules\/(?:@[^/]+\/)?[^/]+/)
  if(match) dirs.add(match[0])
}
let text = read('LICENSE.shadcn')
for (const dir of [...dirs].sort()) {
  const license = readdirSync(dir).find(f=>/^license(\.\w+)?$/i.test(f))
  if(!license) throw Error(dir)
  const pkg = JSON.parse(read(dir+'/package.json'))
  text += '\n\n'+pkg.name+' '+pkg.version+'\n'+read(dir+'/'+license)
}
writeFileSync('../../src/ui/frontend107.NOTICE', text.replace(/\r/g,'').replace(/[ \t]+$/gm,'').trimEnd()+'\n')
