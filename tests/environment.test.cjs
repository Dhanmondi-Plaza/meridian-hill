const assert = require('node:assert/strict');
const test = require('node:test');
test('Only explicitly configured preview and production can deliver', async t => {
  const handler = (await import('../api/lead.js')).default;
  const host = 'brand.example', origin = 'https://' + host;
  const body = { name:'QA', email:'qa@example.com', page_url:origin, interest:'Wedding / walima', date_flexibility:'Flexible / exploring', guest_count:65 };
  const base = 'https://services.leadconnectorhq.com/hooks/';
  const env = process.env;
  const originalFetch = global.fetch;
  process.env = { GHL_WEBHOOK_URL:base+'live', PREVIEW_GHL_WEBHOOK_URL:base+'qa' };
  t.after(()=>{ process.env=env;global.fetch=originalFetch; });
  const sent = [];
  const records = [];
  global.fetch = async (url, opts) => {
    assert.equal(opts.redirect,'error');
    sent.push(String(url)); records.push(JSON.parse(opts.body));
    return {ok:true};
  };
  const submit = async () => {
    const res = {setHeader(){}, status(code){this.code=code;return this},json(){}};
    await handler({method:'POST', headers:{host,origin,'content-type':'application/json'},body},res);
    return res.code;
  };
  assert.equal(await submit(),503);
  for (const stage of ['development','unknown']) {
    process.env.VERCEL_ENV = stage;
    assert.equal(await submit(),503);
  }
  process.env.VERCEL_ENV='preview';
  assert.equal(await submit(),200);
  delete process.env.PREVIEW_GHL_WEBHOOK_URL;
  assert.equal(await submit(),503);
  process.env.VERCEL_ENV='production';
  assert.equal(await submit(),200);
  assert.equal(await submit(),200);
  assert.equal(records.length,2);
  assert.equal(records[1].sms_consent,'no');
  assert.equal(records[1].email_consent,'no');
  assert.ok(Date.parse(records[1].consent_recorded_at));
  assert.equal(records[1].privacy_notice,'https://www.dhanmondiplaza.com/privacy');
  process.env.GHL_WEBHOOK_URL='https://unconfigured.example/test';
  assert.equal(await submit(),503);
  assert.deepEqual(sent,[base+'qa',base+'live']);
});

test('Preview gateway has no fallback and does not forward tracking or raw client IP',async t=>{
  const {deliver,throttle}=require('../lib/intake.cjs');
  const old=process.env, prev=global.fetch;
  process.env={VERCEL_ENV:'preview',PREVIEW_DEMAND_URL:'https://example.test/api/web-demand',GHL_WEBHOOK_URL:'https://services.leadconnectorhq.com/live'};
  t.after(()=>{process.env=old;global.fetch=prev});
  let calls=0;
  const req={headers:{'x-vercel-forwarded-for':'192.0.2.76'}}, res={setHeader(){},status(code){this.code=code;return this},json(){return this.code}};
  const send=()=>deliver(req,res,'pearl',{email:'qa@example.com',utm_source:'not-authorized',sms_consent:'yes'});
  global.fetch=async(url,o)=>{
    calls++;
    assert.equal(url.href,process.env.PREVIEW_DEMAND_URL);
    assert.match(o.headers['x-client'],/^[0-9a-f]{64}$/);
    assert.deepEqual(JSON.parse(o.body),{email:'qa@example.com',promo:'no'});
    return {ok:true,json:async()=>({ok:true})};
  };
  assert.equal(await send(),503);
  assert.equal(calls,0);
  process.env.PREVIEW_DEMAND_PEARL_TOKEN='x'.repeat(40);
  assert.equal(await send(),200);
  assert.equal(calls,1);
  for(let i=0;i<8;i++)assert.equal(throttle(req,res),0);
  assert.equal(throttle(req,res),429);
});
test('Inline scripts are covered by the browser policy',()=>{
 const fs=require('node:fs'),crypto=require('node:crypto');
 const html=fs.readFileSync(require.resolve('../index.html'),'utf8').replaceAll('\r\n','\n');
 const policy=require('../vercel.json').headers[0].headers.find(h=>h.key==='Content-Security-Policy').value;
 for(const [,script] of html.matchAll(/<script(?![^>]*\bsrc=)[^>]*>([\s\S]*?)<\/script>/gi)){
   assert.ok(policy.includes('sha256-'+crypto.createHash('sha256').update(script).digest('base64')));
 }
});
