export function isRemoteDraftImage(url: string): boolean {
  return url.startsWith('/media/') || (/^https?:\/\//i.test(url) && !/^https?:\/\/tmp\//i.test(url))
}

export async function durableDraftImage(url: string): Promise<string> {
  return isRemoteDraftImage(url) || url.startsWith('data:image/') ? url : imageToDataUrl(url)
}

function readAsDataUrl(blob: Blob): Promise<string> {
  return new Promise((resolve, reject) => {
    const reader = new FileReader()
    reader.onload = () => resolve(String(reader.result || ''))
    reader.onerror = () => reject(new Error('读取图片失败'))
    reader.readAsDataURL(blob)
  })
}

export async function postPhotoToDataUrl(url: string): Promise<string> {
  if (url.startsWith('data:image/')) return url
  let path = url
  try {
    // #ifndef H5
    if (/^https?:\/\//i.test(url)) {
      path = await new Promise<string>((resolve, reject) => uni.downloadFile({
        url,
        success: result => result.statusCode === 200 ? resolve(result.tempFilePath) : reject(new Error()),
        fail: reject,
      }))
    }
    // #endif
    return await imageToDataUrl(path, 2200, .94)
  } catch {
    throw new Error('这张帖子照片暂时无法读取，请更换参考图后试戴。')
  }
}

function loadImage(src: string): Promise<HTMLImageElement> {
  return new Promise((resolve, reject) => {
    const image = new Image()
    image.onload = () => resolve(image)
    image.onerror = () => reject(new Error('解析图片失败'))
    image.src = src
  })
}

/**
 * Convert a chosen local image into a compact data URL for the AI API.
 * H5 is resized client-side so phone photos stay under the 10MB API limit.
 */
export async function imageToDataUrl(path: string, maxSide = 1800, quality = .86): Promise<string> {
  // #ifdef H5
  const blob = await fetch(path).then((response) => response.blob())
  const original = await readAsDataUrl(blob)
  const image = await loadImage(original)
  const scale = Math.min(1, maxSide / Math.max(image.width, image.height))
  const canvas = document.createElement('canvas')
  canvas.width = Math.max(1, Math.round(image.width * scale))
  canvas.height = Math.max(1, Math.round(image.height * scale))
  const context = canvas.getContext('2d')
  if (!context) return original
  context.drawImage(image, 0, 0, canvas.width, canvas.height)
  return canvas.toDataURL('image/jpeg', quality)
  // #endif
  // #ifndef H5
  const extension = path.toLowerCase().split('.').pop() || 'jpg'
  const mime = extension === 'png' ? 'image/png' : extension === 'webp' ? 'image/webp' : 'image/jpeg'
  return new Promise((resolve, reject) => {
    const fs = (uni as unknown as { getFileSystemManager: () => { readFile: (options: Record<string, unknown>) => void } }).getFileSystemManager()
    fs.readFile({
      filePath: path,
      encoding: 'base64',
      success: (result: { data?: string }) => {
        if (!result.data) {
          reject(new Error('读取图片失败'))
          return
        }
        resolve(`data:${mime};base64,${result.data}`)
      },
      fail: () => reject(new Error('读取图片失败')),
    })
  })
  // #endif
}
