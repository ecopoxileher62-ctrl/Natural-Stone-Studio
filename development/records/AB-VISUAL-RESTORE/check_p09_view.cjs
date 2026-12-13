// Optional local browser smoke test. No server or network required.
const { chromium } = require("playwright");
const { pathToFileURL } = require("node:url");
const { resolve } = require("node:path");
const assert = require("node:assert/strict");
(async () => {
  const browser = await chromium.launch({channel: process.env.NSS_BROWSER || "msedge", headless:true});
  try {
    const context=await browser.newContext({offline:true,viewport:{width:1260,height:945}});
    const page=await context.newPage();
    const errors=[];
    page.on("pageerror",err=>errors.push(err.message));
    await page.goto(pathToFileURL(resolve(__dirname,'p09-loss/P09-check.html')).href);
    const status=()=>page.locator('.tag').allTextContents();
    const yes='平面可放入',no='超出净框';
    assert.deepEqual(await status(),[no,yes]);
    assert.match(await page.locator('#tips').innerText(),/旧版/);
    assert.match(await page.locator('#limit').innerText(),/5 件.*仍超出/);
    await page.screenshot({path:resolve(__dirname,'p09-loss/browser-check.png'),fullPage:true});
    await page.fill('#trim','0');
    await page.fill('#kerf','1.178');
    assert.deepEqual(await status(),[yes,yes]);
    await page.fill('#kerf','1.179');
    assert.deepEqual(await status(),['接近极限',yes]);
    await page.fill('#kerf','1.180');
    assert.deepEqual(await status(),[no,yes]);
    await page.fill('#kerf','16');
    assert.deepEqual(await status(),[no,'接近极限']);
    await page.fill('#kerf','16.01');
    assert.deepEqual(await status(),[no,no]);
    await page.click('#sample');
    await page.selectOption('#part','P05-02');
    assert.deepEqual(await status(),[no,no]);
    await page.setViewportSize({width:390,height:844});
    assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));
    await page.selectOption('#part','P09-R03');
    assert.deepEqual(await status(),[yes,yes]);
    for(const value of ['-1','300','']){
      await page.fill('#kerf',value);
      assert.deepEqual(await status(),['待输入','待输入']);
    }
    await page.click('#clear');
    assert.equal(await page.locator('#trim').inputValue(),'');
    assert.deepEqual(errors,[]);
    console.log('PASS Edge offline: 1260 + 390 px, threshold, stock, warning, input guards, reset');
  } finally {await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
