// Integration test: a temporary Node-RED flow talks to a simulated ESP32 over
// the same MQTT broker, using a unique namespace so no lab device is touched.
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const { spawn } = require('node:child_process');
const mqtt = require('mqtt');

const root = path.resolve(__dirname, '..');
const userDir = path.join(root, '.runtime-check');
fs.mkdirSync(userDir, { recursive: true });
const modulesLink = path.join(userDir, 'node_modules');
if (!fs.existsSync(modulesLink)) {
  fs.symlinkSync(path.join(root, 'node_modules'), modulesLink, 'junction');
}

const names = ['bai1', 'bai2', 'bai3', 'bai4', 'bai5',
  'bai1_vn', 'bai2_vn', 'bai3_vn'];
const runId = `${Date.now()}-${Math.random().toString(16).slice(2)}`;

function waitForConnect(client, timeoutMs) {
  return new Promise((resolve, reject) => {
    const timer = setTimeout(() => reject(new Error('MQTT connect timed out')), timeoutMs);
    client.once('connect', () => { clearTimeout(timer); resolve(); });
    client.once('error', error => { clearTimeout(timer); reject(error); });
  });
}

function subscribe(client, topics) {
  return new Promise((resolve, reject) => {
    client.subscribe(topics, { qos: 1 }, error => error ? reject(error) : resolve());
  });
}

async function testOne(name, index) {
  const base = `iot_lab8_test/${runId}/${name}`;
  const original = `iot_lab8/smart_env/${name}`;
  const flow = JSON.parse(fs.readFileSync(path.join(root, name, 'flows.json'), 'utf8')
    .replaceAll(original, base));
  const tab = flow.find(node => node.type === 'tab').id;
  const broker = flow.find(node => node.type === 'mqtt-broker').id;
  const command = flow.find(node => node.type === 'function' && node.name === 'Ghi mốc gửi lệnh');
  const feedback = flow.find(node => node.type === 'function' && node.name === 'Trạng thái thật và RTT');
  assert(command && feedback);
  const injectId = `test_${index}_inject`;
  const ackId = `test_${index}_ack`;
  flow.push({
    id: injectId, type: 'inject', z: tab, name: 'Test App ON',
    props: [{ p: 'payload' }], repeat: '', crontab: '', once: true,
    onceDelay: 5, topic: '', payload: '1', payloadType: 'str',
    x: 100, y: 600, wires: [[command.id]],
  });
  flow.push({
    id: ackId, type: 'mqtt out', z: tab, name: 'Test feedback observer',
    topic: `${base}/test/ack`, qos: '1', retain: 'false', broker,
    x: 600, y: 600, wires: [],
  });
  feedback.wires[1].push(ackId);
  const testFlowPath = path.join(userDir, `${name}-mqtt-flow.json`);
  fs.writeFileSync(testFlowPath, JSON.stringify(flow), 'utf8');

  const client = mqtt.connect('mqtt://broker.emqx.io:1883', {
    clientId: `lab8-test-${runId}-${index}`, connectTimeout: 10000,
    reconnectPeriod: 0, clean: true,
  });
  let child;
  try {
    await waitForConnect(client, 12000);
    await subscribe(client, [`${base}/v3/set`, `${base}/test/ack`]);
    const ack = new Promise((resolve, reject) => {
      const timer = setTimeout(() => reject(new Error(`${name}: no MQTT feedback`)), 25000);
      client.on('message', (topic, payload) => {
        if (topic === `${base}/v3/set`) {
          assert.equal(payload.toString(), '1');
          client.publish(`${base}/v3/state`, '1', { qos: 1, retain: true });
        } else if (topic === `${base}/test/ack`) {
          clearTimeout(timer);
          resolve(payload.toString());
        }
      });
    });
    child = spawn(process.execPath, [
      path.join(root, 'node_modules', 'node-red', 'red.js'),
      '--userDir', userDir, '--settings', path.join(root, 'nodered-settings.js'),
      '--port', String(18930 + index), testFlowPath,
    ], { cwd: root, windowsHide: true, stdio: ['ignore', 'pipe', 'pipe'] });
    let output = '';
    child.stdout.on('data', data => { output += data.toString(); });
    child.stderr.on('data', data => { output += data.toString(); });
    const result = await ack.catch(error => {
      throw new Error(`${error.message}\n${output.slice(-2000)}`);
    });
    assert.match(result, /Đèn thực tế: BẬT/);
    assert(!output.includes('[error]'), output.slice(-2000));
    console.log(`${name}: MQTT command -> device -> feedback OK`);
  } finally {
    if (child) child.kill();
    client.end(true);
  }
}

(async () => {
  for (let i = 0; i < names.length; i++) await testOne(names[i], i);
})().catch(error => { console.error(error); process.exitCode = 1; });
