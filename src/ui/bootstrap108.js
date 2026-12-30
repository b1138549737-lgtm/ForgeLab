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
  // Save references only. Restore the exact original controls on startup failure.
  const original=[...document.querySelectorAll('body > :is(main,header,dialog)')].map(
    root=>[root,Array.from(root.childNodes)])
  let style
  try{
    const bundle=await Promise.race([window.pywebview.api.frontend107?.(),
      new Promise(resolve=>setTimeout(resolve,4000))])
    if(bundle?.js){
      load(bundle.js)
      style=document.createElement('style')
      style.textContent=bundle.chat
      document.head.append(style)
      window.shell108.desktop()
      window.assets108=Promise.resolve(bundle)
    }
  }catch{
    style?.remove()
    for(const [root,children] of original)root.replaceChildren(...children)
    document.body.classList.remove('shell108')
    for(const key of ['shell108','commands110','assistant110','checklist110','supply110','space110','maps110',
      'lamp110','frames110','views107','walk110','pcb110','stages110','home108','guide108'])delete window[key]
  }
  window.assets108??=Promise.resolve(null)
  sources.forEach(load)
  window.dispatchEvent(new Event('fl-dom108'))
  window.dispatchEvent(new Event('fl-start108'))
},{once:true})
