'use strict'

const $ = id => document.getElementById(id)
const all = selector => [...document.querySelectorAll(selector)]
const names = {milo:'Milo', pippin:'Pippin', bean:'Bean'}
const causes = Object.fromEntries(Object.entries(Drive.catalogue).map(([id,item])=>[id,item.name]))
const query = new URLSearchParams(location.search)
const validPlace = Object.hasOwn(Card.places, query.get('place')) ? query.get('place') : 'langkawi'
const defaultFund = Object.hasOwn(causes,query.get('fund')) ? query.get('fund') : 'meals'
const centered = () => ({x:0, y:0, scale:1})
const art = {place:validPlace, occasion:'travel', name:'Milo', note:$('note').value, to:'', view:centered(), useMask:true}
let side = 'front', activePanel = 'editor', requestID = 0, locationID = 0, noticeTimer
let retryPhoto
let activeDrive = Drive.read(Object.fromEntries(query))
let loadingPlace = false
let changing = false, downloading, sample = 'milo'
let fastVersion, fineVersion, refining = false
const funds = () => document.querySelector('input[name="fund"]:checked').value
const motion = matchMedia('(prefers-reduced-motion: reduce)')
const money = cents => 'RM '+(cents/100).toFixed(2)
const feeFor = Drive.fee
const checked = (button, on) => button.setAttribute('aria-pressed',String(on))
const set = (id, text) => { $(id).textContent = text }

function notify(text) {
  clearTimeout(noticeTimer)
  set('toast',text)
  $('toast').hidden = false
  noticeTimer = setTimeout(()=>$('toast').hidden = true, 3600)
}

function draw() {
  const canvas=$('postcard')
  const [width,height]=Card.sizes[side]
  if (canvas.width!==width || canvas.height!==height) {
    canvas.width=width
    canvas.height=height
  }
  Card.draw(canvas,art,side)
  const who=art.name || 'Your pet'
  const place=Card.places[art.place].name
  const alt=side==='back' ? `To ${art.to || 'my favourite human'}. ${art.note} With love, ${who}.`
    : `${GiftSet.labels[side]} of ${who} in ${place}, Malaysia. ${Card.occasions[art.occasion].label}. ${art.useMask ? 'Cutout' : 'Framed photo'}.`
  canvas.setAttribute('aria-label',alt)
}

function previewSet() {
  $('setPreview').replaceChildren(...Object.entries(GiftSet.labels).map(([face,label])=>{
    const button=buttonWith(label,()=>{
      showSide(face)
      if (innerWidth<=900) $('board').scrollIntoView({block:'start'})
    })
    button.dataset.preview=face
    checked(button,side===face)
    const [w,h]=Card.sizes[face]
    const thumb=Portrait.canvas(Math.round(240*w/h),240)
    thumb.setAttribute('aria-hidden','true')
    Card.draw(thumb,art,face)
    button.prepend(thumb)
    return button
  }))
}

function showSide(next) {
  if (next === side) return
  side = next
  const paper = $('paper')
  paper.classList.toggle('turned',side==='back')
  paper.dataset.format=side
  for (const b of all('[data-preview]')) checked(b,b.dataset.preview===side)
  for (const button of all('[data-side]')) checked(button,button.dataset.side===side)
  if (!motion.matches) {
    paper.getAnimations().forEach(a=>a.cancel())
    const turn = side==='back' ? 1 : -1
    paper.animate([
      {transform:`rotateY(${turn*86}deg) rotate(0) scale(.96)`},
      {transform:getComputedStyle(paper).transform}
    ], {duration:315,easing:'cubic-bezier(.14,.72,.21,1)'})
  }
  draw()
}

function readiness() {
  const ready = Boolean(art.subject && art.scenery && !changing && !refining && !loadingPlace)
  $('freeFront').disabled = !ready
  $('inviteEditor').disabled = !ready
  $('give').disabled = !ready
  $('adjustBtn').disabled = !ready
  $('busy').hidden = ready || !!$('photoError').textContent && !changing
}

