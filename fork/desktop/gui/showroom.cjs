// Optional offline WebGL regression. SG_TEST_MODEL is a local, self-contained
// vehicle GLB. No model or image belongs in the source tree.
const {chromium} = require('playwright-core');
const fs = require('node:fs'), path = require('node:path'), assert = require('node:assert/strict');
const ui = path.resolve(__dirname, '../../../ui');
const base = 'http://127.0.0.1:8123';
const model = process.env.SG_TEST_MODEL;
assert(model && fs.statSync(model).isFile());
const helper = fs.readFileSync(path.join(__dirname,'studio-share.cjs'),'utf8');
const fixture = helper.slice(helper.indexOf('function fixture()'),helper.indexOf('\nconst app ='))
  .replace("label: 'Comet'", "label: 'Test vehicle'")
  .replace(/  M3D_MOD = Promise[\s\S]*?  window.studio =/, `
  M3D_MOD = import('./viewer3d.js');
  geSource = () => ({one:{url:'/fixture.glb'}});
  window.view = () => GE.viewer;
  window.missingBody = () => {
    mmHqSpec = (...args) => args.length === 3 ? {sig:'absent',body:{url:'/absent.glb'}} : null;
    geMount();
  };
  window.studio =`);
const source = fs.readFileSync(path.join(ui,'app.js'),'utf8');
const app = source.slice(0,source.lastIndexOf('  takeCarry();')) + '(' + fixture + ')();})();';
(async()=>{
  const browser = await chromium.launch({executablePath:process.env.SG_CHROMIUM,
    args:['--disable-background-networking','--enable-unsafe-swiftshader']});
  try {
    const p = await browser.newPage({viewport:{width:1360,height:840},reducedMotion:'reduce'});
    const errors = [];
    let missing = 0;
    p.on('pageerror',err=>{errors.push(err.message);console.error(err.message);});
    await p.route('**/*', route=>{
      const u = new URL(route.request().url());
      if (u.origin !== base) return route.abort();
      if (u.pathname === '/app.js') return route.fulfill({contentType:'text/javascript',body:app});
      if (u.pathname === '/absent.glb') { missing++; return route.fulfill({status:404,json:{error:'not_found'}}); }
      if (u.pathname === '/fixture.glb') return route.fulfill({path:model,contentType:'model/gltf-binary'});
      if (u.pathname.startsWith('/api/')) return route.fulfill({json:{}});
      const file = path.resolve(ui,'.'+(u.pathname==='/'?'/index.html':u.pathname));
      return file.startsWith(ui+path.sep) && fs.statSync(file,{throwIfNoEntry:false})?.isFile()
        ? route.fulfill({path:file}) : route.fulfill({status:404,body:''});
    });
    await p.goto(base);
    await p.evaluate(()=>{look('sg'); studio();});
    await p.waitForFunction(()=>!busy(),null,{timeout:40000});
    console.log(await p.evaluate(()=>({quality:view()?.quality,msg:document.querySelector('.st-msg')?.innerText})));
    const state = await p.evaluate(()=>snapshot());
    const frame = async name=>{
      const image = await p.evaluate(()=>{
        const v=view();
        v.setSpin(false); v.draw();
        return v.renderer.domElement.toDataURL('image/png').split(',')[1];
      });
      const data=Buffer.from(image,'base64');
      if(process.env.SG_SHOTS) fs.writeFileSync(path.join(process.env.SG_SHOTS,name+'.png'),data);
      console.log(name,data.length);
      return data;
    };
    const initial=await frame('default');
    assert(initial.length>10000);
    if(process.env.SG_BEFORE) return;
    await p.locator('[data-act=ge-photo]').click({timeout:4000});
    const panel = p.locator('.ge-photo');
    const mode = panel.locator('[name=mode]');
    for (const name of ['neutral','daylight','night']) {
      await mode.selectOption(name);
      const result = await frame(name);
      assert(!result.equals(initial),name);
    }
    const slide = async (key,n)=>{
      await panel.locator('[name='+key+']').evaluate((input,n)=>{
        input.value=n;
        input.dispatchEvent(new Event('input',{bubbles:true}));
      },n);
    };
    for(const [key,n] of Object.entries({exposure:125,reflections:135,angle:142,fov:25})) await slide(key,n);
    await frame('adjusted');
    if(process.env.SG_SHOTS) await p.screenshot({path:path.join(process.env.SG_SHOTS,'controls.png')});
    const save = async name=>{
      const [download] = await Promise.all([p.waitForEvent('download',{timeout:8000}),panel.locator('[data-photo-save]').click()]);
      assert.equal(download.suggestedFilename(),'Save-Garage.png');
      if(process.env.SG_SHOTS) await download.saveAs(path.join(process.env.SG_SHOTS,name+'.png'));
    };
    await save('opaque');
    await panel.locator('[name=transparent]').check();
    await save('transparent');
    await panel.locator('[data-photo-reset]').click();
    assert((await frame('reset')).equals(initial),'Reset differs from the original render');
    if (await panel.locator('[data-photo-full]').count()) {
      await panel.locator('[data-photo-full]').click();
      await p.waitForFunction(()=>document.fullscreenElement?.tagName==='CANVAS',null,{timeout:3500});
      await p.evaluate(()=>document.exitFullscreen());
    } else await p.keyboard.press('Escape');
    await panel.waitFor({state:'detached'});
    await p.evaluate(()=>missingBody());
    await p.waitForFunction(()=>!busy() && view()?.vehicle && document.querySelector('.st-msg.is-fallback'),null,{timeout:15000});
    assert.equal(missing,1);
    await p.evaluate(()=>refreshStudio());
    assert.equal(missing,1);
    assert.deepEqual(await p.evaluate(()=>!!view()?.vehicle),true);
    if(process.env.SG_SHOTS) await p.screenshot({path:path.join(process.env.SG_SHOTS,'real-fallback.png')});
    assert.equal(await p.evaluate(()=>snapshot()),state);
    assert.deepEqual(errors,[]);
  } finally {await browser.close();}
})().catch(err=>{console.error(err);process.exitCode=1;});
