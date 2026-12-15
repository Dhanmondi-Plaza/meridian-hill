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
  global.fetch = async (url, opts) => {
    assert.equal(opts.redirect,'error');
    sent.push(String(url));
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
  process.env.GHL_WEBHOOK_URL='https://unconfigured.example/test';
  assert.equal(await submit(),503);
  assert.deepEqual(sent,[base+'qa',base+'live']);
});
