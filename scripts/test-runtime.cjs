// Start each flow with its own Node-RED port and check the dashboard responds.
const fs = require('node:fs');
const path = require('node:path');
const { spawn } = require('node:child_process');

const root = path.resolve(__dirname, '..');
const userDir = path.join(root, '.runtime-check');
fs.mkdirSync(userDir, { recursive: true });
const modulesLink = path.join(userDir, 'node_modules');
if (!fs.existsSync(modulesLink)) {
  fs.symlinkSync(path.join(root, 'node_modules'), modulesLink, 'junction');
}

const names = ['bai1', 'bai2', 'bai3', 'bai4', 'bai5',
  'bai1_vn', 'bai2_vn', 'bai3_vn'];

async function check(name, port) {
  const entry = path.join(root, 'node_modules', 'node-red', 'red.js');
  const args = [entry, '--userDir', userDir, '--settings',
    path.join(root, 'nodered-settings.js'), '--port', String(port),
    path.join(root, name, 'flows.json')];
  const child = spawn(process.execPath, args, {
    cwd: root, windowsHide: true,
    env: { ...process.env, NODE_RED_TELEMETRY: 'false' },
    stdio: ['ignore', 'pipe', 'pipe'],
  });
  let output = '';
  child.stdout.on('data', data => { output += data.toString(); });
  child.stderr.on('data', data => { output += data.toString(); });
  try {
    const deadline = Date.now() + 25000;
    while (Date.now() < deadline) {
      if (child.exitCode !== null) break;
      try {
        const response = await fetch(`http://127.0.0.1:${port}/ui/`,
          { signal: AbortSignal.timeout(1500) });
        if (response.ok) {
          const html = await response.text();
          if (html.length > 100 && !output.includes('[error]')) {
            console.log(`${name}: dashboard HTTP ${response.status} OK`);
            return;
          }
        }
      } catch (_) { /* Node-RED may still be starting. */ }
      await new Promise(resolve => setTimeout(resolve, 500));
    }
    throw new Error(`${name}: dashboard did not start\n${output.slice(-2500)}`);
  } finally {
    child.kill();
    await Promise.race([
      new Promise(resolve => child.once('exit', resolve)),
      new Promise(resolve => setTimeout(resolve, 3000)),
    ]);
  }
}

(async () => {
  for (let i = 0; i < names.length; i++) await check(names[i], 18910 + i);
})().catch(error => { console.error(error); process.exitCode = 1; });
