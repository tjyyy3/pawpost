/* A single 1800 × 1200 canvas composition feeds previews and lossless PNG exports. */
const Card = (() => {
  const W = 1800, H = 1200
  const cream = '#fffdf4', blue = '#173653', red = '#c53825'
  const places = {
    langkawi: {name: 'Langkawi', ink: '#014c57', script: '#b43222', lift: 0, size: 173},
    penang: {name: 'Penang', ink: '#a02b1d', script: '#173653', lift: 142, size: 193},
    highlands: {name: 'Cameron Highlands', ink: '#214736', script: '#9b2529', lift: 0, size: 132}
  }
  const images = new Map()
  const src = name => window.localPictures?.[name] ?? `assets/pictures/${name}.webp`

  function load(name) {
    if (!images.has(name)) {
      const image = new Image()
      image.src = src(name)
      images.set(name, image.decode().then(() => image))
    }
    return images.get(name)
  }

  function paw(ctx, x, y, scale, color) {
    ctx.save()
    ctx.translate(x, y)
    ctx.scale(scale, scale)
    ctx.fillStyle = color
    ctx.beginPath()
    ctx.moveTo(0,-3)
    ctx.bezierCurveTo(6,-3,13,6,11,10)
    ctx.bezierCurveTo(9,15,4,11,0,11)
    ctx.bezierCurveTo(-4,11,-9,15,-11,10)
    ctx.bezierCurveTo(-13,6,-6,-3,0,-3)
    ctx.fill()
    for (const [a,b,r] of [[-12,-4,-.5],[-4,-11,-.2],[4,-11,.2],[12,-4,.5]]) {
      ctx.beginPath()
      ctx.ellipse(a,b,3.2,5,r,0,Math.PI*2)
      ctx.fill()
    }
    ctx.restore()
  }

  function heart(ctx, x, y, size, color) {
    ctx.save()
    ctx.translate(x,y)
    ctx.scale(size / 28, size / 28)
    ctx.rotate(-.14)
    ctx.fillStyle = color
    ctx.beginPath()
    ctx.moveTo(0,12)
    ctx.bezierCurveTo(-24,-5,-10,-19,0,-8)
    ctx.bezierCurveTo(11,-20,23,-5,0,12)
    ctx.fill()
    ctx.restore()
  }

  function postmark(ctx, x, y, scale, ink = blue) {
    ctx.save()
    ctx.translate(x,y)
    ctx.rotate(-.22)
    ctx.scale(scale,scale)
    ctx.strokeStyle = ink
    ctx.fillStyle = ink
    ctx.globalAlpha = .8
    for (const radius of [85,78,48]) {
      ctx.beginPath()
      ctx.arc(0,0,radius,0,Math.PI*2)
      ctx.lineWidth = radius===85 ? 4 : 2
      ctx.stroke()
    }
    ctx.font = 'bold 19px "DM Sans"'
    ctx.textAlign = 'center'
    for (const [s,dir] of [['PAWPOST',1],['MALAYSIA',-1]]) {
      for (let i=0; i<s.length; i++) {
        ctx.save()
        ctx.rotate((i-(s.length-1)/2)*.3*dir)
        ctx.fillText(s[i],0,dir===1 ? -56 : 70)
        ctx.restore()
      }
    }
    for (const sx of [-63,63]) {
      ctx.beginPath()
      ctx.arc(sx,0,4.5,0,Math.PI*2)
      ctx.fill()
    }
    paw(ctx,0,4,1.95,ink)
    for (let i=0; i<4; i++) {
      const yy = i*13-25
      ctx.beginPath()
      ctx.moveTo(-185,yy)
      ctx.bezierCurveTo(-141,yy-16,-124,yy+17,-73,yy)
      ctx.lineWidth = 3.5
      ctx.stroke()
    }
    ctx.restore()
  }

  function fit(ctx, text, font, size, max) {
    ctx.font = font(size)
    const width = ctx.measureText(text).width
    if (width > max) ctx.font = font(size*max/width)
  }

  function title(ctx, location) {
    ctx.save()
    ctx.translate(109,151)
    ctx.rotate(-.065)
    ctx.lineJoin = 'round'
    ctx.fillStyle = location.script
    ctx.font = '700 80px Caveat'
    ctx.fillText('Greetings from', 15, -11)
    const lines = location.name === 'Cameron Highlands' ? ['Cameron','Highlands'] : [location.name]
    lines.forEach((word,i) => {
      const y = 22 + location.size*.71 + i*111
      fit(ctx, word, size => `900 ${size}px Fraunces`, location.size, 799)
      ctx.lineWidth = 14
      ctx.strokeStyle = cream
      ctx.strokeText(word,0,y)
      ctx.fillStyle = location.ink
      ctx.fillText(word,0,y)
    })
    ctx.restore()
  }


  function cover(ctx, photo, x, y, w, h, factor=1, dx=0, dy=0) {
    const scale = Math.max(w/photo.width, h/photo.height)*factor
    const width = photo.width*scale, height = photo.height*scale
    ctx.save()
    ctx.beginPath()
    ctx.rect(x,y,w,h)
    ctx.clip()
    ctx.drawImage(photo,x+(w-width)/2+dx,y+(h-height)/2+dy,width,height)
    ctx.restore()
  }

  function portrait(ctx, art) {
    const {photo, pet, box} = art.subject
    const {scale,x,y} = art.view
    if (!art.useMask || !pet) {
      ctx.save()
      ctx.translate(1295,608)
      ctx.rotate(.065)
      ctx.fillStyle = '#fffaf1'
      ctx.shadowColor = 'rgba(39,21,7,.25)'
      ctx.shadowBlur = 25
      ctx.shadowOffsetY = 10
      ctx.fillRect(-378,-391,756,805)
      ctx.shadowColor = 'transparent'
      const zoom = Math.max(1, scale)
      const fitScale = Math.max(714/photo.width, 757/photo.height)*zoom
      const limitX = Math.max(0, (photo.width * fitScale - 714)/2)
      const limitY = Math.max(0, (photo.height * fitScale - 757)/2)
      const clamp = (v,limit) => Math.max(-limit,Math.min(v,limit))
      cover(ctx,photo,-357,-370,714,757,zoom,clamp(x,limitX),clamp(y,limitY))
      ctx.restore()
      return
    }
    const fitSize = Math.min(924/(box.w*pet.width), 943/(box.h*pet.height))
    const w = fitSize * pet.width * scale, h = fitSize * pet.height * scale
    const px = 1298 - (box.x+box.w/2)*w + x
    const py = 1081 - (box.y+box.h)*h + y
    ctx.drawImage(pet,px,py,w,h)
  }

  function front(ctx, art) {
    const location = places[art.place]
    ctx.save()
    ctx.beginPath()
    ctx.rect(41,41,1718,1028)
    ctx.clip()
    const {scenery} = art
    if (location.lift) {
      ctx.drawImage(scenery,0,0,scenery.width,140,41,41,1718,location.lift+142)
      ctx.drawImage(scenery,0,140,scenery.width,scenery.height-140,41,41+location.lift+141,1718,1028-location.lift-141)
    } else ctx.drawImage(scenery,41,41,1718,1028)
    postmark(ctx,1655,138,.84,location.ink)
    portrait(ctx,art)
    title(ctx,location)
    ctx.restore()
    ctx.fillStyle = blue
    const name = art.name.trim() || 'Your friend'
    const sign = `With love, ${name}`
    fit(ctx,sign,s=>`700 ${s}px Caveat, "DM Sans", sans-serif`,76,1080)
    ctx.fillText(sign,73,1150)
    heart(ctx,105+ctx.measureText(sign).width,1128,45,red)
    ctx.font = '800 30px "DM Sans"'
    ctx.textAlign = 'right'
    ctx.letterSpacing = '6px'
    ctx.fillStyle = '#274555'
    ctx.fillText('MALAYSIA',1729,1149)
    ctx.letterSpacing = '0px'
    for (let i=0;i<3;i++) {
      ctx.fillStyle = i===1 ? '#315171' : red
      ctx.beginPath()
      const x = 1366+i*29
      ctx.moveTo(x,1120)
      ctx.lineTo(x+18,1120)
      ctx.lineTo(x+4,1151)
      ctx.lineTo(x-14,1151)
      ctx.fill()
    }
  }

  function linesOf(ctx,text,width) {
    const lines = []
    for (const para of text.split('\n')) {
      let line = ''
      for (const part of para.split(/(\s+)/)) {
        if (ctx.measureText(line+part).width > width && line.trim()) {
          lines.push(line.trimEnd())
          line = ''
        }
        for (const ch of part) {
          if (ctx.measureText(line+ch).width > width) {
            lines.push(line)
            line = ''
          }
          if (line || ch.trim()) line += ch
        }
      }
      lines.push(line.trimEnd())
    }
    return lines
  }

  function back(ctx, art) {
    ctx.save()
    ctx.translate(W/2,H/2)
    ctx.strokeStyle = '#fdf9ee'
    ctx.lineWidth = 23
    ctx.strokeRect(-870,-570,1740,1140)
    for (let i=0;i<2;i++) {
      ctx.strokeStyle = i===0 ? red : '#24567c'
      ctx.lineWidth = 22
      ctx.setLineDash([67,66])
      ctx.lineDashOffset = i*66
      ctx.strokeRect(-864,-564,1728,1128)
    }
    ctx.restore()
    ctx.strokeStyle = '#c5ba9d'
    ctx.lineWidth = 2
    ctx.beginPath()
    ctx.moveTo(1048,224)
    ctx.lineTo(1048,1055)
    ctx.stroke()
    ctx.fillStyle = blue
    ctx.font = '850 74px Fraunces'
    ctx.fillText('Pawpost',126,177)
    heart(ctx,482,139,59,red)
    ctx.fillStyle = '#345873'
    const text = art.note.trim().replace(/\n{3,}/g,'\n\n') || 'Thinking of you!'
    let size = 84, lines
    do {
      ctx.font = `700 ${size}px Caveat, "DM Sans", sans-serif`
      lines = linesOf(ctx, text, 835)
      if (lines.length > 19 && size <= 28) lines = linesOf(ctx, text.replace(/\s+/gu,' '),835)
      if (lines.length*size*1.12 <= 632) break
      size -= 2
    } while (size >= 26)
    lines.forEach((line,i)=>ctx.fillText(line,128,311+i*size*1.12,836))
    const signature = 'With love, '+(art.name.trim() || 'Your friend')
    fit(ctx,signature,s=>`700 ${s}px Caveat, "DM Sans", sans-serif`,83,809)
    ctx.fillText(signature,126,1031)
    ctx.save()
    ctx.translate(1515,271)
    ctx.rotate(.075)
    ctx.fillStyle = '#ead8ab'
    ctx.fillRect(-127,-155,254,310)
    ctx.strokeStyle = cream
    ctx.setLineDash([1,21])
    ctx.lineCap = 'round'
    ctx.lineWidth = 12
    ctx.strokeRect(-127,-155,254,310)
    ctx.fillStyle = blue
    ctx.fillRect(-110,-136,220,272)
    cover(ctx,art.subject.photo,-102,-128,204,210)
    ctx.fillStyle = cream
    ctx.font = 'bold 23px "DM Sans"'
    ctx.textAlign = 'center'
    ctx.fillText('PAWPOST · MY',0,117)
    ctx.restore()
    postmark(ctx,1388,394,1.32)
    ctx.fillStyle = blue
    ctx.font = 'bold 32px "DM Sans"'
    ctx.fillText('TO',1150,640)
    ctx.lineWidth = 2
    for (let y of [768,876,984]) {
      ctx.beginPath()
      ctx.moveTo(1150,y)
      ctx.lineTo(1650,y)
      ctx.stroke()
    }
    fit(ctx,art.to || 'My favourite human',s=>`700 ${s}px Caveat, "DM Sans", sans-serif`,65,486)
    ctx.fillStyle = '#345873'
    ctx.fillText(art.to || 'My favourite human',1153,737)
    ctx.font = '600 27px "DM Sans"'
    ctx.fillStyle = '#5c6c73'
    ctx.fillText(places[art.place].name+'  /  Malaysia',1153,1053)
  }

  function draw(canvas, art, side) {
    if (!art.subject || !art.scenery) return
    const ctx = canvas.getContext('2d')
    ctx.save()
    ctx.scale(canvas.width/W,canvas.height/H)
    ctx.fillStyle = cream
    ctx.fillRect(0,0,W,H)
    ctx.imageSmoothingQuality = 'high'
    if (side==='back') back(ctx,art)
    else front(ctx,art)
    ctx.restore()
  }

  function exportSide(art,side) {
    const output = Portrait.canvas(W,H)
    draw(output,art,side)
    return new Promise((resolve,reject)=>output.toBlob(b=>b ? resolve(b) : reject(new Error('Could not encode image.')), 'image/png'))
  }

  return {W, H, places, src, load, draw, exportSide}
})()
