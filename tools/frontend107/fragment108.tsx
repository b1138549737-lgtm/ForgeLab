import {createElement,Fragment, type ReactNode, type ElementType} from 'react'
import {Button} from './button'
import {Input,Textarea,Card,NativeSelect} from './controls108'

// Only for application templates. User data is escaped by the existing domain
// formatters before reaching this boundary. Never pass imported HTML here.
const voidTags=new Set('area base br col embed hr img input link meta param source track wbr'.split(' '))
const components:Record<string,ElementType>={button:Button,input:Input,textarea:Textarea,select:NativeSelect}
function tree(node:Node,index:number):ReactNode {
  if(node.nodeType===Node.TEXT_NODE)return node.textContent
  if(node.nodeType!==Node.ELEMENT_NODE)return null
  const src=node as HTMLElement,tag=src.localName
  if(tag==='script')return null
  const box=tag==='div'&&src.matches('.panel,.box,.card,.fcResult,.hint,.box66')
  const component=box?Card:Object.hasOwn(components,tag)?components[tag]:tag
  const props:Record<string,unknown>={key:index}
  if(tag==='button')props.variant=src.matches('.primary,.strong66')?'default':'ghost'
  if(tag==='input')props.type=src.getAttribute('type')||'text'
  if(tag==='textarea')props.defaultValue=src.textContent
  if(tag==='select'&&src.querySelector('[selected]')){
    const options=Array.from(src.querySelectorAll<HTMLOptionElement>('option[selected]'),o=>o.value)
    props.defaultValue=src.hasAttribute('multiple')?options:options[0]
    props.multiple=src.hasAttribute('multiple')
  }
  // Retain original selectors, inline actions, SVG attributes and boolean
  // semantics. Do not convert uncontrolled fields to React-controlled values.
  props.ref=(el:HTMLElement|null)=>{
    if(!el)return
    if(component!==tag)el.removeAttribute('class')
    for(const attr of Array.from(src.attributes))el.setAttribute(attr.name,attr.value)
    if(tag==='input'){
      const field=el as HTMLInputElement
      if(src.hasAttribute('checked'))field.checked=true
      if(field.type!=='file'&&src.hasAttribute('value'))field.value=src.getAttribute('value')!
    }
  }
  if(tag==='svg'){
    props.dangerouslySetInnerHTML={__html:src.innerHTML}
  }else if(!voidTags.has(tag)&&tag!=='textarea'){
    props.children=Array.from(src.childNodes,tree)
  }
  return createElement(component,props)
}
let serial=0
export function fragment108(html:string):ReactNode{
  const source=document.createElement('template')
  source.innerHTML=html
  return <Fragment key={++serial}>{Array.from(source.content.childNodes,tree)}</Fragment>
}
