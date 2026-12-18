const {createHmac, randomBytes} = require('node:crypto');
const {isIP} = require('node:net');
const salt = randomBytes(32);
const counts = new Map();
const recent = new Map();
let bucket = 0;

// Local burst guard. The private GrowthOS route also enforces a shared database limit.
function throttle(req, res) {
  const ip = req.headers['x-vercel-forwarded-for']?.split(',')[0].trim();
  if (!isIP(ip)) return process.env.VERCEL === '1' ? 503 : 0;
  const now = Date.now();
  const key = createHmac('sha256', salt).update(ip).digest('hex');
  if (now >= bucket) { counts.clear(); bucket = now + 600000; }
  const n = counts.get(key) || 0;
  if (n >= 8 || (!n && counts.size >= 10000)) {
    res.setHeader('Retry-After', String(Math.ceil((bucket - now) / 1000)));
    return 429;
  }
  counts.set(key,n + 1);
  return 0;
}

async function deliver(req, res, form, payload, route) {
  const fail = code => res.status(code).json({error:'Delivery unconfirmed. Please try again later.'});
  const env = process.env;
  const preview = env.VERCEL_ENV === 'preview';
  if (!preview && env.VERCEL_ENV !== 'production') return fail(503);
  const headers = {'Content-Type':'application/json'};
  const gateway = preview && !!env.PREVIEW_DEMAND_URL;
  let url, fingerprint;
  const data = typeof req.body === 'string' ? JSON.parse(req.body) : req.body;
  const utm = {};
  if (data?.analytics === true) {
    for (const key of ['utm_source','utm_medium','utm_campaign','utm_content','utm_term']) {
      if (typeof data[key] === 'string' && /^[a-zA-Z0-9_-]{1,64}$/.test(data[key])) utm[key] = data[key];
    }
  }
  try {
    if (gateway) {
      const token = env['PREVIEW_DEMAND_'+form.toUpperCase()+'_TOKEN'];
      const ip = req.headers['x-vercel-forwarded-for']?.split(',')[0].trim();
      url = new URL(env.PREVIEW_DEMAND_URL);
      if (!token || token.length < 32 || !isIP(ip) || url.pathname !== '/api/web-demand' || url.search) return fail(503);
      headers.Authorization = 'Bearer ' + token;
      headers['x-client'] = createHmac('sha256',token).update(ip).digest('hex');
      headers['x-form'] = form;
      // These sites do not request promotional consent, tours or visitor tracking.
      const fields = {events:'name email phone interest event_date date_flexibility guest_count planning_support details',pearl:'email'};
      const keys = fields[form] || 'name email phone interest message link';
      payload = Object.fromEntries(keys.split(' ').map(k=>[k,payload[k]]));
      if (form === 'events') payload.tour = 'no';
      if (form === 'pearl') payload.promo = 'no';
    } else {
      Object.assign(payload,utm);
      const specific = route && env['GHL_WEBHOOK_'+route.toUpperCase()+'_URL'];
      const endpoint = preview ? env.PREVIEW_GHL_WEBHOOK_URL : specific || env.GHL_WEBHOOK_URL;
      if (preview && endpoint && (endpoint === env.GHL_WEBHOOK_URL || endpoint === specific)) return fail(503);
      url = new URL(endpoint);
      if (url.host !== 'services.leadconnectorhq.com') return fail(503);
      // Short retry protection within one warm instance. Never store raw contact details.
      fingerprint = createHmac('sha256',salt).update(JSON.stringify([url.href,form,payload])).digest('hex');
      const now = Date.now();
      for (const [key,expires] of recent) {
        if (expires > now) break;
        recent.delete(key);
      }
      if ((recent.get(fingerprint) || 0) > now) return res.status(200).json({ok:true});
      payload.consent_recorded_at = new Date().toISOString();
      payload.consent_purpose = payload.interest || 'Opening updates';
      payload.privacy_notice = 'https://www.dhanmondiplaza.com/privacy';
    }
    if (url.protocol !== 'https:' || url.username || url.password || url.hash) return fail(503);
  } catch { return fail(503); }
  try {
    const r = await fetch(url,{method:'POST',headers,redirect:'error',signal:AbortSignal.timeout(9000),body:JSON.stringify(payload)});
    if (r.status === 429) return fail(429);
    if (gateway && r.status === 400) return fail(400);
    if (!r.ok || (gateway && (await r.json()).ok !== true)) return fail(502);
    if (fingerprint) {
      if (recent.size >= 5000) recent.delete(recent.keys().next().value);
      recent.set(fingerprint,Date.now()+120000);
    }
    if (!preview && env.BIO_RECEIPT_KEY && utm.utm_source && utm.utm_campaign && utm.utm_term) {
      try {
        const result = await fetch('https://www.dhanmondiplaza.com/api/bio',{
          method:'POST',redirect:'error',signal:AbortSignal.timeout(2200),
          headers:{'Content-Type':'application/json',Authorization:'Bearer '+env.BIO_RECEIPT_KEY},
          body:JSON.stringify({brand:'meridian-hill',platform:utm.utm_source,campaign:utm.utm_campaign,action:utm.utm_term})
        });
        if(!result.ok) console.warn('Bio reporting unavailable');
      } catch { console.warn('Bio reporting unavailable'); }
    }
    return res.status(200).json({ok:true});
  } catch { return fail(502); }
}
module.exports = {throttle,deliver};