async function changePlace(place) {
  const id=++locationID
  loadingPlace=true
  if (!changing && !refining) set('busyText','Loading illustration…')
  readiness()
  try {
    const image=await Card.load(place)
    if (id!==locationID) return
    art.place=place
    art.scenery=image
    for (const b of all('[data-place]')) checked(b,b.dataset.place===place)
    if(side==='back') showSide('front')
    draw()
  } finally {
    if (id===locationID) {
      loadingPlace=false
      readiness()
    }
  }
}

function photoError(message) {
  set('photoError',message)
  $('photoError').hidden = !message
}

function updateWarning(subject) {
  const model = subject.fine ? window.DETAIL_MODEL : window.CHECK_MODEL
  const needsReview = !subject.skipped && (!subject.eligible || (model && subject.risk != null && subject.risk >= model.threshold))
  $('warning').hidden = !needsReview
  if (needsReview) {
    const text = subject.unavailable ? 'Automatic cutout is unavailable. Your original photo is in a frame.'
      : !subject.eligible ? 'No clear subject found. Try a closer photo of one pet or keep the framed original.'
      : subject.fine || sample ? 'Check the ears and paws. You can fix the edges or use the original.'
      : 'Quick may have missed part of your pet. Try Fine fur or check the outline.'
    set('warningText', text)
  }
}

function syncName(name) {
  if ($('petName').value!==name) $('petName').value = name
  art.name = name.trim()
  set('nameCount',`${name.length} / 28`)
}

function fineActions() {
  $('fineControls').hidden = Boolean(sample) || activePanel!=='editor' || !art.subject || changing || Boolean(retryPhoto)
  $('retryQuick').hidden = !retryPhoto || changing
  set('enhance',refining?'Cancel':art.subject?.fine?'Use quick':fineVersion?'Use fine fur':'Refine fur')
  set('fineHelp',refining?'Keep this tab open. You can cancel at any time.':art.subject?.fine?
    'Fine detail applied. Compare with the quick cutout.':
    fineVersion?'Switch between both versions locally.':window.localEngine?
    'Try a more detailed cutout on this device.':'Optional 92 MB download. May take a few minutes. You can switch back.')
}

async function enhance() {
  if (refining) { Fur.cancel(); return }
  if (changing || sample || !art.subject) return
  const id = requestID
  const subject=art.subject
  try {
    if (subject.fine) {
      fineVersion=subject
      art.subject=fastVersion
    } else {
      fastVersion=subject
      if (!fineVersion) {
        refining=true
        set('busyText','Loading fine detail…')
        fineActions()
        readiness()
        const result=await Fur.refine(subject.photo,text=>set('busyText',text))
        if (id!==requestID) return
        fineVersion=result
      }
      art.subject=fineVersion
    }
    art.useMask=art.subject.eligible
    showSide('front')
    draw()
    updateWarning(art.subject)
  } catch (error) {
    if (error.name!=='AbortError') notify('Could not refine the outline. Your first version is still available.')
  } finally {
    refining=false
    fineActions()
    readiness()
  }
}

