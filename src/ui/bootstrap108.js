// Load only the fixed local bridge bundle. The classic controller is also
// available if this WebView cannot mount the React shell.
window.addEventListener('pywebviewready',async()=>{
  const scripts=[...document.querySelectorAll('script[type="application/x-forgelab"]')]
  const sources=scripts.map(s=>s.textContent)
  scripts.forEach(s=>s.remove())
  const load=code=>{
    const script=document.createElement('script')
    script.textContent=code
    document.head.append(script)
    script.remove()
  }
  const original=document.body.cloneNode(true)
  try{
    const bundle=await Promise.race([window.pywebview.api.frontend107?.(),
      new Promise(resolve=>setTimeout(resolve,4000))])
    if(bundle?.js){
      load(bundle.js)
      const style=document.createElement('style')
      style.textContent=bundle.chat
      document.head.append(style)
      window.shell108.desktop()
      window.assets108=Promise.resolve(bundle)
    }
  }catch{
    document.body.replaceWith(original)
    window.control108=window.shell108=undefined
  }
  window.assets108??=Promise.resolve(null)
  sources.forEach(load)
  window.dispatchEvent(new Event('fl-dom108'))
  window.dispatchEvent(new Event('fl-start108'))
},{once:true})
