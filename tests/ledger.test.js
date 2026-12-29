const {test} = require('node:test')
const assert = require('node:assert/strict')
const Drive = require('../web/ledger.js')
const settings = {id:'DEMO-1',place:'penang',fund:'vet',qty:12,unit:4500}
test('the gift covers its target using the fewest sen possible',()=>{
  for(let target=100;target<=48000;target++) {
    const gross=Drive.grossFor(target)
    assert.equal(gross-Drive.fee(gross),target)
    assert.ok(gross-1-Drive.fee(gross-1)<target)
  }
})
test('invalid or out-of-range links do not create drives',()=>{
  for(const invalid of [{qty:Infinity},{qty:0},{qty:1.1},{unit:-5},{unit:999999},{id:'user@private.org'},{fund:'unknown'},{place:'out'}]) {
    assert.equal(Drive.read({...settings,...invalid}),null)
  }
  const clean=Drive.read({...settings,user:'private',balance:9999})
  assert.deepEqual(clean,settings)
  assert.equal(new URL(Drive.link(clean)).searchParams.has('user'),false)
})
test('refund wins over settlement regardless of event order',()=>{
  const rows=Drive.example('DEMO-1').split('\n')
  const [head,...body]=rows
  for(const data of [rows,[head,...body.reverse()]]) {
    const result=Drive.reconcile(data.join('\r\n'),'DEMO-1')
    assert.deepEqual(result,{rows:7,settled:2,refunded:1,pending:1,duplicate:1,other:1,gross:4500,fees:450,net:4050})
  }
})
test('bad reports do not inflate totals',()=>{
  for(const row of ['DEMO-1,P1001,settled,1499,145','DEMO-1,P1001,paid,1500,145','DEMO-1,P1001,settled,1500,1600','X,,,,','DEMO-1,P1001,pending,0,0']) {
    assert.throws(()=>Drive.reconcile(Drive.example('DEMO-1')+'\n'+row,'DEMO-1'))
  }
})
