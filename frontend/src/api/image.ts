import type { CopilotImage } from '../types/forgelab'

export async function compressImage(file: File): Promise<CopilotImage> {
  if (!['image/png', 'image/jpeg', 'image/webp'].includes(file.type) || file.size > 8 * 1024 ** 2)
    throw Error('请选择 8 MB 以内的 PNG、JPEG 或 WebP 图片')
  const bitmap = await createImageBitmap(file).catch(() => { throw Error('图片无法解码，请换一张图片') })
  const canvas = document.createElement('canvas')
  try {
    const scale = Math.min(1, 1280 / Math.max(bitmap.width, bitmap.height))
    canvas.width = Math.max(1, Math.round(bitmap.width * scale))
    canvas.height = Math.max(1, Math.round(bitmap.height * scale))
    const context = canvas.getContext('2d')
    if (!context) throw Error('浏览器无法处理图片')
    context.fillStyle = 'white'
    context.fillRect(0, 0, canvas.width, canvas.height)
    context.drawImage(bitmap, 0, 0, canvas.width, canvas.height)
  } finally { bitmap.close() }
  const data_url = canvas.toDataURL('image/jpeg', 0.86)
  if (!data_url.startsWith('data:image/jpeg;')) throw Error('图片压缩失败')
  return { name: file.name, data_url, width: canvas.width, height: canvas.height,
    size_bytes: atob(data_url.split(',')[1]).length }
}

export async function pickBrowserImage() {
  const input = document.createElement('input')
  input.type = 'file'
  input.hidden = true
  input.accept = 'image/png,image/jpeg,image/webp'
  document.body.append(input)
  try {
    const file = await new Promise<File | undefined>(resolve => {
      input.onchange = () => resolve(input.files?.[0])
      input.oncancel = () => resolve(undefined)
      input.click()
    })
    return file ? { ok: true as const, image: await compressImage(file) }
      : { ok: true as const, cancelled: true }
  } finally { input.remove() }
}
