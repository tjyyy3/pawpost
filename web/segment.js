/* On-device worker. The offline edition injects the same runtime from its local bundle. */
let session

async function createSession(files) {
  if (!files) importScripts('assets/runtime/ort.wasm.min.js')
  ort.env.wasm.numThreads = 1
  ort.env.wasm.proxy = false
  if (files) {
    // Both URLs must be absolute. A relative WASM path has no base inside a file: Blob worker.
    ort.env.wasm.wasmPaths = {
      mjs: URL.createObjectURL(new Blob([files.module], {type: 'text/javascript'})),
      wasm: URL.createObjectURL(new Blob([files.wasm], {type: 'application/wasm'}))
    }
  } else {
    ort.env.wasm.wasmPaths = new URL('./assets/runtime/', self.location.href).href
  }
  return ort.InferenceSession.create(files?.model ?? 'assets/u2netp.onnx', {executionProviders: ['wasm']})
}

self.onmessage = async ({data}) => {
  try {
    session ??= createSession(data.files)
    const runner = await session
    const start = performance.now()
    const input = new ort.Tensor('float32', data.pixels, [1, 3, 320, 320])
    const result = await runner.run({'input.1': input}, ['1959'])
    const mask = result['1959'].data
    self.postMessage({id: data.id, mask, elapsed: performance.now() - start}, [mask.buffer])
  } catch (error) {
    session = undefined
    self.postMessage({id: data.id, error: error.message})
  }
}
