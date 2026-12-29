// Pure decisions shared by the guide and the desktop bridge. No raw paths,
// network calls, board edits or automatic completion of a physical task.
function programFiles101(data,cart){
 const page=data.firmware?.entries||[],local=cart.files84
 // A manual import explicitly picks a candidate for this board. Never attach
 // a public build action to a local entry that happens to share its filename.
 if(!local?.programs101?.length)return page
 const pack=local.linkedPackage101
 if(local.known95&&pack){
   const exact=page.filter(x=>x.package===pack)
   if(exact.length)return exact
 }
 return local.programs101
}
function target101(text,config=false){
 const s=String(text||'').toUpperCase().replace(/[_ -]/g,'')
 const esp=s.match(/ESP32(C[2356]|S[23]|H2|P4)(?!\d)/)
 if(esp)return 'ESP32-'+esp[1]
 if(config&&/^LOLIN(C3|S3)(MINI|PICO|PRO)$/.test(s))return 'ESP32-'+s.slice(5,7)
 if(config&&/^(PICO|PICOW|RPIPICO)$/.test(s))return 'RP2040'
 return s.match(/RP(?:2040|2350)|CH32[A-Z]\d{3}|(?:STM|AT)32[A-Z]\d{3}/)?.[0]||''
}
function bootFile102(name){
 return /bootloader[^/\\]*\.bin$/i.test(String(name))
}
function firmwareFit101(ev,files){
 const unique=xs=>[...new Set(xs.filter(Boolean))]
 const hardware=unique((ev?.groups61||[]).filter(g=>g.valid&&!g.hold101).map(g=>target101(g.model101??g.label)))
 const entries=files.filter(x=>x?.name&&!/(?:^|\/)(?:\.pio|libdeps|examples?|demos?|tests?|node_modules|third_party|libraries|__MACOSX)\//i.test(x.name.replaceAll('\\','/')))
 const images=entries.filter(x=>/\.(?:bin|hex|uf2)$/i.test(x.name)&&!/bootloader|partition|ota_data|boot_app|littlefs|spiffs|配套分区/i.test(x.name+' '+x.status))
 const configs=entries.filter(x=>/(^|[\\/])platformio\.ini$/i.test(x.name))
 const usable=images.filter(x=>!/异常|空文件|不能单独/.test(x.status||''))
 const binaries=unique(usable.map(x=>target101(x.chip)))
 const loaders=entries.filter(x=>bootFile102(x.name))
 const boot=unique(loaders.map(x=>target101(x.chip)))
 const environments=configs.flatMap(x=>x.targets101||[]).map(s=>target101(s,true))
 const configured=unique(environments)
 const targets=unique([...binaries,...configured])
 const result=(level,message)=>({level,message,hardware,targets})
 const separate=(a,b)=>a.length&&b.length&&!a.some(x=>b.includes(x))
 const conflict=ev?.groups61?.find(g=>g.conflict102)
 if(conflict)return result('conflict',conflict.conflict102)
 if(images.length&&!usable.length)
   return result('conflict','候选程序的格式检查均未通过，请重新获取配套文件。')
 if(!images.length&&!configs.length){
   if(entries.some(x=>/\.(bin|hex|uf2)$/i.test(x.name)))
     return result('conflict','仅找到引导或分区文件，缺少主程序。请补充完整的对应版本。')
   return result('unknown','')
 }
 // Reject a set of entirely incompatible files before considering ambiguity.
 const binaryKnown=usable.length&&usable.every(x=>target101(x.chip))
 const configKnown=configs.length&&configs.every(x=>x.targets101?.length&&!x.partialTarget101)&&environments.every(Boolean)
 if(binaryKnown&&separate(binaries,boot))
   return result('conflict','应用与引导程序的芯片不一致。应用指向 '+binaries.join('、')+'，引导程序指向 '+boot.join('、')+'。请重新核对整包。')
 if(binaryKnown&&separate(hardware,binaries))
   return result('conflict','文件头指向 '+binaries.join('、')+'，当前板物料为 '+hardware.join('、')+'。请换回配套的板或程序。')
 if(configKnown&&separate(hardware,configured))
   return result('conflict','工程配置指向 '+configured.join('、')+'，当前板物料为 '+hardware.join('、')+'。请核对工程版本。')
 if(binaryKnown&&configKnown&&separate(binaries,configured))
   return result('conflict','文件头与工程配置的主控不一致。请分别核对来源与板件版本。')
 if(images.length>1||configs.length>1||hardware.length>1||targets.length>1||loaders.length>1)
   return result('review','存在多份程序、环境或主控，先按板名、版本和功能确定一组。')
 if(!hardware.length||!targets.length)return result('unknown','没有足够信息确认程序目标，请按作者说明核对芯片与版本。')
 if(images.length&&!binaryKnown||configs.length&&!configKnown||loaders.length&&!boot.length)
   return result('review','有程序或编译目标未识别。请核对实际使用的文件、环境和主控型号。')
 const hint=(images.length?'文件头':'工程配置')+'指向 '+targets[0]+'，当前板物料为 '+hardware[0]+'。'
 return result('match',hint+'只核对了芯片系列，仍需确认板件版本、分区和作者说明。')
}
function boardReady101(e){
 if(!key80(e)||!e.view59?.border||!e.links57?.length)return false
 return e.links57.some(p=>e.view59.pads?.[p.ref]?.length)
}
function acceptance101(checks,total){
 const states=Array.from({length:total},(_,i)=>checks?.[i])
 if(states.some(x=>x==='异常'))return '存在异常，请先排查并复测。'
 if(!total||states.some(x=>!['正常','不适用'].includes(x)))return '请记录各项实测结果，未测试时保留此步。'
 if(!states.includes('正常'))return '至少需要一项正常的实测结果。'
 return ''
}
function programResult102(result,note){
 const text=String(note||'').trim()
 if(result==='failed')return '写入失败，请保留报错并排查后再确认。'
 if(result!=='written'&&result!=='notNeeded')return '请先选择实际烧录结果。还没操作可以先预习。'
 if(!text)return result==='written'?'请记录实际使用的固件版本与运行现象。':'请记录作者说明或电路依据。'
 if(/(?:未|没(?:有)?|无法|尚未|没有成功)(?:完成|成功)?(?:写入|烧录|刷入)|(?:烧录|写入|刷入|校验).{0,8}(?:失败|报错|超时)|^(?:失败|待处理|待核)$/.test(text))
   return '记录中还有未完成或失败的操作，请核对实际结果。'
 if(result==='written'&&/无[需须]|不用烧录|不需要烧录/.test(text))return '记录与写入结果不一致，请核对是否需要烧录。'
 return ''
}
function reviewBlock101(cart,data,step){
 const ev=cart.material46?.evidence
 if([3,4].includes(step)){
   const mismatch=ev?.groups61?.find(g=>g.conflict102)
   if(mismatch)return mismatch.conflict102
 }
 if(step===5){
   const fit=firmwareFit101(ev,programFiles101(data,cart))
   return fit.level==='conflict'?fit.message:''
 }
 if(step===6)return acceptance101(cart.checks88,cart.checkCount101||Math.max(3,Object.keys(cart.checks88||{}).length))
 if(!ev||![3,4].includes(step))return ''
 const p=parts101(cart,data.url)
 if(step===3&&(!p.groups.length||!p.stockTotal))return '缺少能与板图核对的 BOM。请补充当前版的物料表。'
 if(step===4){
   if(!p.tickTotal)return '当前没有能唯一定位的焊点。请补齐同版 PCB 和物料表。'
   const remaining=p.tickTotal-Object.keys(p.tick).length
   if(remaining)return '还有 '+remaining+' 个位置未复核。请在本页逐个确认，或先预习下一步。'
 }
 return ''
}
// Program and acceptance notes are board-specific. The introductory note
// is shared; the other six steps cannot leak across a change of PCB.
function keepStage101(cart,notes,verified){
 const ev=cart.material46?.evidence,key=key80(ev)
 if(!key)return null
 return {key,project:cart.revision?.n||0,notes:notes.slice(1,7),verified,checks:cart.checks88,checkCount:cart.checkCount101}
}
function switched101(cart,previous,notes,verified,sameFamily){
 const key=key80(cart.material46?.evidence)
 if(previous?.key===key&&sameFamily)return {verified,notes}
 const saved={...cart.stages101}
 if(previous&&cart.boardStates80?.[previous.key])saved[previous.key]=previous
 const stored=saved[key]
 const current=stored&&(stored.project??0)===(cart.revision?.n||0)?stored:null
 delete saved[key]
 cart.stages101=saved
 cart.checks88=current?.checks||{}
 cart.checkCount101=current?.checkCount
 if(!previous&&!verified&&!notes.slice(1).some(Boolean))return {verified:0,notes}
 return {verified:current?.verified??Math.min(verified,1),notes:[notes[0]||'',...(current?.notes||[])]}
}
function sameBoards101(previous,boards){
 if(previous.length!==boards.length)return false
 const byKey=new Map(previous.map(e=>[key80(e),e]))
 return boards.every(e=>{
   const old=byKey.get(key80(e))
   return old&&(old===e||materialKey101(old)===materialKey101(e))
 })
}
