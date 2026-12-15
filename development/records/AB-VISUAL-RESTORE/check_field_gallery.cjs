const { chromium }=require('playwright');
const { pathToFileURL }=require('node:url');
const { resolve }=require('node:path');
const fs=require('node:fs');
const assert=require('node:assert/strict');
(async()=>{
 const browser=await chromium.launch({channel:process.env.NSS_BROWSER||'msedge',headless:true});
 try {
  for(const width of [1280,390]){
   const p=await browser.newPage({offline:true,viewport:{width,height:850},acceptDownloads:true});
   const errors=[];
   p.on('pageerror',e=>errors.push(e.message));
   await p.goto(pathToFileURL(resolve('a-field/locked/review.html')).href);
   for(let i=0;i<5;i++){
    await p.locator('nav button').nth(i).click();
    await p.evaluate(()=>Promise.all(Array.from(document.images,img=>img.decode())));
    assert.equal(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),true);
    assert.equal(await p.isVisible('#prev'),i<3);
    const read=async()=>p.locator('#art').evaluate(img=>img.src.split(',')[1]);
    assert.ok((await read())===fs.readFileSync('a-field/locked/'+(43+i)+'/sample.png','base64'));
    if(i<3){
     await p.click('#prev');
     assert.ok((await read())===fs.readFileSync('a-field/joint/'+(43+i)+'/sample.png','base64'));
     await p.click('#now');
    }
    const [dl]=await Promise.all([p.waitForEvent('download'),p.click('#cad')]);
    assert.ok(fs.readFileSync(await dl.path()).equals(fs.readFileSync('a-field/locked/'+(43+i)+'/network.dxf')));
   }
   assert.deepEqual(errors,[]);
   console.log('PASS offline gallery, original switches, DXF bytes',width);
   await p.close();
  }
 } finally {await browser.close();}
})().catch(e=>{console.error(e.message.slice(0,400));process.exitCode=1});
