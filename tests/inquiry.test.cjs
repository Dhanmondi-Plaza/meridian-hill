const assert = require('node:assert/strict');
const { readFileSync } = require('node:fs');
const path = require('node:path');
const test = require('node:test');
const vm = require('node:vm');

function source(file) {
  return readFileSync(path.join(__dirname, '..', file), 'utf8');
}

test('the inquiry endpoint forwards the numeric guest count to GoHighLevel', async () => {
  let webhookBody;
  const context = {
    URL,
    AbortSignal,
    console,
    module: {},
    process: { env: { GHL_WEBHOOK_URL: 'https://services.leadconnectorhq.com/example' } },
    fetch: async (_url, options) => {
      webhookBody = JSON.parse(options.body);
      return { ok: true };
    },
  };
  vm.runInNewContext(source('api/lead.js'), context);
  const req = {
    method: 'POST',
    headers: {
      host: 'events.example',
      origin: 'https://events.example',
      'content-type': 'application/json',
    },
    body: {
      interest: 'Wedding',
      date_flexibility: 'Flexible',
      guest_count: 125,
      name: 'Example Guest',
      email: 'guest@example.com',
      page_url: 'https://events.example/',
    },
  };
  const res = {
    setHeader() {},
    status(code) { this.code = code; return this; },
    json() {},
  };

  await context.module.exports(req, res);
  assert.equal(res.code, 200);
  assert.equal(webhookBody.guest_count, 125);
});

function setupBrowser(accepted) {
  function element() {
    return { append() {}, setAttribute() {}, addEventListener() {}, focus() {} };
  }
  const nodes = new Map();
  const handlers = new Map();
  const feedback = element();
  const button = element();
  let resets = 0;
  let requests = 0;
  let succeed = false;
  const form = {
    querySelector: selector => selector === '.feedback' ? feedback : button,
    addEventListener: (type, fn) => handlers.set(type, fn),
    reportValidity: () => true,
    reset: () => { resets++; },
  };
  const document = {
    head: { append: node => { if (node.id) nodes.set(node.id, node); } },
    body: element(),
    currentScript: { dataset: { gaId: 'G-TEST' } },
    documentElement: { lang: 'en' },
    createElement: element,
    getElementById: id => nodes.get(id),
    querySelector: () => form,
    addEventListener: (type, fn) => handlers.set(type, fn),
    dispatchEvent: event => handlers.get(event.type)?.(event),
  };
  const window = {};
  const browser = {
    document, window, URLSearchParams,
    location: { search: '', href: 'https://events.example/' },
    localStorage: { getItem: () => JSON.stringify({ choice: accepted ? 'accepted' : 'rejected', at: Date.now() }) },
    MutationObserver: class { observe() {} },
    FormData: class { get() { return ''; } },
    CustomEvent: class { constructor(type) { this.type = type; } },
    siteT: text => text,
    fetch: async () => {
      requests++;
      return { ok: succeed, json: async () => ({ ok: succeed }) };
    },
  };
  vm.runInNewContext(source('analytics-consent.js'), browser);
  vm.runInNewContext(source('form.js'), browser);
  return {
    button,
    feedback,
    get resets() { return resets; },
    get requests() { return requests; },
    events: () => (window.dataLayer || []).map(args => Array.from(args)).filter(([command]) => command === 'event'),
    submit: (success) => {
      succeed = success;
      return handlers.get('submit')({ preventDefault() {} });
    },
  };
}

test('failed submissions retain the form and a confirmed retry tracks once after consent', async () => {
  const browser = setupBrowser(true);
  await browser.submit(false);
  assert.equal(browser.resets, 0);
  assert.equal(browser.button.disabled, false);
  assert.match(browser.feedback.textContent, /details are still here/);
  assert.equal(browser.events().length, 0);

  await browser.submit(true);
  await browser.submit(true);
  assert.equal(browser.requests, 2);
  assert.equal(browser.resets, 1);
  const [event] = browser.events();
  assert.equal(browser.events().length, 1);
  assert.equal(event[1], 'generate_lead');
  assert.equal(JSON.stringify(event[2]), '{"form_name":"event_inquiry"}');
});

test('a confirmed inquiry still succeeds when analytics is rejected', async () => {
  const browser = setupBrowser(false);
  await browser.submit(true);
  assert.equal(browser.resets, 1);
  assert.equal(browser.events().length, 0);
});
