/* The PNGs are already compressed. Store four named images without re-encoding them. */
const GiftSet = (() => {
  const labels = {front:'Front',back:'Back',phone:'Wallpaper',stamp:'Stamp'}
  const crcTable = Uint32Array.from({length:256},(_,value)=>{
    for (let bit=0;bit<8;bit++) value=(value>>>1)^((value&1)?0xedb88320:0)
    return value
  })
  function checksum(bytes) {
    let sum=0xffffffff
    for(let i=0;i<bytes.length;i++) sum=(sum>>>8)^crcTable[(sum^bytes[i])&255]
    return (sum^0xffffffff)>>>0
  }

  async function archive(set) {
    const content=[], directory=[]
    let offset=0, length=0
    for (const [face,label] of Object.entries(labels)) {
      const png=set[face]
      const name=new TextEncoder().encode(`Pawpost-${set.place}-${label}.png`)
      const data=new Uint8Array(await png.arrayBuffer())
      const entry=new DataView(new ArrayBuffer(30))
      entry.setUint32(0,0x04034b50,true)
      entry.setUint16(4,20,true)
      entry.setUint16(12,33,true) // DOS date 1980-01-01
      entry.setUint32(14,checksum(data),true)
      entry.setUint32(18,png.size,true)
      entry.setUint32(22,png.size,true)
      entry.setUint16(26,name.length,true)
      const central=new DataView(new ArrayBuffer(46))
      central.setUint32(0,0x02014b50,true)
      central.setUint16(4,20,true)
      new Uint8Array(central.buffer).set(new Uint8Array(entry.buffer,4,26),6)
      central.setUint32(42,offset,true)
      directory.push(central,name)
      content.push(entry,name,png)
      length+=central.byteLength+name.length
      offset+=entry.byteLength+name.length+png.size
    }
    const end=new DataView(new ArrayBuffer(22))
    end.setUint32(0,0x06054b50,true)
    end.setUint16(8,directory.length/2,true)
    end.setUint16(10,directory.length/2,true)
    end.setUint32(12,length,true)
    end.setUint32(16,offset,true)
    return new Blob([...content,...directory,end],{type:'application/zip'})
  }
  // A single image for a private chat. Only the recipient should see both sides.
  async function greeting(set) {
    const canvas=Portrait.canvas(1200,1632)
    const ctx=canvas.getContext('2d')
    ctx.fillStyle='#dce9e4'
    ctx.fillRect(0,0,canvas.width,canvas.height)
    ctx.imageSmoothingQuality='high'
    for (const [file,top] of [[set.front,38],[set.back,840]]) {
      const image=await createImageBitmap(file)
      ctx.save()
      ctx.translate(600,top+377)
      ctx.rotate(top===38 ? -.018 : .018)
      ctx.shadowColor='#17365336'
      ctx.shadowOffsetY=10
      ctx.shadowBlur=16
      ctx.drawImage(image,-567,-378,1134,756)
      ctx.restore()
      image.close()
    }
    return new Promise((resolve,reject)=>canvas.toBlob(blob=>blob ? resolve(blob) : reject(new Error('PNG unavailable'))))
  }

  return {labels, archive, greeting}
})()
