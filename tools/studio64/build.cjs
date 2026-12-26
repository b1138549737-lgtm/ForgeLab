// npm ci --ignore-scripts, then node build.cjs. No external CDN at runtime.
const fs=require('node:fs'), path=require('node:path'),es=require('esbuild')
const dest=path.resolve(process.cwd(),'../../src/ui')
const components=['button','badge','tooltip','progress-bar','switch','spinner']
const src=components.map(k=>`import '@awesome.me/webawesome/dist/components/${k}/${k}.js'`).join('\n')
for(const [ext,contents] of [['js',src],['css',"@import '@awesome.me/webawesome/dist/styles/themes/default.css';"]]){
 es.buildSync({stdin:{contents,resolveDir:process.cwd(),loader:ext},bundle:true,minify:true,legalComments:'inline',target:'chrome112',outfile:path.join(dest,'components64.'+ext)})
}
const licenses=[]
for(const dir of Object.keys(require('./package-lock.json').packages)){
 if(!dir||dir.includes('esbuild')||!fs.existsSync(dir))continue
 const f=fs.readdirSync(dir).find(x=>/^license($|\.)/i.test(x))
 if(f)licenses.push(dir+'\n'+fs.readFileSync(path.join(dir,f),'utf8').trim())
}
fs.writeFileSync(path.join(dest,'components64.NOTICE'),licenses.join('\n\n').replace(/[ \t]+$/gm,'').replace(/\r/g,'')+'\n')
