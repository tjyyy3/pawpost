/* Local RGB guidance, following the linear model of He, Sun & Tang.
   The small saliency grid estimates a local colour-to-alpha map. Apply it
   to the source pixels, so new fine structure comes from the photo. */
const refineMatte = (() => {
  const SIZE = 320, N = SIZE*SIZE
  const zero = () => new Float32Array(N)
  const clamp = v => Math.min(1,Math.max(0,v))
  const smooth = v => v*v*(3-2*v)

  function box(values, radius) {
    const out = zero()
    const partial = zero()
    const step = 1/(2*radius+1)
    for (let y=0; y<SIZE; y++) {
      const head = y*SIZE
      let sum = values[head]*radius
      for (let x=0; x<=radius; x++) sum += values[head+x]
      for (let x=0; x<SIZE; x++) {
        partial[head+x] = sum*step
        sum += values[head+Math.min(x+radius+1,SIZE-1)] - values[head+Math.max(x-radius,0)]
      }
    }
    for (let x=0; x<SIZE; x++) {
      let sum = partial[x]*radius
      for (let y=0; y<=radius; y++) sum += partial[y*SIZE+x]
      for (let y=0; y<SIZE; y++) {
        out[y*SIZE+x] = sum*step
        sum += partial[Math.min(y+radius+1,SIZE-1)*SIZE+x] - partial[Math.max(y-radius,0)*SIZE+x]
      }
    }
    return out
  }

  function coefficients(photo, prior) {
    const guide = Portrait.canvas(SIZE,SIZE).getContext('2d',{willReadFrequently:true})
    guide.imageSmoothingQuality = 'high'
    guide.drawImage(photo,0,0,SIZE,SIZE)
    const pixels = guide.getImageData(0,0,SIZE,SIZE).data
    const r=zero(), g=zero(), b=zero()
    for (let i=0; i<N; i++) {
      r[i] = pixels[i*4]/255
      g[i] = pixels[i*4+1]/255
      b[i] = pixels[i*4+2]/255
    }
    const radius = 7
    const mean = a => box(a,radius)
    const mr=mean(r), mg=mean(g), mb=mean(b), mp=mean(prior)
    function covariance(x,y,mx,my) {
      const product = zero()
      for (let i=0; i<N; i++) product[i]=x[i]*y[i]
      const cov = mean(product)
      for (let i=0; i<N; i++) cov[i] -= mx[i]*my[i]
      return cov
    }
    const rr=covariance(r,r,mr,mr), gg=covariance(g,g,mg,mg), bb=covariance(b,b,mb,mb)
    const rg=covariance(r,g,mr,mg), rb=covariance(r,b,mr,mb), gb=covariance(g,b,mg,mb)
    const rp=covariance(r,prior,mr,mp), gp=covariance(g,prior,mg,mp), bp=covariance(b,prior,mb,mp)
    const a=zero(), c=zero(), d=zero(), k=zero()
    const eps = .0024
    for (let i=0; i<N; i++) {
      const R=rr[i]+eps, G=gg[i]+eps, B=bb[i]+eps
      const u=rg[i], v=rb[i], w=gb[i]
      const A=G*B-w*w, C=R*B-v*v, D=R*G-u*u
      const F=v*w-u*B, H=u*w-v*G, J=u*v-w*R
      const det=R*A+u*F+v*H
      a[i]=(A*rp[i]+F*gp[i]+H*bp[i])/det
      c[i]=(F*rp[i]+C*gp[i]+J*bp[i])/det
      d[i]=(H*rp[i]+J*gp[i]+D*bp[i])/det
      k[i]=mp[i]-a[i]*mr[i]-c[i]*mg[i]-d[i]*mb[i]
    }
    // Local foreground/background colours from high confidence seeds.
    // Their projection can recover a strand or reject a patch of old scenery.
    function colours(foreground) {
      const weights = zero()
      for (let i=0; i<N; i++) weights[i]=foreground ? smooth(clamp((prior[i]-.74)/.24)) : smooth(clamp((.26-prior[i])/.24))
      const density = box(weights,12)
      const channels = [r,g,b].map(channel=>{
        const weighted = zero()
        for (let i=0;i<N;i++) weighted[i]=weights[i]*channel[i]
        const avg = box(weighted,12)
        for (let i=0;i<N;i++) avg[i]/=Math.max(1e-6,density[i])
        return avg
      })
      return [...channels,density]
    }
    return [...[a,c,d,k].map(mean),...colours(true),...colours(false)]
  }

  function refine(photo,mask) {
    const scale = Math.min(1,1600/Math.max(photo.width,photo.height))
    const width=Math.max(1,Math.round(photo.width*scale)),height=Math.max(1,Math.round(photo.height*scale))
    const output = Portrait.canvas(width,height)
    const ctx = output.getContext('2d',{willReadFrequently:true})
    ctx.drawImage(photo,0,0,width,height)
    const pixels = ctx.getImageData(0,0,width,height)
    const rgb = pixels.data
    const prior = box(box(mask,2),2)
    const [a,c,d,k,fr,fg,fb,fd,brc,bgc,bbc,bd] = coefficients(photo,prior)
    for (let y=0; y<height; y++) {
      const py = Math.max(0,Math.min(SIZE-1,(y+.5)*SIZE/height-.5))
      const top = Math.floor(py), dy=py-top
      const next = Math.min(SIZE-1,top+1)
      for (let x=0; x<width; x++) {
        const px = Math.max(0,Math.min(SIZE-1,(x+.5)*SIZE/width-.5))
        const left = Math.floor(px), dx=px-left, right=Math.min(SIZE-1,left+1)
        const tl=top*SIZE+left,tr=top*SIZE+right,bl=next*SIZE+left,br=next*SIZE+right
        const i = (y*width+x)*4
        const read = channel => (channel[tl]*(1-dx)+channel[tr]*dx)*(1-dy) +
                                (channel[bl]*(1-dx)+channel[br]*dx)*dy
        const p = read(prior)
        let alpha
        if (p<=.025 || p>=.975) alpha = p<.5 ? 0 : 1
        else {
          const q = read(k) + (read(a)*rgb[i]+read(c)*rgb[i+1]+read(d)*rgb[i+2])/255
          const guided = .80*clamp(q) + .20*p
          const R=read(brc),G=read(bgc),B=read(bbc)
          const dR=read(fr)-R,dG=read(fg)-G,dB=read(fb)-B
          const contrast=dR*dR+dG*dG+dB*dB
          const weight = smooth(clamp((contrast-.022)/.09))*smooth(clamp((Math.min(read(fd),read(bd))-.05)/.15))
          const proj = clamp(((rgb[i]/255-R)*dR+(rgb[i+1]/255-G)*dG+(rgb[i+2]/255-B)*dB)/Math.max(1e-6,contrast))
          const mix = .48*weight
          const opacity = guided*(1-mix)+proj*mix
          const fringe = smooth(clamp((p-.025)/.14))
          alpha = smooth(clamp((opacity-.30)/.36))*fringe
          if (p>.78) alpha = Math.max(alpha,smooth((p-.78)/.195))
        }
        rgb[i+3]=Math.round(255*alpha)
      }
    }
    ctx.putImageData(pixels,0,0)
    return output
  }
  return refine
})()
