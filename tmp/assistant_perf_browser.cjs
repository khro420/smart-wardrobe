// Real browser against the running frontend/backend; no traces or screenshots.
const { chromium } = require('../frontend/node_modules/playwright');
const fs = require('fs');
const source = fs.readFileSync('storage/final-verification/fix-check.py', 'utf8');
const match = source.match(/'email':'([^']+)'\s*,\s*'password':'([^']+)'/);
if (!match) throw new Error('Existing demo login fixture could not be read');
(async () => {
  const browser = await chromium.launch({ headless: true, executablePath: 'C:/Program Files/Google/Chrome/Application/chrome.exe' });
  try {
    for (const text of ['I am going shopping.', "I'm heading out for some retail therapy."]) {
      const context = await browser.newContext();
      try {
        const login = await context.request.post('http://127.0.0.1:3000/api/v1/account/login', { data: { email: match[1], password: match[2] } });
        if (!login.ok()) throw new Error('Demo login failed: ' + login.status());
        const token = (await login.json()).access_token;
        const profiles = await context.request.get('http://127.0.0.1:3000/api/v1/account/wardrobe-profiles', { headers: { Authorization: 'Bearer ' + token } });
        const wearer = (await profiles.json()).find(p => p.name === 'Male');
        if (!wearer) throw new Error('Male demo wearer not found');
        await context.addInitScript(({token,id}) => {
          sessionStorage.setItem('smart_wardrobe_access_token', token);
          sessionStorage.setItem('smart_wardrobe_profile_id', id);
          const parts=token.split('.');
          const session=parts.length===5 && parts[0]==='v2' ? `v2:${parts[1]}:${parts[2]}:${parts[3]}` : `legacy:${parts[0]}:${parts[1]}`;
          sessionStorage.setItem('smart_wardrobe_wearer_selection:'+session,JSON.stringify({profileId:id,deliberate:true}));
        }, {token,id:wearer.id});
        const page = await context.newPage();
        await page.goto('http://localhost:3000/assistant', { waitUntil: 'domcontentloaded' });
        const selector=page.getByLabel('Select active wardrobe profile');
        if (await selector.count()) await selector.waitFor({state:'visible'});
        const input=page.locator('#outfit-request');
        await input.waitFor({state:'visible',timeout:30000});
        await input.fill(text);
        const button=page.getByRole('button',{name:'Suggest an outfit'});
        await button.waitFor({state:'visible'});
        await page.waitForFunction(() => {
          const b=[...document.querySelectorAll('button')].find(x=>x.textContent.includes('Suggest an outfit'));
          return b && !b.disabled;
        },null,{timeout:30000});
        const start=Date.now();
        const [response]=await Promise.all([
          page.waitForResponse(r=>r.url().includes('/api/v1/recommendations?pipeline=integrated') && r.request().method()==='POST',{timeout:180000}),
          button.click()
        ]);
        const payload=await response.json().catch(()=>({}));
        await page.getByRole('region',{name:'Recommendation outcome'}).waitFor({state:'visible',timeout:30000});
        const failure=await page.getByRole('region',{name:'Recommendation outcome'}).getByRole('alert').count();
        console.log(JSON.stringify({request:text,http:response.status(),outcome:payload.outcome||payload.status,seconds:(Date.now()-start)/1000,visible_error:!!failure}));
        if(response.status()!==201 || payload.outcome!=='Selected' || failure) throw new Error('Assistant did not render a successful selection');
      } finally { await context.close(); }
    }
  } finally { await browser.close(); }
})().catch(e=>{console.error(e.message);process.exit(1)});
