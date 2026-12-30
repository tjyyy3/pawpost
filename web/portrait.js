/* The feature order, pixel grid and threshold are shared with research/extract.py. */
const Portrait = (() => {
  const size = 320
  const count = size * size
  const mean = [.485, .456, .406].map(Math.fround)
  const std = [.229, .224, .225].map(Math.fround)
  let worker
  let serial = 0
  const waiting = new Map()

  function sample({data, width, height}) {
    const result = new Float32Array(count * 3)
    for (let y = 0; y < size; y++) {
      const py = Math.max(0, Math.min(height - 1, (y + .5) * height / size - .5))
      const top = Math.floor(py), bottom = Math.min(height - 1, top + 1)
      const dy = py - top
      for (let x = 0; x < size; x++) {
        const px = Math.max(0, Math.min(width - 1, (x + .5) * width / size - .5))
        const left = Math.floor(px), right = Math.min(width - 1, left + 1)
        const dx = px - left
        const tl = (top * width + left) * 4, tr = (top * width + right) * 4
        const bl = (bottom * width + left) * 4, br = (bottom * width + right) * 4
        for (let c = 0; c < 3; c++) {
          const a = data[tl+c] * (1-dx) + data[tr+c] * dx
          const b = data[bl+c] * (1-dx) + data[br+c] * dx
          result[c*count + y*size + x] = ((a*(1-dy) + b*dy) / 255 - mean[c]) / std[c]
        }
      }
    }
    return result
  }

  function measure(mask, width, height) {
    let area = 0, fg = 0, mass = 0, peak = 0, ambiguity = 0, soft = 0, faint = 0
    let edge = 0, center = 0, mx = 0, my = 0, contour = 0
    let left = size, top = size, right = -1, bottom = -1
    for (let i = 0; i < count; i++) {
      const x = i % size, y = Math.floor(i/size), p = Math.min(1, Math.max(0, mask[i]))
      const inside = p >= .5
      if (inside) {
        area++
        fg += p
        left = Math.min(left, x)
        right = Math.max(right, x)
        top = Math.min(top, y)
        bottom = Math.max(bottom, y)
      }
      mass += p
      peak = Math.max(peak, p)
      ambiguity += 4*p*(1-p)
      if (p >= .25 && p < .75) soft++
      if (p >= .025 && p < .25) faint++
      if (x < 8 || x >= 312 || y < 8 || y >= 312) edge += p
      if (x >= 80 && x < 240 && y >= 80 && y < 240) center += p
      if (x && (mask[i-1] >= .5) !== inside) contour++
      if (y && (mask[i-size] >= .5) !== inside) contour++
      mx += p*(x+.5)
      my += p*(y+.5)
    }
    const w = area ? right-left+1 : 0
    const h = area ? bottom-top+1 : 0
    const features = {
      coverage: area/count, prob_mass: mass/count, peak, ambiguity: ambiguity/count,
      soft_band: soft/count, faint_band: faint/count,
      interior_error: (area-fg)/Math.max(1, area), exterior_error: (mass-fg)/Math.max(1, count-area),
      edge_share: edge/(count-304*304), center_mass: center/(160*160),
      offset: Math.abs(mx/Math.max(mass, 1e-9)/size - .5), vertical: my/Math.max(mass, 1e-9)/size,
      box_w: w/size, box_h: h/size, box_fill: area/Math.max(w*h, 1),
      contour: contour/size, complexity: contour/Math.sqrt(Math.max(area, 1)),
      aspect: Math.log(width/height)
    }
    return {features, box: {x: left/size, y: top/size, w: w/size, h: h/size}}
  }

  function score(features, model) {
    const x = model.features.map(k => features[k])
    let logit = model.intercept
    if (model.weights) {
      for (let i=0; i<x.length; i++) logit += (x[i]-model.mean[i])/model.scale[i]*model.weights[i]
    } else {
      for (const tree of model.trees) {
        let node = 0
        while (tree[node].length > 1) {
          const [feature, split, nextLeft, nextRight] = tree[node]
          node = Math.fround(x[feature]) <= split ? nextLeft : nextRight
        }
        logit += model.rate * tree[node][0]
      }
    }
    return 1/(1+Math.exp(-logit))
  }

  function createWorker() {
    const url = window.localEngine?.workerURL ?? 'segment.js'
    const engine = new Worker(url)
    engine.onmessage = ({data}) => {
      const job = waiting.get(data.id)
      if (!job) return
      if (data.progress) { job.progress?.(data.progress); return }
      waiting.delete(data.id)
      if (data.error) job.reject(new Error(data.error))
      else job.resolve(data)
    }
    engine.onerror = () => {
      for (const job of waiting.values()) job.reject(new Error('The local worker could not start.'))
      waiting.clear()
      engine.terminate()
      worker = undefined
    }
    return engine
  }

  function cancel() {
    if (!waiting.size) return
    worker.terminate()
    worker=undefined
    for (const job of waiting.values()) job.reject(new DOMException('Cancelled','AbortError'))
    waiting.clear()
  }

  function infer(pixels,progress) {
    const id = ++serial
    const files = !worker ? window.localEngine?.files() : undefined
    worker ??= createWorker()
    return new Promise((resolve, reject) => {
      waiting.set(id, {resolve, reject, progress})
      worker.postMessage({id, pixels, files}, [pixels.buffer])
    })
  }

  function canvas(w, h) {
    const out = document.createElement('canvas')
    out.width = w
    out.height = h
    return out
  }

  function prepare(image) {
    const scale = Math.min(1, 2200/Math.max(image.width, image.height))
    const photo = canvas(Math.max(1, Math.round(image.width*scale)), Math.max(1, Math.round(image.height*scale)))
    const ctx = photo.getContext('2d', {willReadFrequently: true})
    ctx.fillStyle = '#fff'
    ctx.fillRect(0, 0, photo.width, photo.height)
    ctx.drawImage(image, 0, 0, photo.width, photo.height)
    return photo
  }


  function cutout(photo,alpha) {
    return foregroundColors(photo,alpha)
  }

  async function predict(photo, example, progress) {
    if (example && typeof DecompressionStream!=='undefined') {
      const bytes = Uint8Array.from(atob(example.mask),c=>c.charCodeAt(0))
      const stream = new Blob([bytes]).stream().pipeThrough(new DecompressionStream('gzip'))
      const raw = new Uint8Array(await new Response(stream).arrayBuffer())
      return {...example, mask:Float32Array.from(raw,b=>b/255), elapsed:0}
    }
    const {width, height} = photo
    const image = photo.getContext('2d').getImageData(0, 0, width, height)
    const {mask, elapsed} = await infer(sample(image),progress)
    return {mask, elapsed, ...measure(mask, width, height)}
  }

  async function extract(photo, example, progress) {
    const {features, box, mask, elapsed} = await predict(photo,example,progress)
    const eligible = features.coverage > .008 && features.coverage < .985
    const risk = window.CHECK_MODEL ? score(features, window.CHECK_MODEL) : null
    const alpha = refineMatte(photo,mask)
    return {photo, box, features, risk, eligible, elapsed, alpha, pet: cutout(photo, alpha)}
  }

  return {sample, measure, score, prepare, extract, canvas, cutout, infer, cancel}
})()
