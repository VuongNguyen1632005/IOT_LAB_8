module.exports = {
  uiPort: process.env.PORT || 1880,
  flowFilePretty: true,
  credentialSecret: "iot-lab8-smart-env-secret",
  ui: { path: "ui" },
  logging: { console: { level: "info", metrics: false, audit: false } },
  editorTheme: {
    projects: { enabled: false },
    page: { title: "IoT Lab 8 - Node-RED" }
  }
};
