/* Fetch a pinned binary directly into a decoded buffer. On Pages, Content-Length
   measures gzip data. The bytes delivered to the stream are already unpacked. */
async function loadAsset(url,decodedBytes,onBytes) {
  // Use normal cache freshness so a transient server error can be retried.
  const response = await fetch(url)
  if (!response.ok) throw new Error('Download unavailable')
  if (!response.body) {
    const data = new Uint8Array(await response.arrayBuffer())
    if (data.length!==decodedBytes) throw new Error('Incomplete download')
    onBytes(data.length)
    return data
  }
  const data = new Uint8Array(decodedBytes)
  let offset = 0
  const reader = response.body.getReader()
  while (true) {
    const {value,done}=await reader.read()
    if (done) break
    data.set(value,offset)
    offset+=value.length
    onBytes(value.length)
  }
  if (offset!==decodedBytes) throw new Error('Incomplete download')
  return data
}

function downloadProgress(total,report) {
  let loaded=0,previous=0
  return bytes=>{
    loaded+=bytes
    const percent=Math.floor(loaded/total*100)
    if (percent>previous) {
      report(percent)
      previous=percent
    }
  }
}
