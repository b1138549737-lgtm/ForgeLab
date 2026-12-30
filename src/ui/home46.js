async function home46(){
 const host=$('recent46')
 if(!host||active||data.groups)return
 const r=await api.workspace_list()
 if(active||data.groups||!Array.isArray(r.items))return
 host.replaceChildren()
 if(!r.items.length)return
 const top=el('div','','row'),grid=el('div','','recentGrid46')
 top.append(el('b','继续复刻','grow'),el('small','本机保存  /  点击项目回到上次步骤'))
 host.append(top,grid)
 for(const [i,item] of r.items.slice(0,3).entries()){
   const card=el('button','', 'recentItem46')
   const line=el('div','','row'),meter=el('progress','')
   meter.max=7;meter.value=item.verified
   line.append(el('small','PROJECT   0'+(i+1),'grow'),el('span','↗'))
   card.append(line,el('strong',item.title.replace(/\s*-\s*立创开源硬件平台.*$/,'')),meter,el('small',(item.verified?'已确认 '+item.verified+'/7':'预习中')+'   ·   '+route[item.pos][0]))
   card.onclick=async()=>{card.disabled=true;try{await openSpace(item.key)}finally{card.disabled=false}}
   grid.append(card)
 }
}
