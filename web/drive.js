/* Campaign links carry a budget, never a photo, a transfer or a claimed balance. */
(() => {
  const studio = $('main')
  const section = $('drives')
  const button = $('driveLink')
  const fields = ['driveID','driveFund','quantity','unitCost','scene']
  const publicDrive = Drive.read(Object.fromEntries(query))
  let active = publicDrive
  let report, settings
  const eventName = record => Drive.catalogue[record.fund]

  function paintQR(ctx,url,x,y,max) {
    const qr = qrcode(0,'M')
    qr.addData(url)
    qr.make()
    const n=qr.getModuleCount()
    const square=Math.floor(max/(n+8)), span=square*(n+8)
    ctx.fillStyle='#fff'
    ctx.fillRect(x,y,span,span)
    ctx.fillStyle='#0c243b'
    for(let r=0;r<n;r++) for(let c=0;c<n;c++) if(qr.isDark(r,c))
      ctx.fillRect(x+(c+4)*square,y+(r+4)*square,square,square)
  }

  async function poster(record) {
    const scene = await Card.load(record.place)
    if (record!==settings) return
    const canvas = $('invite')
    const ctx = canvas.getContext('2d')
    ctx.fillStyle = '#fffcf3'
    ctx.fillRect(0,0,1200,1440)
    const demo = record.fund==='meals'?'milo':record.fund==='vet'?'pippin':'bean'
    const photo = Portrait.prepare(await Card.load(demo))
    const pet = typeof DecompressionStream!=='undefined' ? await Fur.sample(photo,demo) : await Portrait.extract(photo,window.PAW_EXAMPLES[demo])
    if (record!==settings) return
    const original = Portrait.canvas(1800,1200)
    Card.draw(original,{subject:pet,useMask:true,place:record.place,scenery:scene,name:names[demo],view:centered()},'front')
    ctx.drawImage(original,0,0,1200,800)
    ctx.fillStyle='#173653'
    ctx.font='800 83px Fraunces'
    ctx.fillText(eventName(record).name,60,914)
    ctx.font='bold 52px "DM Sans"'
    ctx.fillText(`${record.qty} ${eventName(record).unit}`,63,1006,673)
    ctx.font='500 38px "DM Sans"'
    ctx.fillText(`${money(record.unit)} each`,63,1066)
    ctx.fillStyle='#ad3023'
    ctx.font='bold 45px "DM Sans"'
    ctx.fillText(`Goal ${money(record.unit*record.qty)}`,63,1160,702)
    ctx.fillStyle='#173653'
    ctx.font='bold 39px "DM Sans"'
    ctx.fillText('Scan to make your own pet postcard',63,1260,840)
    ctx.font='500 32px "DM Sans"'
    ctx.fillText(`Pawpost · ${record.id} · Fictional rescue drive · No money collected`,63,1365,1074)
    paintQR(ctx,Drive.link(record).href,773,845,380)
    $('downloadInvite').disabled = false
  }

  function updateBudget() {
    settings = Drive.read({
      fund:$('driveFund').value, id:$('driveID').value.toUpperCase().trim(), place:$('scene').value,
      unit:Math.round($('unitCost').valueAsNumber*100), qty:$('quantity').valueAsNumber
    })
    if (!fields.every(k=>$(k).validity.valid)) settings=null
    for (const id of ['copyLink','tryLink','downloadInvite']) $(id).disabled=!settings || id==='downloadInvite'
    $('driveError').hidden = Boolean(settings)
    $('driveContent').hidden = !settings
    $('inviteBlock').hidden = !settings
    if (!settings) return
    const {qty,unit} = settings
    const target = qty*unit
    const minimum = Drive.grossFor(unit)
    set('budgetTarget',money(target))
    set('unitInfo',`${qty} ${eventName(settings).unit} at ${money(unit)} each`)
    set('budgetAsk',`With estimated card fees, a gift of ${money(Math.max(500,minimum))} would cover ${unit<385?'at least ':''}one ${eventName(settings).single}.`)
    $('publicLink').value = Drive.link(settings).href
    computeReport()
    poster(settings).catch(()=>notify('Could not draw the invite. You can still copy the campaign link.'))
  }

  function fillForm(drive) {
    $('driveID').value=drive?.id ?? 'CARE-01'
    $('driveFund').value=drive?.fund ?? 'vet'
    $('scene').value=drive?.place ?? 'penang'
    $('quantity').value=drive?.qty ?? 6
    $('unitCost').value=((drive?.unit ?? 4500)/100).toFixed(2)
    set('quantityLabel',eventName({fund:$('driveFund').value}).unit)
    updateBudget()
  }

  function computeReport() {
    $('reportError').hidden = true
    $('reportResult').hidden = true
    report = undefined
    if (!$('ledger').value.trim() || !settings) return
    try {
      report=Drive.reconcile($('ledger').value,settings.id)
      const target=settings.qty*settings.unit
      const gap=target-report.net
      set('ledgerNet',money(report.net))
      set('ledgerGap',money(Math.abs(gap)))
      set('ledgerGapTitle',gap>=0?'Still needed':'Above goal')
      $('metProgress').value=Math.max(0,Math.min(1,report.net/target))
      set('ledgerBreakdown',`${report.settled} settled · ${money(report.gross)} gross · ${money(report.fees)} total fees`)
      set('ledgerFlags',`Excluded ${report.duplicate} duplicate, ${report.pending} pending, ${report.refunded} refunded and ${report.other} off-drive rows or payments. The original fee on a full refund is retained.`)
      $('reportResult').hidden=false
    } catch (err) {
      set('reportError',err.message)
      $('reportError').hidden=false
    }
  }

  function updateGift() {
    const applies = active && active.fund===funds()
    $('unitGift').hidden = !applies
    $('giftImpact').hidden = !applies
    if (!applies) return
    const gift=estimate()
    const min=Math.max(500,Drive.grossFor(active.unit))
    set('unitGift',`Cover one ${eventName(active).single} · ${money(min)}`)
    if (!gift) {
      $('giftImpact').hidden=true
      return
    }
    const fraction = (gift.cents-gift.fee)/active.unit
    const quantity=fraction<1 ? Math.floor(100*fraction)+'% of a '+eventName(active).single
      : `${Math.floor(fraction)} full ${Math.floor(fraction)===1?eventName(active).single:eventName(active).unit}`
    set('giftImpact',`This would cover ${quantity} at the example unit price.`)
  }

  function applyDrive(record) {
    active=record
    $('driveBanner').hidden=!active
    if (active) {
      for (const b of all('[name="fund"]')) b.checked=b.value===active.fund
      set('inviteHeading',`${eventName(active).name} · ${active.id}`)
      set('inviteHint',`Demo goal of ${money(active.unit*active.qty)} for ${active.qty} ${eventName(active).unit}.`)
      changePlace(active.place)
    }
    updateGift()
  }
  function toggleDrive(show) {
    studio.hidden=show
    section.hidden=!show
    button.setAttribute('aria-pressed',String(show))
    button.textContent=show?'Back to studio':'Rescue kit'
    if(show) {
      if(!settings) fillForm(active)
      $('driveTitle').focus({preventScroll:true})
    }
    window.scrollTo(0,0)
  }
  button.onclick=()=>toggleDrive(section.hidden)
  $('driveClose').onclick=()=>toggleDrive(false)
  $('driveFund').onchange=()=>{
    const entry=Drive.catalogue[$('driveFund').value]
    $('quantity').value=entry.qty
    $('unitCost').value=(entry.price/100).toFixed(2)
    set('quantityLabel',entry.unit)
    updateBudget()
  }
  for (const id of fields) if(id!=='driveFund') $(id).addEventListener('input',updateBudget)
  $('tryLink').onclick=()=>{
    if(!settings) return
    if (activePanel!=='editor') panel('editor')
    toggleDrive(false)
    applyDrive(settings)
  }
  $('copyLink').onclick=async()=>{
    try {
      await navigator.clipboard.writeText($('publicLink').value)
      notify('Campaign link copied. No payment records included.')
    } catch { $('publicLink').select(); notify('Select and copy this campaign link.') }
  }
  $('clearDrive').onclick=()=>{
    applyDrive(null)
    if (query.has('id') && location.protocol.startsWith('http')) history.replaceState({},'',location.pathname)
  }
  $('downloadInvite').onclick=()=>{
    const id=settings.id
    $('invite').toBlob(blob=>{if(blob) download(blob,'invitation-'+id)})
  }
  $('unitGift').onclick=()=>{
    $('customAmount').value=(Math.max(500,Drive.grossFor(active.unit))/100).toFixed(2)
    document.querySelector('[name="amount"][value="other"]').checked=true
    updateGift()
  }
  $('checkout').addEventListener('input',updateGift)
  $('give').addEventListener('click',updateGift)
  $('fillLedger').onclick=()=>{
    if (!settings) return
    $('ledger').value=Drive.example(settings.id)
    computeReport()
  }
  $('clearLedger').onclick=()=>{
    $('ledger').value=''
    computeReport()
  }
  $('ledger').oninput=computeReport
  $('readCsv').onclick=()=>$('csvFile').click()
  $('csvFile').onchange=async event=>{
    const file=event.target.files[0]
    event.target.value=''
    if (!file) return
    if(file.size>500000) {notify('Choose a CSV file under 500 KB.');return}
    $('ledger').value=await file.text()
    computeReport()
  }
  if(publicDrive) applyDrive(publicDrive)
})()