async function choosePhoto(input) {
  const builtIn = typeof input === 'string'
  if (!builtIn && (!input || !['image/jpeg','image/png','image/webp'].includes(input.type) || input.size>15*1024*1024 || !input.size)) {
    photoError('Choose a JPG, PNG or WebP image up to 15 MB.')
    return
  }
  const id = ++requestID
  Fur.cancel()
  Portrait.cancel()
  $('quickWait').hidden=true
  $('quickLoad').removeAttribute('value')
  changing = true
  $('freeExtras').hidden = true
  fineActions()
  photoError('')
  $('warning').hidden = true
  set('busyText','Preparing portrait…')
  readiness()
  let bitmap
  try {
    bitmap = builtIn ? await Card.load(input) : await createImageBitmap(input,{imageOrientation:'from-image'})
    if (id!==requestID) return
    if (Math.min(bitmap.width,bitmap.height) < 64 || bitmap.width*bitmap.height>50000000) {
      photoError('Use a photo at least 64 pixels on each side and under 50 megapixels.')
      return
    }
    const photo = Portrait.prepare(bitmap)
    retryPhoto=undefined
    if (!builtIn) {
      if (sample) syncName('')
      sample=null
      for (const button of all('[data-pet]')) checked(button,false)
      art.subject={photo,eligible:false}
      art.useMask=false
      art.view=centered()
      fastVersion=fineVersion=undefined
      showSide('front')
      draw()
      set('quickLabel','Preparing the cutout…')
      $('quickWait').hidden=false
    }
    const progress=percent=>{
      if (id!==requestID) return
      const text=percent===100?'Cutting out your pet…':`Loading cutout · ${percent}%`
      set('quickLabel',text)
      set('busyText',text)
      $('quickLoad').value=percent
    }
    set('busyText','Cutting out your pet…')
    let result
    try {
      result = builtIn && window.PAW_FUR?.[input] && typeof DecompressionStream!=='undefined'
        ? await Fur.sample(photo,input)
        : await Portrait.extract(photo, builtIn ? window.PAW_EXAMPLES?.[input] : null, progress)
      if (!builtIn) $('firstUse').hidden=true
    } catch (error) {
      if (id!==requestID) return
      const skipped=error.name==='AbortError'
      if (!skipped) console.warn('Local cutout unavailable',error.message)
      result = {photo,eligible:false,unavailable:!skipped,skipped}
      if (!builtIn) retryPhoto=input
    }
    if (id!==requestID) return
    art.subject = result
    fastVersion = fineVersion = undefined
    art.view = centered()
    art.useMask = result.eligible
    if (builtIn) syncName(names[input])
    else if (sample) syncName('')
    sample = builtIn ? input : null
    for (const button of all('[data-pet]')) checked(button,button.dataset.pet===sample)
    updateWarning(result)
    showSide('front')
    draw()
  } catch (error) {
    if (id===requestID) photoError('This picture could not be opened. Please try a different JPG, PNG or WebP.')
  } finally {
    if (!builtIn) bitmap?.close()
    if (id===requestID) {
      changing = false
      $('quickWait').hidden=true
      fineActions()
      if ($('photoError').textContent && art.subject) updateWarning(art.subject)
      readiness()
    }
  }
}

function panel(next) {
  activePanel = next
  fineActions()
  for (const name of ['editor','checkout','finish']) $(name).hidden = name!==next
  $('adjustBtn').hidden = next!=='editor'
  $('warning').hidden = true
  if (next==='editor') updateWarning(art.subject)
  if (next==='checkout') previewSet()
  $('toast').hidden=true
  $(next).querySelector('h1').focus({preventScroll:true})
  if (innerWidth<=900) $(next).scrollIntoView({block:'start'})
  else if ($('studio').getBoundingClientRect().top<0) $('main').scrollIntoView({block:'start'})
}

function publicSettings(fund) {
  if (activeDrive?.fund===fund) return activeDrive
  const {qty,price}=Drive.catalogue[fund]
  return {id:'DEMO-'+fund.toUpperCase(),fund,place:art.place,qty,unit:price}
}

function estimate() {
  const amount = document.querySelector('input[name="amount"]:checked').value
  const custom = amount==='other'
  $('customWrap').hidden = !custom
  const cents = Math.round(100*Number(custom?$('customAmount').value:amount))
  const valid = cents>=500 && cents<=50000 && (!custom || $('customAmount').validity.valid)
  const fee = feeFor(cents)
  set('fee',valid?money(fee):'—')
  set('causeName',`To ${causes[funds()]}`)
  set('net',valid?money(cents-fee):'—')
  set('payLabel',valid?`Simulate ${money(cents)} gift`:'Enter RM 5 to RM 500')
  $('confirm').disabled = !valid
  return valid ? {cents,fee,fund:funds()} : null
}

function download(file, label) {
  const anchor = document.createElement('a')
  const url = URL.createObjectURL(file)
  anchor.href = url
  anchor.download = `Pawpost-${label}.${file.type==='application/zip'?'zip':'png'}`
  anchor.click()
  setTimeout(()=>URL.revokeObjectURL(url),30000)
}

async function freeFront() {
  if (activePanel==='checkout') panel('editor')
  showSide('front')
  $('freeFront').disabled=true
  try {
    const file=await Card.exportSide(art,'front',[1200,800])
    download(file,art.place+'-free-front')
    $('freeExtras').hidden=false
    notify('Free front ready. Your note stays private.')
  } catch {
    notify('The front could not be saved. Try a smaller photo.')
  } finally {
    readiness()
  }
}

