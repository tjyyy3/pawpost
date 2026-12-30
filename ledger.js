/* Integer sen throughout. This simulator accepts a minimal, anonymous CSV.
   A valid-looking CSV is not proof of settlement. */
const Drive = (() => {
  const catalogue = {
    meals: {name:'Full bowls',unit:'food packs',single:'food pack',price:1200,qty:15},
    vet: {name:'Vet visits',unit:'checkups',single:'checkup',price:4500,qty:6},
    beds: {name:'Safe nights',unit:'nights of shelter',single:'night',price:2000,qty:10}
  }
  const fee = cents => 100 + Math.round(3*cents/100)
  function grossFor(target) {
    let total = Math.ceil((target+100)/.97)
    while (total-1-fee(total-1)>=target) total--
    return total
  }

  function read(spec) {
    const {fund, place, id} = spec
    const quantity = Number(spec.qty), price = Number(spec.unit)
    if (!Object.hasOwn(catalogue,fund) || !['langkawi','penang','highlands','kl','melaka','sabah'].includes(place) ||
        !Number.isInteger(quantity) || quantity<1 || quantity>500 ||
        !Number.isInteger(price) || price<100 || price>48000 ||
        !/^[A-Z0-9-]{3,16}$/.test(id ?? '')) return null
    return {id, fund, place, qty:quantity, unit:price}
  }

  function link(settings) {
    const url = new URL('https://tjyyy3.github.io/pawpost/')
    url.search = new URLSearchParams(settings)
    return url
  }

  const header = 'drive_id,payment_id,status,gross_sen,fee_sen'
  function example(id) {
    return [header,
      `${id},P1001,settled,1500,145`,
      `${id},P1002,settled,3000,190`,
      `${id},P1002,settled,3000,190`,
      `${id},P1003,pending,3000,190`,
      `${id},P1004,settled,500,115`,
      `${id},P1004,refunded,500,115`,
      'OTHER-00,X999,settled,1000,130'
    ].join('\n')
  }

  function reconcile(text,drive) {
    const entries = text.trim().split(/\r?\n/).filter(s=>s.trim())
    if (entries[0]?.trim()!==header) throw new Error('Use the five columns shown in the sample CSV, in the same order.')
    const ledger = new Map()
    const summary = {rows:entries.length-1, settled:0, pending:0, refunded:0, duplicate:0, other:0, gross:0, fees:0, net:0}
    for (let i=1;i<entries.length;i++) {
      const fields = entries[i].split(',').map(v=>v.trim())
      const [id,key,status,gross,charge] = fields
      if (fields.length!==5 || !/^[A-Z0-9-]{3,16}$/.test(id) || !/^[a-zA-Z0-9_-]{1,64}$/.test(key) ||
          !['pending','settled','refunded'].includes(status) ||
          !/^\d{1,8}$/.test(gross) || !/^\d{1,8}$/.test(charge) || +gross<=0 || +charge>+gross) {
        throw new Error(`Check row ${i+1}. Use anonymous IDs, a supported status and integer amounts in sen.`)
      }
      if (id!==drive) {summary.other++;continue}
      let tx = ledger.get(key)
      if (!tx) {
        tx = {gross:+gross, fee:+charge, states:new Set()}
        ledger.set(key,tx)
      }
      if (tx.gross!==+gross || tx.fee!==+charge) throw new Error(`Conflicting amounts at row ${i+1}. Resolve the payment in the processor report first.`)
      if (tx.states.has(status)) summary.duplicate++
      tx.states.add(status)
    }
    for (const tx of ledger.values()) {
      // One lifecycle per ID. Full refunds supersede settlements in any row order.
      if (tx.states.has('refunded')) {
        summary.refunded++
        summary.fees += tx.fee
      } else if (tx.states.has('settled')) {
        summary.settled++
        summary.gross += tx.gross
        summary.fees += tx.fee
      } else summary.pending++
    }
    summary.net = summary.gross-summary.fees
    return summary
  }
  return {catalogue,fee,grossFor,read,link,reconcile,example}
})()
if (typeof module!=='undefined') module.exports = Drive
