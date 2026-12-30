/* A short-lived worker holds the larger matting session only while it runs. */
self.onmessage = async ({data}) => {
  try {
    if (!data.files) importScripts('assets/runtime/ort.wasm.min.js','assets-loader.js')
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
      const decodedBytes = 92_033_780
      const progress = downloadProgress(decodedBytes,percent=>self.postMessage({progress:percent}))
      model = await loadAsset('assets/fur.onnx',decodedBytes,progress)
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