async function saveSet(set,button) {
  button.disabled=true
  try {
    download(await GiftSet.archive(set),set.place+'-gift-set')
  } catch {
    notify('The ZIP could not be prepared. Download each PNG instead.')
  } finally { button.disabled=false }
}

async function complete() {
  const gift = estimate()
  if (!gift) return
  $('confirm').disabled = $('editCard').disabled = $('skipGift').disabled = true
  $('checkout').querySelectorAll('fieldset').forEach(el=>el.disabled=true)
  set('payLabel','Preparing your files…')
  try {
    const files = {place:art.place,fund:gift.fund}
    for (const face of Object.keys(GiftSet.labels)) files[face]=await Card.exportSide(art,face)
    downloading=files
    set('finishedGift',`From ${money(gift.cents)}, ${money(gift.cents-gift.fee)} would reach ${causes[gift.fund]} after estimated fees.`)
    set('saveGreeting',art.to ? `Save both sides together for ${art.to}` : 'Save both sides in one image')
    $('keep').disabled = false
    $('keep').querySelector('span').textContent = 'Save on device'
    $('pass').querySelector('span').textContent = supportsSharing(files.front) ? 'Share front' :
      navigator.clipboard?.write && window.ClipboardItem ? 'Copy front' : 'Save front'
    set('shareHint','Card 1800 × 1200 · Wallpaper 1080 × 1920 · Stamp 1080 × 1080')
    showSide('front')
    panel('finish')
  } catch (error) {
    notify('Export failed. Please try a smaller image or another browser.')
  } finally {
    $('editCard').disabled = $('skipGift').disabled = false
    $('checkout').querySelectorAll('fieldset').forEach(el=>el.disabled=false)
    estimate()
  }
}

function supportsSharing(blob) {
  return Boolean(navigator.canShare?.({files:[new File([blob],'Pawpost.png',{type:'image/png'})]}))
}
async function share() {
  const {front,place,fund} = downloading
  try {
    if (supportsSharing(front)) {
      const story = Drive.link(publicSettings(fund))
      const data = {title:'Pawpost',files:[new File([front],'Pawpost.png',{type:'image/png'})]}
      if (story.protocol==='https:') data.text = `Make a rescue postcard (demo) ${story.href}`
      await navigator.share(data)
    } else if (navigator.clipboard?.write && window.ClipboardItem) {
      await navigator.clipboard.write([new ClipboardItem({'image/png':front})])
      notify('Front copied. Your note stays private.')
    } else download(front,place+'-front')
  } catch (error) {
    if (error.name!=='AbortError') notify('Sharing unavailable. Download the front and share it from your photos.')
  }
}

/* Only explicit saves store the finished PNGs on the device. */
let library
function cards(mode='readonly', action='getAll', value) {
  library ??= new Promise((resolve,reject)=>{
    const open = indexedDB.open('pawpost-local',1)
    open.onupgradeneeded = () => open.result.createObjectStore('cards',{keyPath:'id',autoIncrement:true})
    open.onsuccess = () => resolve(open.result)
    open.onerror = () => reject(open.error)
  })
  return library.then(db=>new Promise((resolve,reject)=>{
    const tx = db.transaction('cards',mode)
    const store = tx.objectStore('cards')
    const cmd = value===undefined ? store[action]() : store[action](value)
    tx.oncomplete = () => resolve(cmd.result)
    tx.onabort = () => reject(tx.error)
  }))
}

async function refreshCount() {
  const total = await cards('readonly','count')
  set('savedCount',total)
  $('savedCount').hidden = !total
}
async function keep() {
  $('keep').disabled = true
  try {
    await cards('readwrite','add',downloading)
    $('keep').querySelector('span').textContent = 'Saved'
    await refreshCount()
    notify('Your gift set is saved in this browser.')
  } catch {
    $('keep').disabled = false
    notify('Device storage unavailable. Download the PNGs to keep them.')
  }
}

