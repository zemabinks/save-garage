// Real synthetic Garage records -> Studio controls -> the regular save writer -> reopen.
const assert=require('node:assert/strict');
const path=require('node:path');
const {execFileSync}=require('node:child_process');
module.exports=async page=>{
  const fixture=edit=>JSON.parse(execFileSync(process.env.SG_TEST_PYTHON||'python3',['-IB','-c',
    "import json,sys\nsys.path.insert(0,'tests')\nimport test_garage_sirens as t\n"+
    "x=t.SirenEdits(); x.setUp()\nedit=json.load(sys.stdin)\n"+
    "data=t.garage.apply(x.b,edit)[0] if edit else x.b\nprint(json.dumps(t.garage.read(data)))"],
    {cwd:path.resolve(__dirname,'../../..'),input:JSON.stringify(edit),maxBuffer:4*1024*1024}));
  const G=fixture(null);
  const draw=(key,on)=>page.evaluate(([G,key,on])=>editor.emergency(G,key,on),[G,key,on]);
  const spec=page.locator('[data-ga-pspec]'), bar=page.locator('[data-ga-siren-bar]');
  const picks=()=>page.evaluate(()=>editor.garageChanges());
  await draw('00001002',true); // Chavos XS
  assert.equal(await page.locator('.st-emergency').count(),0);
  await draw('00001003',true); // civilian Buffalo
  assert.equal(await spec.count(),1);
  assert.equal(await bar.count(),0);
  await draw('00001001',false); // patrol, experimental off
  assert(await spec.isDisabled());
  assert.equal(await bar.count(),0);
  await draw('00001001',true);
  assert.equal(await bar.count(),1);
  await page.locator('.st-emergency summary').click();
  assert.equal(await bar.inputValue(),'b7ec0dd7');
  assert.equal(await spec.isChecked(),false);
  await bar.selectOption('5d95d924');
  const draft=await picks();
  assert.deepEqual(draft.sirens,[{key:'00001001',bar:'5d95d924'}]);
  assert.equal(fixture(draft).vehicles.find(v=>v.key==='00001001').siren.bar,'5d95d924');
  assert.equal(await bar.inputValue(),'5d95d924');
  assert.equal(await page.locator('.st-count b').first().textContent(),'1');
  await page.click('.st-ur [data-act=st-undo]');
  assert.equal(await bar.inputValue(),'b7ec0dd7');
  await page.click('.st-ur [data-act=st-redo]');
  assert.equal(await bar.inputValue(),'5d95d924');
  await page.click('[data-act=ga-siren-reset]');
  assert(!((await picks())?.sirens?.length));
  await spec.check({force:true});
  const changed=await picks();
  assert(fixture(changed).vehicles.find(v=>v.key==='00001001').policeSpec);
  await spec.uncheck({force:true});
  assert(!(await picks())?.specs?.length);
  if (process.env.SG_SHOTS) {
    await page.locator('.st-emergency').scrollIntoViewIfNeeded();
    await page.screenshot({path:path.join(process.env.SG_SHOTS,'emergency.png')});
  }
  console.log('Buffalo and Chavos, Experimental gates, light bar, police spec, reset and synthetic reopen passed.');
};
