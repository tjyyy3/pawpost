/* A short-lived worker holds the larger matting session only while it runs. */
self.onmessage = async ({data}) => {
  try {
    if (!data.files) importScripts('assets/runtime/ort.wasm.min.js')
    ort.env.wasm.numThreads = 1
    ort.env.wasm.proxy = false
    if (data.files) {
      ort.env.wasm.wasmPaths = {
        mjs:URL.createObjectURL(new Blob([data.files.module],{type:'text/javascript'})),
        wasm:URL.createObjectURL(new Blob([data.files.wasm],{type:'application/wasm'}))
      }
    } else ort.env.wasm.wasmPaths = new URL('./assets/runtime/',self.location.href).href
    const t0=performance.now()
    let model = data.model
    if (!model) {
      // Honour cache freshness. A forced cache read can replay a transient 503 on retry.
      const response = await fetch('assets/fur.onnx')
      if (!response.ok) throw new Error('Fine detail model unavailable')
      // Pages serves gzip. Content-Length counts compressed bytes, but the stream
      // contains the decoded, fixed-size ONNX file shipped in this release.
      const decodedBytes = 92_033_780
      if (response.body) {
        model = new Uint8Array(decodedBytes)
        const reader = response.body.getReader()
        let offset=0,last=0
        while(true) {
          const {value,done} = await reader.read()
          if (done) break
          model.set(value,offset)
          offset+=value.length
          const valueNow=Math.floor(offset/decodedBytes*100)
          if(valueNow>last) {last=valueNow;self.postMessage({progress:last})}
        }
        if (offset !== decodedBytes) throw new Error('Incomplete fine detail model')
      } else model = new Uint8Array(await response.arrayBuffer())
    }
    self.postMessage({stage:'Preparing fine detail…'})
    const net=await ort.InferenceSession.create(model,{
      executionProviders:['wasm'],graphOptimizationLevel:'basic',enableCpuMemArena:false,enableMemPattern:false
    })
    const size=net.inputMetadata[0].shape?.[3] ?? data.size
    if(size!==data.size) throw new Error('Wrong model input size')
    self.postMessage({stage:'Separating fine fur…'})
    const t1=performance.now()
    const input=new ort.Tensor('float32',data.pixels,[1,3,size,size])
    const result=await net.run({pixels:input})
    const mask=result.alpha.data
    self.postMessage({mask,load:t1-t0,elapsed:performance.now()-t1},[mask.buffer])
    await net.release()
  } catch(error) {
    self.postMessage({error:String(error.message||error).slice(0,300)})
  }
}
