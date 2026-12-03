const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');

const root = path.resolve(__dirname, '..');
for (const name of fs.readdirSync(root)) {
  if (!/^bai[1-5](_vn)?$/.test(name)) continue;
  const nodes = JSON.parse(fs.readFileSync(path.join(root, name, 'flows.json'), 'utf8'));
  const functions = nodes.filter(node => node.type === 'function');
  for (const node of functions) new Function('msg', 'flow', node.func);

  const state = new Map();
  const context = { set: (key, value) => state.set(key, value), get: key => state.get(key) };
  const command = new Function('msg', 'flow', functions.find(node => node.name === 'Ghi mốc gửi lệnh').func);
  const feedback = new Function('msg', 'flow', functions.find(node => node.name === 'Trạng thái thật và RTT').func);
  const sent = command({ payload: '1' }, context);
  assert.equal(sent.topic, `iot_lab8/smart_env/${name}/v3/set`);
  assert.equal(sent.payload, '1');
  const [switchUpdate, status, latency] = feedback({ payload: '1' }, context);
  assert.equal(switchUpdate.payload, '1');
  assert.match(status.payload, /BẬT/);
  assert.match(latency.payload, /App → ESP32 → App:/);
  assert.equal(state.get('pendingSince'), null);
  const [physicalSwitch, , physicalStatus] = feedback({ payload: '0' }, context);
  assert.equal(physicalSwitch.payload, '0');
  assert.match(physicalStatus.payload, /ESP32/);
  console.log(`${name}: command, acknowledgement, physical update OK`);
}
