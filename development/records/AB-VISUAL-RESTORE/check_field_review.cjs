const { chromium } = require('playwright');
const { pathToFileURL } = require('node:url');
const { resolve } = require('node:path');
const assert = require('node:assert/strict');
(async () => {
  const browser = await chromium.launch({channel:process.env.NSS_BROWSER||'msedge',headless:true});
  try {
    for(const width of [1280,390]) {
      const page = await browser.newPage({viewport:{width,height:890},offline:true});
      const errors=[];
      page.on('pageerror',error=>errors.push(error.message));
      await page.goto(pathToFileURL(resolve('a-field/review.html')).href);
      for(let i=0;i<3;i++) {
        await page.locator('[data-id]').nth(i).click();
        await page.evaluate(()=>Promise.all([...document.images].map(img=>img.decode())));
        assert.equal(await page.locator('polygon').count(),38);
        assert.equal(await page.evaluate(()=>document.documentElement.scrollWidth<=window.innerWidth),true);
        await page.locator('#map').click();
        assert.equal(await page.locator('.pick').count(),1);
        assert.ok(await page.locator('.neighbor').count()>=2);
        await page.click('#clear');
        assert.equal(await page.locator('.pick,.neighbor').count(),0);
      }
      assert.deepEqual(errors,[]);
      console.log('PASS offline selection and neighbors',width);
      await page.close();
    }
  } finally { await browser.close(); }
})().catch(e=>{console.error(e.message.slice(0,400));process.exitCode=1});