let previews = []
function releasePreviews() {
  previews.forEach(url=>URL.revokeObjectURL(url))
  previews = []
}
function buttonWith(text, handler) {
  const b = document.createElement('button')
  b.textContent = text
  b.onclick = handler
  return b
}

async function collection() {
  const body = $('infoBody')
  releasePreviews()
  body.textContent = 'Opening local collection…'
  try {
    const rows = await cards()
    if (!$('info').open || $('infoTitle').textContent!=='Saved cards') return
    body.textContent = rows.length ? 'Saved on this device. Pick a PNG or download the gift set.' : 'Nothing saved yet. After a demo gift, choose “Save on device” to keep both sides here.'
    for (const row of rows.reverse()) {
      const section = document.createElement('article')
      section.className = 'saved-row'
      const img = document.createElement('img')
      img.src = URL.createObjectURL(row.front)
      previews.push(img.src)
      img.alt = 'Your '+Card.places[row.place].name+' postcard'
      const actions = document.createElement('div')
      const remove = buttonWith('Remove',async()=>{
        if (remove.textContent==='Remove') {
          remove.textContent = 'Confirm removal'
          return
        }
        try {
          await cards('readwrite','delete',row.id)
          await refreshCount()
          await collection()
        } catch { remove.textContent = 'Try again' }
      })
      remove.className = 'remove'
      actions.append(buttonWith('Front PNG',()=>download(row.front,row.place+'-front')),buttonWith('Back PNG',()=>download(row.back,row.place+'-back')))
      if (row.phone && row.stamp) {
        const zip=buttonWith('Gift set · ZIP',()=>saveSet(row,zip))
        actions.append(zip)
      }
      actions.append(remove)
      section.append(img,actions)
      body.append(section)
    }
  } catch { body.textContent = 'Browser storage is unavailable. Download your PNGs directly after the demo instead.' }
}

function forecast() {
  const values = ['gifts','giftSize','hosting'].map(id=>{
    $(id).nextElementSibling.value = $(id).value
    return Number($(id).value)
  })
  const [gifts,amount,hosting] = values
  const gross = gifts*amount*100, fee = gifts*feeFor(amount*100)
  const rows = [['Simulated gross',gross],['Processing fees',fee],['Hosting + inference',hosting*100],['After costs',gross-fee-hosting*100]]
  $('forecast').replaceChildren(...rows.map(([label,value])=>{
    const line = document.createElement('div')
    const title = document.createElement('span')
    title.textContent = label
    const price = document.createElement('strong')
    price.textContent = money(value)
    line.append(title,price)
    return line
  }))
}

function openInfo(id) {
  const titles = {collection:'Saved cards',guide:'How it works',model:'Model & costs',about:'About Pawpost',impact:'Where it goes'}
  set('infoTitle',titles[id])
  $('infoBody').replaceChildren()
  if ($(id)) $('infoBody').append($(id).content.cloneNode(true))
  $('info').showModal()
  if (id==='collection') collection()
  if (id==='model') {
    for (const model of [window.CHECK_MODEL,window.DETAIL_MODEL]) if (model?.evidence) {
      const evidence = document.createElement('p')
      evidence.textContent = model.evidence
      $('evidence').append(evidence)
    }
    for (const input of all('.simulation input')) input.oninput = forecast
    forecast()
  }
}

