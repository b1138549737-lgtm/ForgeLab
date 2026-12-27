// npm ci --ignore-scripts, then node build.cjs. No network at runtime.
const fs=require('node:fs')
const path=require('node:path')
const three=fs.readFileSync(path.join(__dirname,'node_modules/three/LICENSE'),'utf8').trim()
require('esbuild').buildSync({
  absWorkingDir:__dirname, entryPoints:['scene.js'], format:'iife', globalName:'ForgeScene66',
  bundle:true,minify:true,target:'chrome110',legalComments:'inline',
  banner:{js:'/*! Three.js r180\n'+three+'\n*/'},
  outfile:'../../src/ui/three66.js'
})
