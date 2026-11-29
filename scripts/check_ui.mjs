import {spawn} from 'node:child_process';
import {mkdirSync, mkdtempSync, rmSync, writeFileSync} from 'node:fs';
import {tmpdir} from 'node:os';
import {join} from 'node:path';
import assert from 'node:assert/strict';

const profile = mkdtempSync(join(tmpdir(), 'u3t01-chrome-'));
const chrome = spawn('google-chrome', ['--headless', '--disable-dev-shm-usage', '--no-first-run',
    '--remote-debugging-port=0', `--user-data-dir=${profile}`, 'about:blank']);
const name = `ui-smoke-${Date.now()}.txt`;
const base = `http://127.0.0.1:${process.env.API_PORT || 8000}`;
const wait = ms => new Promise(r => setTimeout(r, ms));
const screenshotDir = process.env.UI_SCREENSHOT_DIR;
const log = (what, value) => console.log(new Date().toISOString(), what, JSON.stringify(value));
let ws;
try {
  const port = await new Promise((resolve, reject) => {
    const timer = setTimeout(() => reject(Error('Chrome did not start')), 15000);
    chrome.stderr.on('data', s => {const m = String(s).match(/DevTools listening on ws:\/\/127\.0\.0\.1:(\d+)/);
      if (m) { clearTimeout(timer); resolve(m[1]); }});
    chrome.on('exit', code => { clearTimeout(timer); reject(Error(`Chrome exit ${code}`)); });
  });
  const targets = await (await fetch(`http://127.0.0.1:${port}/json/list`)).json();
  ws = new WebSocket(targets.find(t => t.type === 'page').webSocketDebuggerUrl);
  await new Promise((resolve, reject) => {ws.onopen = resolve; ws.onerror = reject;});
  const jobs = new Map();
  let seq = 0;
  function command(method, params = {}) {
    const id = ++seq;
    return new Promise((resolve, reject) => {
      jobs.set(id, msg => msg.error ? reject(Error(JSON.stringify(msg.error))) : resolve(msg.result));
      ws.send(JSON.stringify({id, method, params}));
    });
  }
  ws.onmessage = ({data}) => {
    const msg = JSON.parse(data);
    if (jobs.has(msg.id)) { jobs.get(msg.id)(msg); jobs.delete(msg.id); }
    if (msg.method === 'Page.javascriptDialogOpening') command('Page.handleJavaScriptDialog', {accept:true});
  };
  const evaluate = async expression => {
    const r = await command('Runtime.evaluate', {expression, returnByValue:true, awaitPromise:true});
    if (r.exceptionDetails) throw Error(r.exceptionDetails.exception?.description ?? r.exceptionDetails.text);
    return r.result.value;
  };
  async function screenshot(name) {
    if (!screenshotDir) return;
    mkdirSync(screenshotDir, {recursive: true});
    const image = await command('Page.captureScreenshot', {format: 'png'});
    writeFileSync(join(screenshotDir, name), Buffer.from(image.data, 'base64'));
  }
  async function until(expression, timeout = 30000) {
    const end = Date.now() + timeout;
    while (Date.now() < end) {
      const result = await evaluate(expression).catch(() => false);
      if (result) return result;
      await wait(100);
    }
    throw Error('Timed out: ' + expression);
  }
  const row = `[...document.querySelectorAll('[data-testid="document-row"]')].find(e=>e.innerText.includes(${JSON.stringify(name)}))`;
  const button = label => `([...(${row}).querySelectorAll('button')].find(b=>b.textContent===${JSON.stringify(label)})).click()`;
  await command('Page.enable');
  await command('Emulation.setDeviceMetricsOverride', {width: 1440, height: 960, deviceScaleFactor: 1, mobile: false});
  await command('Page.navigate', {url:base});
  await until(`typeof handleFiles==='function' && document.querySelector('[data-testid="document-row"]')!==null`);
  await evaluate(`{
    const file = new File([('The camellia observatory closes at exactly seven thirty on Wednesdays. ').repeat(160)], ${JSON.stringify(name)}, {type:'text/plain'});
    const transfer = new DataTransfer(); transfer.items.add(file);
    document.querySelector('#fileInput').files = transfer.files;
    document.querySelector('#fileInput').dispatchEvent(new Event('change'));
    document.querySelector('#btnSubmit').click();
  }`);
  log('upload', await until(`document.querySelector('#uploadResults').innerText.includes('Queued') && document.querySelector('#uploadResults').innerText`));
  log('processing badge', await until(`document.querySelector('#jobStatusBadge').textContent.startsWith('EMBEDDING_') && document.querySelector('#jobStatusBadge').textContent`));
  await screenshot('processing.png');
  log('completed list entry', await until(`(${row})?.innerText.includes('INDEXED') && (${row}).innerText`));
  const selector = await evaluate(`[...document.querySelector('#retrievalModel').options].map(x=>x.value)`);
  assert.deepEqual(selector, ['own', 'sym', 'e5']);
  log('model selector', selector);
  async function search(expected) {
    await evaluate(`document.querySelector('#searchTab').click(); document.querySelector('#retrievalModel').value='sym'; document.querySelector('#retrievalQuery').value='When does the camellia observatory close on Wednesdays?'; document.querySelector('#retrievalForm').requestSubmit()`);
    const titles = await until(`document.querySelector('#retrievalResults summary') && [...document.querySelectorAll('#retrievalResults summary')].map(e=>e.textContent)`);
    assert.equal(titles.some(t => t.includes(name) && /-?\d\.\d{4}$/.test(t)), expected);
    log('search fixture visible = ' + expected, titles[0]);
    if (expected) await screenshot('search.png');
    await evaluate(`document.querySelector('#documentsTab').click()`);
  }
  await search(true);
  await evaluate(button('Deactivate'));
  await until(`(${row})?.innerText.includes('Inactive')`);
  await search(false);
  await evaluate(button('Reactivate'));
  await until(`(${row})?.innerText.includes(' · Active')`);
  await search(true);
  await evaluate(button('Delete'));
  await until(`!(${row})`);
  log('fixture removed from document list', name);
  console.log('RESULT: PASS');
} finally {
  try {
    const list = await fetch(`${base}/api/v1/documents?q=${encodeURIComponent(name)}`);
    if (list.ok) for (const job of (await list.json()).jobs) {
      if (job.filename === name) await fetch(`${base}/api/v1/documents/${job.job_id}`, {method:'DELETE'});
    }
  } finally {
    ws?.close();
    if (chrome.exitCode === null && chrome.signalCode === null && chrome.pid) {
      const exited = new Promise(resolve => chrome.once('exit', resolve));
      chrome.kill();
      await exited;
    }
    rmSync(profile, {recursive: true, force: true});
  }
}