function initStudio() {
  for (const [id,item] of Object.entries(Card.occasions)) $('occasion').add(new Option(item.label,id))
  for (const [id,place] of Object.entries(Card.places)) {
    const btn=document.createElement('button')
    btn.dataset.place=id
    checked(btn,id===validPlace)
    const thumb=document.createElement('span')
    thumb.className='thumb'
    const image=new Image()
    image.alt=''
    image.src=window.localThumbs?.[id] ?? `assets/thumbs/${id}.webp`
    thumb.append(image)
    btn.append(thumb,id==='highlands'?'Highlands':place.name)
    $('locations').append(btn)
    $('scene').add(new Option(place.name,id))
  }
  for (const b of all('[data-side]')) b.onclick = () => showSide(b.dataset.side)
  for (const b of all('[data-pet]')) b.onclick = () => choosePhoto(b.dataset.pet)
  for (const b of all('[data-open]')) b.onclick = () => openInfo(b.dataset.open)
  for (const b of all('[data-close]')) b.onclick = () => b.closest('dialog').close()
  for (const b of all('[data-place]')) b.onclick = () => changePlace(b.dataset.place).catch(()=>notify('Destination unavailable. Please try again.'))
  for (const b of all('input[name="fund"]')) b.checked = b.value===defaultFund
  $('info').onclose = releasePreviews
  $('enhance').onclick = enhance
  $('firstUse').hidden=Boolean(window.localEngine)
  $('frameNow').onclick=Portrait.cancel
  $('retryQuick').onclick=()=>choosePhoto(retryPhoto)
  $('pickPhoto').onclick = () => $('uploadInput').click()
  $('uploadInput').onchange = e => {
    if (e.target.files[0]) choosePhoto(e.target.files[0])
    e.target.value = ''
  }
  $('flipBtn').onclick = () => showSide(side==='front'?'back':'front')
  $('petName').oninput = e => {syncName(e.target.value); draw()}
  const syncNote = () => {
    art.to = $('recipient').value.trim()
    art.note = $('note').value
    set('noteCount',art.note.length+' / 160')
    $('useGreeting').hidden = art.note===Card.occasions[art.occasion].note
    draw()
  }
  syncNote()
  $('occasion').onchange=()=>{
    const wasDefault=art.note===Card.occasions[art.occasion].note
    art.occasion=$('occasion').value
    if (wasDefault) $('note').value=Card.occasions[art.occasion].note
    showSide('front')
    syncNote()
  }
  $('useGreeting').onclick=()=>{
    $('note').value=Card.occasions[art.occasion].note
    showSide('back')
    syncNote()
    $('note').focus()
  }
  for (const id of ['recipient','note']) {
    $(id).oninput = syncNote
    $(id).onfocus = () => showSide('back')
  }
  $('message').ontoggle = () => {
    showSide($('message').open?'back':'front')
    if ($('message').open) {
      set('messageTitle','Edit your note')
      if (innerWidth<=900) $('board').scrollIntoView({block:'start'})
    }
  }
  $('doneNote').onclick = () => {
    $('message').open = false
    $('message').querySelector('summary').focus({preventScroll:true})
  }
  const hint = document.querySelector('.drop-hint')
  for (const type of ['dragover','drop']) window.addEventListener(type,e=>{
    if (!e.dataTransfer.types.includes('Files')) return
    e.preventDefault()
    if (activePanel!=='editor' || document.querySelector('dialog[open]')) return
    hint.hidden = type==='drop'
    if (type==='drop') choosePhoto(e.dataTransfer.files[0])
  })
  window.addEventListener('dragleave',e=>{if (!e.relatedTarget) hint.hidden = true})
  $('freeFront').onclick = $('skipGift').onclick = freeFront
  $('give').onclick = () => {
    estimate()
    panel('checkout')
  }
  $('editCard').onclick = $('again').onclick = () => panel('editor')
  $('confirm').onclick = complete
  $('downloadSet').onclick = () => saveSet(downloading,$('downloadSet'))
  $('saveGreeting').onclick = async()=>{
    $('saveGreeting').disabled = true
    try {
      const file = await GiftSet.greeting(downloading)
      download(file,downloading.place+'-private-greeting')
    } catch {
      notify('Could not combine the two sides. Download the front and back separately.')
    } finally { $('saveGreeting').disabled = false }
  }
  for (const face of Object.keys(GiftSet.labels)) {
    const id='download'+face[0].toUpperCase()+face.slice(1)
    $(id).onclick=()=>download(downloading[face],downloading.place+'-'+face)
  }
  $('pass').onclick = share
  $('keep').onclick = keep
  refreshCount().catch(()=>$('savedCount').hidden = true)
  changePlace(validPlace).catch(()=>photoError('Could not load postcard artwork. Reload the full app.'))
  choosePhoto('milo')
  Promise.all([document.fonts.load('900 120px Fraunces'),document.fonts.load('700 76px Caveat'),document.fonts.load('700 19px "DM Sans"')]).then(draw)
}

initStudio()
