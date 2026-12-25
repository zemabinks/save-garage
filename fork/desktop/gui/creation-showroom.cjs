// Optional WebGL test with an external Bison body, two synthetic configurations
// and no live save. The matched part deliberately has no geometry.
const assert=require('node:assert/strict');
const path=require('node:path');
module.exports=async page=>{
  const entry={id:'a'.repeat(32),name:'Test truck',kind:'vehicle',target:'fefd644f',
    vehicle:{label:'Bison',parts:[],installed:[],upgrades:[],notes:[],partIds:['2df6bd2c','8990be9d']},
    count:2,created:1,modified:1,version:1,author:'',collection:'',description:'',tags:''};
  let detail=entry;
  await page.route('**/api/creations',route=>route.fulfill({json:route.request().postDataJSON().op==='list'?
    {items:[detail]}:{item:detail}}));
  await page.route('**/body.glb',r=>r.fulfill({path:process.env.SG_TEST_MODEL,contentType:'model/gltf-binary'}));
  const before=await page.evaluate(async()=>{
    fleet();
    const viewer=await editor.m3dModule();
    const load=viewer.Showroom.prototype.loadAssembly;
    viewer.Showroom.prototype.loadAssembly=function(asm,opts){
      window.assembly={parts:asm.parts,missing:asm.missing};
      return load.call(this,asm,opts);
    };
    const c={slots:{},hidden:[],pieces:[]};
    editor.S.models3d={manifest:{garage:{fefd644f:{
      configs:{0:{...c,parts:['aaaaaaaa']},1:{...c,parts:['2df6bd2c']}},
      mods:{'8990be9d':{slot:'bbbbbbbb'}},decals:{},tiers:{web:{body:[{url:'/body.glb'}],pieces:{}}}
    }}}};
    editor.library();
    return JSON.stringify(editor.draft);
  });
  const click=k=>page.locator('[data-lib='+k+']').click();
  await page.click('.lib-row');
  await page.locator('[data-lib=edit]').waitFor();
  assert.equal(await page.locator('[data-lib=show]').count(),1);
  await click('show');
  await page.locator('[data-m3d=reset]:enabled').waitFor({timeout:40000});
  assert.deepEqual(await page.evaluate(()=>window.assembly),{parts:['2df6bd2c','8990be9d'],missing:['8990be9d']});
  assert.equal(await page.locator('[data-m3d-config], [data-m3d-paint]').count(),0);
  assert.match(await page.innerText('#m3d-sub'),/preview/i);
  assert.match(await page.innerText('.m3d-msg'),/no 3D model yet/);
  const stage=page.locator('.m3d-stage');
  const start=await stage.screenshot();
  assert(start.length>10000);
  await stage.press('ArrowLeft');
  assert(!start.equals(await stage.screenshot()));
  if(process.env.SG_SHOTS) await page.screenshot({path:path.join(process.env.SG_SHOTS,'creation-view.png')});
  await page.keyboard.press('Escape');
  await page.locator('dialog.m3d').waitFor({state:'detached'});
  assert.equal(await page.evaluate(()=>document.activeElement.dataset.lib),'show');
  assert.equal(await page.evaluate(()=>JSON.stringify(editor.draft)),before);
  await click('back');
  await page.locator('.lib-row').waitFor();
  detail={...entry,target:'ffffffff'};
  await page.click('.lib-row'); await page.locator('[data-lib=edit]').waitFor();
  assert.equal(await page.locator('[data-lib=show]').count(),0);
  const outfit=await page.evaluate(()=>{
    editor.S.models3d.manifest.bases={lucia:{}};
    editor.S.models3d.manifest.garments={'12345678':{}};
    return SGOutfitShare.encode('lucia',[['12345678','00000001']],'00000001',0);
  });
  const switchEntry=async()=>{
    await click('back');
    await page.locator('.lib-row').waitFor();
    await page.click('.lib-row');
    await page.locator('[data-lib=edit]').waitFor();
    return page.locator('[data-lib=show]').count();
  };
  detail={...entry,target:'lucia',kind:'outfit',vehicle:undefined,value:outfit};
  assert.equal(await switchEntry(),1);
  detail={...detail,kind:'character',value:{parts:{outfit}}};
  assert.equal(await switchEntry(),1);
  await page.evaluate(()=>{
    const key='save-garage-privacy-v1';
    localStorage.setItem(key,JSON.stringify({enabled:true,characters:true}));
    window.dispatchEvent(new StorageEvent('storage',{key}));
  });
  assert.equal(await switchEntry(),0);
  await page.evaluate(()=>{
    localStorage.clear();
    window.dispatchEvent(new StorageEvent('storage'));
    editor.S.models3d.manifest.garments={};
  });
  assert.equal(await switchEntry(),0);
  console.log('Creation viewer passed model choice, part matching, missing geometry, rotation, close, draft and absent model.');
};
