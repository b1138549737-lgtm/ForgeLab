import {Fragment,type ReactNode} from 'react'

const repeat=(n:number,render:(i:number)=>ReactNode)=>Array.from({length:n},(_,i)=>
  <Fragment key={i}>{render(i)}</Fragment>)
const quarters=(render:()=>ReactNode)=>repeat(4,i=><g transform={'rotate('+90*i+')'}>{render()}</g>)
const iso=(y:number,children:ReactNode)=><g transform={'matrix(.94 .45 -.94 .45 245 '+y+')'}>{children}</g>
const rect=(x:number,y:number,width:number,height:number,rx:number,fill:string,stroke='none',strokeWidth=1)=>
  <rect {...{x,y,width,height,rx,fill,stroke,strokeWidth}}/>
const dot=(cx:number,cy:number,r:number,fill:string,stroke='none',strokeWidth=1)=>
  <circle {...{cx,cy,r,fill,stroke,strokeWidth}}/>
const line=(d:string,stroke:string,strokeWidth=1)=>
  <path {...{d,stroke,strokeWidth}} strokeLinecap="round" strokeLinejoin="round" fill="none"/>
const caption=(x:number,y:number,label:string,fontSize:number,fill='white')=>
  <text {...{x,y,fontSize,fill}} fontFamily="Consolas,monospace" fontWeight="bold">{label}</text>

function Traces(){
  return quarters(()=><>
    {repeat(6,j=>{
      const x=-26+10*j,y=55+(j%3)*10
      return <>{line('M'+x+' 29V'+y+'l-14 14','#81bdff',1.4)}{dot(x-14,y+14,2.6,'#a7e7ff')}</>
    })}
    {repeat(5,j=><g transform={'translate(53 '+(-48+j*20)+')'}>
      {rect(0,0,9,16,2,'#9ca8c7')}{rect(0,2,9,11,1,'#233459')}{rect(0,0,9,3,1,'#f1f6ff')}
    </g>)}
    {repeat(10,j=>dot(90,-56+12*j,3,'#152960','#f4cc8a',2))}
  </>)
}

function Board({y,side,border,children}:{y:number;side:string;border:string;children?:ReactNode}){
  return <>
    {iso(y+9,rect(-99,-99,198,198,15,side))}
    {iso(y+5,rect(-99,-99,198,198,15,side))}
    {iso(y,<>{rect(-99,-99,198,198,15,'url(#darkpcb)',border,2)}<Traces/>{children}
      {quarters(()=>dot(84,84,6,'#17236c','#ffe6a5',3))}</>)}
  </>
}
export function BoardArt(){
  return <svg viewBox="0 0 490 330" className="art" aria-hidden="true">
    <defs><linearGradient id="darkpcb" x2="1" y2=".5"><stop stopColor="#2c65ea"/><stop offset="1" stopColor="#183197"/></linearGradient></defs>
    {line('M0 236 410 40M65 325 490 122M7 126 412 320M78 40 490 238','#ffffff44')}
    {iso(234,rect(-105,-105,210,210,18,'#1928a644'))}
    <Board y={209} side="#121e76" border="#80b5ff"/>
    {repeat(4,i=>{
      const x=[87,245,403,245][i],y=[209,285,209,133][i]
      return <>{rect(x-5,y-54,10,54,4,'#efa744')}{rect(x-4,y-54,4,52,2,'#ffdf88')}</>
    })}
    <g className="float">
      <Board y={138} side="#14267d" border="#a2e5ff">
        {quarters(()=>repeat(10,j=>rect(-26+j*5.5,26,3.8,15,1,'#fff1bc')))}
        {rect(-34,-31,68,68,6,'#091638')}{rect(-34,-37,68,68,6,'#172b5e','#a8c4f3',1.5)}
        {rect(-27,-30,54,54,4,'#23377a','#5874b9')}{dot(-23,-25,2,'white')}
        {caption(-19,3,'FL / 03',9,'#cdeaff')}{caption(-72,44,'R2',9)}{caption(-70,-60,'C1',8)}
      </Board>
      <g transform="translate(120 140)">{dot(0,0,10,'#64ffc757')}{dot(0,0,4,'#85ffce')}</g>
      {iso(87,<>{rect(-98,-98,196,196,15,'#a8eeff15','#b9faff',1.6)}
        {quarters(()=>dot(84,84,5,'none','#b9faff',2))}
        {line('M-83 26v42l13 13h35M81 -26v-40L66 -81H28','#c6eeff',3)}</>)}
    </g>
    {line('M288 60h48l36-31h76M113 202H76l-31 25H15','#c7edff')}
    {dot(288,60,3,'#dcffff')}{dot(113,202,3,'#dcffff')}
    {caption(382,22,'PCB / 01',11,'#d8edff')}{caption(18,244,'MCU',11,'#deeeff')}
  </svg>
}
