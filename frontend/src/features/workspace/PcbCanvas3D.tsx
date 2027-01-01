import { useEffect, useRef, useState } from 'react'
import * as THREE from 'three'
import { OrbitControls } from 'three/addons/controls/OrbitControls.js'
import { RotateCcw } from 'lucide-react'
import { Button } from '../../components/ui/Button'
import { focusBox, footprints, type CanvasProps } from './geometry'

type Instance = { ref: string; matrix: THREE.Matrix4; color: string }
function createScene(host: HTMLDivElement, { board, bounds }: CanvasProps, pick: (ref: string) => void, lost: () => void) {
  const canvas = document.createElement('canvas')
  const context = canvas.getContext('webgl2', { antialias: true, alpha: true })
  if (!context) throw Error('WebGL 2')
  const renderer = new THREE.WebGLRenderer({ canvas, context, antialias: true, alpha: true })
  renderer.setPixelRatio(Math.min(2, devicePixelRatio))

  const scene = new THREE.Scene()
  const camera = new THREE.PerspectiveCamera(38, 1, .003, 80)
  const controls = new OrbitControls(camera, canvas)
  controls.minDistance = .035
  controls.maxDistance = 9
  const sun = new THREE.DirectionalLight(0xfff2da, 3.2)
  sun.position.set(-1, 2, 4)
  const rim = new THREE.DirectionalLight(0xcadfff, 2.5)
  rim.position.set(1, -2, -3)
  scene.add(sun, rim, new THREE.HemisphereLight(0xffffff, 0xc9dcff, 1.65))
  const size = Math.max(bounds.w, bounds.h)
  const items = footprints(board, bounds)
  const surface = .01
  // 将真实铜箔、丝印与位号烘焙到两个面，避免每条线产生一次绘制调用。
  function face(back: boolean) {
    const texture = document.createElement('canvas')
    texture.width = Math.max(1, Math.round(2048 * bounds.w / size))
    texture.height = Math.max(1, Math.round(2048 * bounds.h / size))
    const ctx = texture.getContext('2d')!
    ctx.fillStyle = '#10463c'
    ctx.fillRect(0, 0, texture.width, texture.height)
    ctx.translate(texture.width / 2, texture.height / 2)
    ctx.scale((back ? -1 : 1) * texture.width / bounds.w, -texture.height / bounds.h)
    ctx.translate(-bounds.x, -bounds.y)
    ctx.lineJoin = 'round'
    for (const layer of back ? [2, 4, 12] : [1, 3, 12]) {
      ctx.fillStyle = ctx.strokeStyle = layer === 12 ? '#102027' : layer < 3 ? '#1c6355' : '#d5e9d9'
      for (const [width, path] of board.layers[layer] ?? []) {
        const shape = new Path2D(path)
        if (width < 0) ctx.fill(shape, 'evenodd')
        else {
          ctx.lineWidth = width || size / 2048
          ctx.stroke(shape)
        }
      }
    }
    ctx.fillStyle = '#eff7e7'
    ctx.textAlign = 'center'
    ctx.font = 'bold 24px monospace'
    for (const item of items) if (item.back === back) {
      const { x, y, h } = item.box
      ctx.save()
      ctx.translate(x, y + h / 2 + size * .005)
      ctx.scale((back ? -1 : 1) * size / 2048, -size / 2048)
      ctx.fillText(item.ref, 0, 0)
      ctx.restore()
    }
    const map = new THREE.CanvasTexture(texture)
    map.colorSpace = THREE.SRGBColorSpace
    return new THREE.MeshStandardMaterial({ map, roughness: .72 })
  }
  const edge = new THREE.MeshStandardMaterial({ color: 0x10463c, roughness: .72 })
  const top = face(false), bottom = face(true)
  const slab = new THREE.Mesh(new THREE.BoxGeometry(bounds.w / size, bounds.h / size, surface * 2),
    [edge, edge, edge, edge, top, bottom])
  scene.add(slab)

  // 同类焊盘、封装与标记共用几何，instanceId 映射回位号。
  const metal: Instance[] = [], round: Instance[] = [], bodies: Instance[] = [], ink: Instance[] = []
  const transform = new THREE.Object3D()
  function add(batch: Instance[], ref: string, x: number, y: number, z: number, w: number, h: number, d: number, color: string, angle = 0) {
    transform.position.set((x - bounds.x) / size, (y - bounds.y) / size, z)
    transform.scale.set(w / size, h / size, d)
    transform.rotation.z = THREE.MathUtils.degToRad(angle)
    transform.updateMatrix()
    batch.push({ ref, matrix: transform.matrix.clone(), color })
  }
  for (const { ref, pads, box, back } of items) {
    for (const p of pads) {
      for (const side of p.layer === 12 ? [1, -1] : [p.layer === 2 ? -1 : 1]) {
        add(p.kind === 'ELLIPSE' || p.kind === 'OVAL' ? round : metal, ref, p.x, p.y,
          side * (surface + .0006), p.w, p.h, .0012, '#efb75d', p.angle)
      }
    }
    const sign = back ? -1 : 1
    const { x, y, w, h } = box
    const depth = Math.min(.045, Math.max(.006, Math.min(w, h) * .4 / size))
    const chip = pads.length >= 6
    add(bodies, ref, x, y, sign * (surface + .0012 + depth / 2), w * .72, h * .73, depth,
      /^C\d/.test(ref) ? '#b99568' : chip ? '#20232a' : '#363e49')
    if (chip) {
      const z = sign * (surface + .0014 + depth)
      add(ink, ref, x - w * .25, y + h * .24, z, w * .065, h * .07, .0005, '#eee8d6')
      for (let i = 0; i < 3; i++) add(ink, ref, x, y + h * (.08 - i * .09), z, w * (.35 - i * .05), h * .023, .0005, '#bbc1bd')
    }
  }
  const batches = new Map<THREE.InstancedMesh, Instance[]>()
  function batch(rows: Instance[], gold = false, oval = false) {
    if (!rows.length) return
    const geometry = oval ? new THREE.CylinderGeometry(.5, .5, 1, 20).rotateX(Math.PI / 2) : new THREE.BoxGeometry()
    const material = new THREE.MeshStandardMaterial({ metalness: gold ? .55 : .08, roughness: gold ? .29 : .6 })
    const mesh = new THREE.InstancedMesh(geometry, material, rows.length)
    rows.forEach((r, i) => mesh.setMatrixAt(i, r.matrix))
    batches.set(mesh, rows)
    scene.add(mesh)
  }
  batch(metal, true)
  batch(round, true, true)
  batch(bodies)
  batch(ink)
  const halos = new THREE.InstancedMesh(new THREE.BoxGeometry(),
    new THREE.MeshBasicMaterial({ color: 0xff811d, transparent: true, opacity: .24, depthWrite: false }), items.length)
  halos.count = 0
  halos.frustumCulled = false
  scene.add(halos)
  const render = () => renderer.render(scene, camera)
  function frame(ref?: string, selected: string[] = []) {
    const item = ref ? focusBox(items, ref, selected) : undefined
    const box = item?.box ?? bounds
    controls.target.set((box.x - bounds.x) / size, (box.y - bounds.y) / size, 0)
    const dist = 1.85 * Math.max(box.w / size / camera.aspect, box.h / size, item ? .26 : .6)
    const sign = item?.back ? -1 : 1
    camera.position.copy(controls.target).addScaledVector(new THREE.Vector3(.24, -.52, sign), dist)
    controls.update()
    render()
  }
  function highlight(refs: string[]) {
    const active = new Set(refs)
    const color = new THREE.Color()
    batches.forEach((rows, mesh) => {
      rows.forEach(({ ref, color: tint }, i) => mesh.setColorAt(i, color.set(active.has(ref) ? '#ff821f' : tint)))
      mesh.instanceColor!.needsUpdate = true
    })
    halos.count = 0
    for (const { ref, box, back } of items) if (active.has(ref)) {
      transform.position.set((box.x - bounds.x) / size, (box.y - bounds.y) / size, back ? -.025 : .025)
      transform.rotation.z = 0
      transform.scale.set(box.w / size + .01, box.h / size + .01, .032)
      transform.updateMatrix()
      halos.setMatrixAt(halos.count++, transform.matrix)
    }
    halos.instanceMatrix.needsUpdate = true
    render()
  }
  function resize() {
    const { clientWidth: w, clientHeight: h } = host
    if (!w || !h) return
    camera.aspect = w / h
    camera.updateProjectionMatrix()
    renderer.setSize(w, h)
    render()
  }
  host.append(canvas)
  resize()
  frame()
  const observer = new ResizeObserver(resize)
  observer.observe(host)
  controls.addEventListener('change', render)
  const ray = new THREE.Raycaster()
  let start: PointerEvent | undefined
  canvas.onpointerdown = e => { start = e }
  canvas.onpointerup = e => {
    if (!start || e.button !== 0 || Math.hypot(start.clientX - e.clientX, start.clientY - e.clientY) > 4) return
    const rect = canvas.getBoundingClientRect()
    ray.setFromCamera(new THREE.Vector2(2 * (e.clientX - rect.left) / rect.width - 1, 1 - 2 * (e.clientY - rect.top) / rect.height), camera)
    const hit = ray.intersectObjects([slab, ...batches.keys()], false)[0]
    if (hit?.instanceId !== undefined) {
      const ref = batches.get(hit.object as THREE.InstancedMesh)?.[hit.instanceId]?.ref
      if (ref) pick(ref)
    }
  }
  canvas.addEventListener('webglcontextlost', lost)
  return {
    frame, highlight, dispose() {
      observer.disconnect()
      controls.removeEventListener('change', render)
      controls.dispose()
      canvas.removeEventListener('webglcontextlost', lost)
      canvas.onpointerdown = canvas.onpointerup = null
      top.map?.dispose()
      bottom.map?.dispose()
      const materials = new Set<THREE.Material>()
      for (const mesh of [slab, halos, ...batches.keys()]) {
        mesh.geometry.dispose()
        for (const m of [mesh.material].flat()) materials.add(m)
        if (mesh instanceof THREE.InstancedMesh) mesh.dispose()
      }
      materials.forEach(m => m.dispose())
      renderer.dispose()
      renderer.forceContextLoss()
      canvas.remove()
    }
  }
}

