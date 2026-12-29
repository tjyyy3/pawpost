/* All controls work on a draft. Closing the dialog discards unapplied strokes. */
(() => {
  const dialog = $('adjust')
  const preview = $('adjustView')
  const edit = $('brushView')
  let draft, backup, painting, erase, start, modified
  let undo = []

  function clone(canvas) {
    const copy = Portrait.canvas(canvas.width,canvas.height)
    copy.getContext('2d',{willReadFrequently:true}).drawImage(canvas,0,0)
    return copy
  }

  function previewDraft() {
    if (painting) {
      const ctx = edit.getContext('2d')
      ctx.fillStyle = '#cce2d8'
      ctx.fillRect(0,0,edit.width,edit.height)
      ctx.globalAlpha = .23
      ctx.drawImage(draft.subject.photo,0,0,edit.width,edit.height)
      ctx.globalAlpha = 1
      const composite = Portrait.canvas(edit.width,edit.height)
      const cut = composite.getContext('2d')
      cut.drawImage(draft.subject.photo,0,0,edit.width,edit.height)
      cut.globalCompositeOperation = 'destination-in'
      cut.drawImage(draft.subject.alpha,0,0,edit.width,edit.height)
      ctx.drawImage(composite,0,0)
      $('undoBrush').disabled = !undo.length
    } else Card.draw(preview,draft,'front')
  }

  function slide() {
    draft.view = {x:Number($('panX').value),y:Number($('panY').value),scale:Number($('zoom').value)/100}
    previewDraft()
  }
  function controls() {
    $('zoom').min = draft.useMask?70:100
    $('zoom').value = Math.round(100*draft.view.scale)
    $('panX').value = draft.view.x
    $('panY').value = draft.view.y
    checked($('maskMode'),draft.useMask)
    checked($('photoMode'),!draft.useMask)
    $('maskMode').disabled = !draft.subject.eligible
    $('editMask').hidden = !draft.useMask
    preview.hidden = $('moveTools').hidden = painting
    edit.hidden = $('brushTools').hidden = !painting
    set('editMask',painting?'See layout':'Refine edges')
    set('adjustHelp',painting?'Paint to restore or erase. Faded areas are hidden on the card.'
      :draft.useMask?'Drag to move the portrait, or use the sliders.':'Zoom in to pan the original photo inside its frame.')
    $('resetPosition').textContent = painting?'Reset edges':'Reset'
    slide()
  }
  function brushMode(remove) {
    erase = remove
    checked($('restoreBrush'),!erase)
    checked($('eraseBrush'),erase)
  }
  function updateSubject() {
    if (!modified) return
    const alpha = draft.subject.alpha
    const thumb = Portrait.canvas(320,320).getContext('2d')
    thumb.drawImage(alpha,0,0,320,320)
    const rgba = thumb.getImageData(0,0,320,320).data
    const binary = new Float32Array(320*320)
    for (let i=0;i<binary.length;i++) binary[i] = rgba[i*4+3]/255
    const {box} = Portrait.measure(binary,draft.subject.photo.width,draft.subject.photo.height)
    if (box.w>.015 && box.h>.015) {
      draft.subject.box = box
      draft.subject.pet = Portrait.cutout(draft.subject.photo,alpha)
    } else draft.useMask = false
  }

  function open() {
    if (!art.subject) return
    draft = {...art,view:{...art.view},subject:{...art.subject}}
    painting = false
    modified = false
    undo = []
    start = undefined
    brushMode(false)
    if (draft.subject.alpha) {
      backup = draft.subject.alpha
      draft.subject.alpha = clone(backup)
    }
    const photo = draft.subject.photo
    const factor = 720/Math.max(photo.width,photo.height)
    edit.width = Math.max(1,Math.round(photo.width*factor))
    edit.height = Math.max(1,Math.round(photo.height*factor))
    dialog.showModal()
    controls()
  }

  function point(event) {
    const r = edit.getBoundingClientRect()
    return [(event.clientX-r.left)/r.width*320,(event.clientY-r.top)/r.height*320]
  }
  function paint(event) {
    const next = point(event)
    const ctx = draft.subject.alpha.getContext('2d')
    ctx.setTransform(ctx.canvas.width/320,0,0,ctx.canvas.height/320,0,0)
    ctx.globalCompositeOperation = erase?'destination-out':'source-over'
    ctx.strokeStyle = '#000'
    ctx.lineWidth = Number($('brushSize').value)
    ctx.lineCap = 'round'
    ctx.beginPath()
    ctx.moveTo(...start)
    ctx.lineTo(next[0]+.001,next[1])
    ctx.stroke()
    start = next
    modified = true
    previewDraft()
  }

  $('adjustBtn').onclick = $('review').onclick = open
  for (const id of ['zoom','panX','panY']) $(id).oninput = slide
  for (const id of ['maskMode','photoMode']) $(id).onclick = () => {
    if (painting) updateSubject()
    painting = false
    draft.useMask = id==='maskMode'
    draft.view = centered()
    controls()
  }

  $('editMask').onclick = () => {
    if (painting) updateSubject()
    painting = !painting
    controls()
  }
  $('resetPosition').onclick = () => {
    if (painting) {
      undo = []
      draft.subject.alpha = clone(backup)
      modified = true
    } else draft.view = centered()
    controls()
  }
  $('eraseBrush').onclick = () => brushMode(true)
  $('restoreBrush').onclick = () => brushMode(false)
  $('undoBrush').onclick = () => {
    if (undo.length) draft.subject.alpha = undo.pop()
    previewDraft()
  }
  edit.onpointerdown = event => {
    if (!event.isPrimary) return
    edit.setPointerCapture(event.pointerId)
    if (undo.length>=8) undo.shift()
    undo.push(clone(draft.subject.alpha))
    start = point(event)
    paint(event)
  }
  edit.onpointermove = event => {
    if (edit.hasPointerCapture(event.pointerId)) paint(event)
  }
  preview.onpointerdown = event => {
    if (!event.isPrimary) return
    preview.setPointerCapture(event.pointerId)
    start = {x:event.clientX,y:event.clientY,view:draft.view}
  }
  preview.onpointermove = event => {
    if (!preview.hasPointerCapture(event.pointerId)) return
    const ratio = Card.W / preview.getBoundingClientRect().width
    $('panX').value = start.view.x+(event.clientX-start.x)*ratio
    $('panY').value = start.view.y+(event.clientY-start.y)*ratio
    slide()
  }
  $('apply').onclick = () => {
    updateSubject()
    Object.assign(art,draft)
    dialog.close()
    showSide('front')
    $('warning').hidden = true
    draw()
  }
  dialog.onclose = () => {
    draft = backup = start = undefined
    undo = []
  }
})()
