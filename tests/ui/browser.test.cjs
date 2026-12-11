const { chromium } = require(process.env.PLAYWRIGHT_MODULE || 'playwright');
const fs = require('fs'); const path = require('path'); const assert = require('assert');
const root = path.resolve(__dirname, '../../static');
const screenshots=path.resolve(__dirname, '../../documentation/eche/browser-results');
fs.mkdirSync(screenshots, {recursive:true});
(async()=>{
 const browser=await chromium.launch({headless:true, ...(process.env.CHROME_PATH ? {executablePath:process.env.CHROME_PATH} : {})});
 const page=await browser.newPage({viewport:{width:1440,height:1000},deviceScaleFactor:1});
 const errors=[]; page.on('pageerror',e=>errors.push(e.message));
 let requests=0, response={reply:'A sourced response from the API.',escalate:false,sources:[{title:'Registrar FAQ',page:'3',url:'https://studentsuccess.conestogac.on.ca/'}]};
 let fail=false, delay=0;
 await page.route('http://ui.test/**',async route=>{
  const u=new URL(route.request().url());
  if(u.pathname==='/health'){await route.fulfill({contentType:'application/json',body:JSON.stringify({status:'ok'})});return;}
  if(u.pathname==='/chat'){
   requests++; assert.equal(route.request().method(),'POST'); assert.equal(typeof route.request().postDataJSON().message,'string');
   if(delay) await new Promise(r=>setTimeout(r,delay));
   await route.fulfill({status:fail?503:200,contentType:'application/json',body:JSON.stringify(response)});return;
  }
  const file=path.join(root,u.pathname==='/'?'index.html':u.pathname);
  const types={'.html':'text/html','.css':'text/css','.js':'application/javascript','.svg':'image/svg+xml','.ttf':'font/ttf'};
  await route.fulfill({status:200,contentType:types[path.extname(file)]||'text/plain',body:fs.readFileSync(file)});
 });
 const results=[];
 async function check(name,fn){await fn();await page.waitForFunction(()=>document.querySelector('#send').type==='submit');results.push({test:name,status:'PASS'});console.log('PASS:',name);}
 await page.goto('http://ui.test/?demo=1');
 await check('Desktop layout has no horizontal overflow',async()=>{assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));});
 await page.screenshot({path:path.join(screenshots,'desktop-mockup.png'),fullPage:true});
 await check('Demo produces source without calling backend',async()=>{await page.locator('#demo-answer').click();await page.locator('.source-chip').waitFor();assert.equal(requests,0);});
 await page.screenshot({path:path.join(screenshots,'desktop-answer.png'),fullPage:true});
 await check('Explicit demo escalation shows advisor banner',async()=>{await page.locator('#demo-advisor').click();assert(await page.locator('#escalation').isVisible());});
 await page.setViewportSize({width:390,height:844});
 await page.screenshot({path:path.join(screenshots,'phone-advisor.png'),fullPage:true});
 await check('Phone layout has no horizontal overflow',async()=>{assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));});
 await page.goto('http://ui.test/');
 await page.screenshot({path:path.join(screenshots,'phone-mockup.png'),fullPage:true});
 await page.setViewportSize({width:320,height:720});
 await check('320px layout has no horizontal overflow',async()=>{assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));});
 await page.setViewportSize({width:1440,height:1000});
 await check('Blank input sends no request',async()=>{await page.locator('#message').fill('   ');await page.locator('#send').click();assert.equal(requests,0);});
 await check('Live request displays loading and source',async()=>{delay=250;await page.locator('#message').fill('How do I pay?');await page.locator('#send').click();assert.equal(await page.locator('#send').getAttribute('type'),'button');await page.locator('.source-chip').waitFor();assert.equal(requests,1);delay=0;});
 await check('API content renders as text and unsafe URL is blocked',async()=>{response={reply:'<img src=x onerror=alert(1)>',escalate:false,sources:[{title:'unsafe',url:'javascript:alert(1)'}]};await page.locator('#message').fill('<script>alert(1)</script>');await page.locator('#send').click();await page.waitForFunction(()=>document.querySelectorAll('.message.assistant').length===2);assert.equal(await page.locator('.bubble img, .bubble script').count(),0);assert.equal(await page.locator('a[href^="javascript:"]').count(),0);});
 await check('API escalation suppresses FAQ answer and sources',async()=>{response={reply:'DO NOT SHOW THIS FAQ',escalate:true,sources:[{title:'DO NOT SHOW THIS SOURCE',url:'https://studentsuccess.conestogac.on.ca/'}]};await page.locator('#message').fill('I need support');await page.locator('#send').click();await page.locator('#escalation').waitFor();assert.equal(await page.getByText('DO NOT SHOW THIS FAQ').count(),0);assert.equal(await page.getByText('DO NOT SHOW THIS SOURCE').count(),0);});
 await check('Advisor dialog opens and Escape closes',async()=>{await page.locator('.topbar [data-advisor]').click();assert(await page.locator('#advisor-dialog').isVisible());assert.equal(await page.locator('#advisor-link').getAttribute('href'),'https://studentsuccess.conestogac.on.ca/');await page.keyboard.press('Escape');await page.locator('#advisor-dialog').waitFor({state:'hidden'});assert(!(await page.locator('#advisor-dialog').isVisible()));});
 await check('API failure shows retry and preserves question',async()=>{fail=true;await page.locator('#message').fill('Retry this question');await page.locator('#send').click();await page.locator('#error-panel').waitFor();assert(await page.getByText('Retry this question',{exact:true}).isVisible());});
 await check('Retry succeeds without duplicating user message',async()=>{fail=false;response={reply:'Recovered response',escalate:false,sources:[]};await page.locator('#retry').click();await page.getByText('Recovered response',{exact:true}).waitFor();assert.equal(await page.getByText('Retry this question',{exact:true}).count(),1);});
 await check('Malformed escalation field fails closed',async()=>{response={reply:'Malformed response',escalate:'false'};await page.locator('#message').fill('Check malformed response');await page.locator('#send').click();await page.locator('#error-panel').waitFor();assert.equal(await page.getByText('Malformed response',{exact:true}).count(),0);});
 await check('New conversation cancels pending response',async()=>{response={reply:'STALE RESPONSE',escalate:false};delay=600;await page.locator('#message').fill('Delayed request');await page.locator('#send').click();await page.locator('#clear-chat').click();await page.locator('#confirm-clear').click();await page.waitForTimeout(750);assert.equal(await page.locator('.message').count(),0);assert(await page.locator('#welcome').isVisible());delay=0;});
 await check('Enter sends while Shift Enter keeps a newline',async()=>{response={reply:'Keyboard response',escalate:false};await page.locator('#message').fill('line one');await page.locator('#message').press('Shift+Enter');assert((await page.locator('#message').inputValue()).includes('\n'));await page.locator('#message').press('Enter');await page.getByText('Keyboard response',{exact:true}).waitFor();});
 await check('Browser produced no JavaScript errors',async()=>assert.deepEqual(errors,[]));
 fs.writeFileSync(path.join(screenshots,'ui-test-results.json'),JSON.stringify({scope:'Frontend tests with mocked API. No trained model or live backend evaluated.',results},null,2));
 await browser.close();
})().catch(e=>{console.error(e);process.exit(1)});
