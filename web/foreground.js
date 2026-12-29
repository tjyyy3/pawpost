/* Local implementation of multilevel foreground colour estimation.
 * Adapted from Germer et al. and PyMatting (MIT, copyright 2020 PyMatting).
 * See assets/licenses/pymatting.txt. We solve on a bounded pyramid, then
 * unmix edge colours at the original resolution instead of blurring the subject.
 */
const foregroundColors = (() => {
  const bound = x => Math.max(0,Math.min(255,x))

  function solve(image,alpha,w,h) {
    const steps = Math.max(1,Math.ceil(Math.log2(Math.max(w,h))))
    let prev = new Float32Array(6)
    let nf=0,nb=0
    for (let i=0;i<alpha.length;i++) {
      const a = alpha[i]
      if(a>.9) nf++
      else if(a<.1) nb++
      else continue
      const offset=a>.9?0:3
      for (let c=0;c<3;c++) prev[offset+c]+=image[i*4+c]
    }
    for(let c=0;c<3;c++) {
      prev[c]/=Math.max(nf,1)
      prev[c+3]/=Math.max(nb,1)
    }
    let pw=1,ph=1
    for(let level=1;level<=steps;level++) {
      const width=Math.round(w**(level/steps)),height=Math.round(h**(level/steps))
      const fb=new Float32Array(width*height*6)
      const coverage=new Float32Array(width*height)
      const source=new Uint32Array(width*height)
      for(let y=0;y<height;y++) {
        const row=Math.floor(y*h/height)*w, coarse=Math.floor(y*ph/height)*pw
        for(let x=0;x<width;x++) {
          const i=row+Math.floor(x*w/width),from=(coarse+Math.floor(x*pw/width))*6,j=y*width+x
          coverage[j]=alpha[i]
          source[j]=4*i
          for(let c=0;c<6;c++)fb[j*6+c]=prev[from+c]
        }
      }
      const iterations=Math.max(width,height)<=32?8:2
      for(let iter=0;iter<iterations;iter++) for(let y=0;y<height;y++) for(let x=0;x<width;x++) {
        const i=y*width+x, a=coverage[i], b=1-a
        const l=x===0?i:i-1,r=x===width-1?i:i+1,u=y===0?i:i-width,d=y===height-1?i:i+width
        const wl=.00001+Math.abs(a-coverage[l]),wr=.00001+Math.abs(a-coverage[r])
        const wu=.00001+Math.abs(a-coverage[u]),wd=.00001+Math.abs(a-coverage[d])
        const reg=wl+wr+wu+wd
        const xx=a*a+reg, yy=b*b+reg, xy=a*b
        const inv=1/(xx*yy-xy*xy)
        for(let c=0;c<3;c++) {
          const I=image[source[i]+c]
          const fc=a*I+wl*fb[l*6+c]+wr*fb[r*6+c]+wu*fb[u*6+c]+wd*fb[d*6+c]
          const bc=b*I+wl*fb[l*6+c+3]+wr*fb[r*6+c+3]+wu*fb[u*6+c+3]+wd*fb[d*6+c+3]
          fb[6*i+c]=bound((yy*fc-xy*bc)*inv)
          fb[6*i+c+3]=bound((xx*bc-xy*fc)*inv)
        }
      }
      prev=fb
      pw=width
      ph=height
    }
    return prev
  }

  function recover(photo, matte) {
    const scale=Math.min(1,840/Math.max(photo.width,photo.height))
    const w=Math.max(1,Math.round(photo.width*scale)),h=Math.max(1,Math.round(photo.height*scale))
    const small=Portrait.canvas(w,h).getContext('2d',{willReadFrequently:true})
    small.drawImage(photo,0,0,w,h)
    const img=small.getImageData(0,0,w,h).data
    small.clearRect(0,0,w,h)
    small.drawImage(matte,0,0,w,h)
    const mask=small.getImageData(0,0,w,h).data
    const a=new Float32Array(w*h)
    for(let i=0;i<a.length;i++) a[i]=mask[4*i+3]/255
    const layers=solve(img,a,w,h)
    const out=Portrait.canvas(photo.width,photo.height)
    const ctx=out.getContext('2d',{willReadFrequently:true})
    ctx.imageSmoothingQuality='high'
    ctx.drawImage(matte,0,0,out.width,out.height)
    const full=ctx.getImageData(0,0,out.width,out.height)
    const pixels=photo.getContext('2d',{willReadFrequently:true}).getImageData(0,0,out.width,out.height).data
    for(let y=0;y<out.height;y++) {
      const row=Math.floor((y+.5)*h/out.height)*w
      for(let x=0;x<out.width;x++) {
        const j=4*(y*out.width+x), opacity=full.data[j+3]/255
        if (!opacity) continue
        if (opacity>.985) {
          full.data[j]=pixels[j]
          full.data[j+1]=pixels[j+1]
          full.data[j+2]=pixels[j+2]
          continue
        }
        const i=6*(row+Math.floor((x+.5)*w/out.width))
        for(let c=0;c<3;c++) {
          const F=layers[i+c], B=layers[i+c+3]
          const corrected=(pixels[j+c]-(1-opacity)*B)/Math.max(opacity,.12)
          full.data[j+c]=F+(bound(corrected)-F)*opacity
        }
      }
    }
    ctx.putImageData(full,0,0)
    return out
  }
  return recover
})()
