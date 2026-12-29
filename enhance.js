/* Studio quality. Download BiRefNet only if a visitor asks to refine a fresh photo. */
const Fur = (() => {
  const side=512
  let pending
  function resizeMask(mask) {
    const small = new Float32Array(320*320)
    const ratio=side/320
    for(let y=0;y<320;y++) {
      const sy=(y+.5)*ratio-.5, y0=Math.floor(sy), dy=sy-y0
      for(let x=0;x<320;x++) {
        const sx=(x+.5)*ratio-.5, x0=Math.floor(sx),dx=sx-x0
        const i=y0*side+x0
        small[y*320+x]=((1-dx)*mask[i]+dx*mask[i+1])*(1-dy)+
                       ((1-dx)*mask[i+side]+dx*mask[i+side+1])*dy
      }
    }
    return small
  }

  function input(photo) {
    const ctx=Portrait.canvas(side,side).getContext('2d')
    ctx.imageSmoothingQuality='high'
    ctx.drawImage(photo,0,0,side,side)
    const values=ctx.getImageData(0,0,side,side).data
    const output=new Float32Array(3*side*side)
    const mean=[.485,.456,.406], std=[.229,.224,.225]
    for(let i=0;i<side*side;i++)
      for(let c=0;c<3;c++) output[c*side*side+i]=(values[i*4+c]/255-mean[c])/std[c]
    return output
  }

  function fromMask(photo,mask,elapsed) {
    const measured=Portrait.measure(resizeMask(mask),photo.width,photo.height)
    const {features,box}=measured
    if (!Number.isFinite(features.prob_mass) || features.coverage<=.008 || features.coverage>=.985)
      throw new Error('No distinct subject. Try a closer, brighter photo or the original frame.')
    const alpha=Portrait.canvas(side,side)
    const ctx=alpha.getContext('2d')
    const map=ctx.createImageData(side,side)
    for (let i=0;i<mask.length;i++) map.data[4*i+3]=Math.round(255*mask[i])
    ctx.putImageData(map,0,0)
    const model=window.DETAIL_MODEL
    const risk=model?Portrait.score(features,model):null
    return {photo,alpha,features,box,eligible:true,pet:Portrait.cutout(photo,alpha),fine:true,elapsed,risk}
  }

  async function sample(photo,name) {
    const encoded = window.PAW_FUR[name]
    const bytes = Uint8Array.from(atob(encoded),c=>c.charCodeAt(0))
    const stream = new Blob([bytes]).stream().pipeThrough(new DecompressionStream('gzip'))
    const raw = new Uint8Array(await new Response(stream).arrayBuffer())
    return fromMask(photo,Float32Array.from(raw,b=>b/255),0)
  }

  async function refine(photo,status) {
    const pixels=input(photo)
    const worker=new Worker(window.localEngine?.fineURL ?? 'fine.js')
    const files=window.localEngine?.files()
    const model=window.localEngine?.detail()
    try {
      const result=await new Promise((resolve,reject)=>{
        pending=()=>reject(new DOMException('Cancelled','AbortError'))
        worker.onerror=()=>reject(new Error('Fine fur could not start. The quick version is still available.'))
        worker.onmessage=({data})=>{
          if (data.error) return reject(new Error('Fine fur could not load. Keep the quick version or try again.'))
          if (data.progress) status(`Loading fine detail · ${data.progress}%`)
          if (data.stage) status(data.stage)
          if (data.mask) resolve(data)
        }
        worker.postMessage({pixels,size:side,files,model},model ? [pixels.buffer,model.buffer] : [pixels.buffer])
      })
      return fromMask(photo,result.mask,result.elapsed)
    } finally {
      pending=undefined
      worker.terminate()
    }
  }
  return {refine, sample, cancel:()=>pending?.()}
})()