export default function PcbCanvas3D(props: CanvasProps) {
  const host = useRef<HTMLDivElement>(null)
  const engine = useRef<ReturnType<typeof createScene> | null>(null)
  const pick = useRef(props.choose)
  pick.current = props.choose
  const [failed, fail] = useState(false)
  useEffect(() => {
    if (failed) return
    try {
      engine.current = createScene(host.current!, props, ref => pick.current(ref), () => fail(true))
      return () => { engine.current?.dispose(); engine.current = null }
    } catch { fail(true) }
  }, [props.board, props.bounds, failed])
  useEffect(() => engine.current?.highlight(props.selected), [props.selected, props.board, props.bounds])
  useEffect(() => { if (props.focus) engine.current?.frame(props.focus, props.selected) }, [props.focus, props.board, props.bounds, props.focusVersion])
  if (failed) return <p className="absolute inset-0 grid place-items-center p-6">WebGL 不可用，请切换到 2D 板图继续定位。</p>
  return <>
    <div ref={host} className="absolute inset-0" />
    <div className="pcb-tools">
      <Button title="重置视角" onClick={() => engine.current?.frame()}><RotateCcw size={15} />重置视角</Button>
    </div>
    <span className="absolute bottom-3 left-4 text-xs pointer-events-none">封装示意 · 左键旋转 / 右键平移 / 滚轮缩放</span>
  </>
}
