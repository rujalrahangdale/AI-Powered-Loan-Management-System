const express = require('express');
const http = require('http');
const { createProxyMiddleware } = require('http-proxy-middleware');

const app = express();
const server = http.createServer(app);

const TARGETS = {
  frontend: 'http://127.0.0.1:3000',
  backend: 'http://127.0.0.1:8001',
  phase2: 'http://127.0.0.1:8502',
  phase4: 'http://127.0.0.1:8501',
};

app.get('/_gateway/health', (_req, res) => {
  res.json({
    status: 'ok',
    routes: {
      '/': TARGETS.frontend,
      '/api': TARGETS.backend,
      '/phase2': TARGETS.phase2,
      '/phase4': TARGETS.phase4,
      '/phase5': TARGETS.frontend,
    },
  });
});

const apiProxy = createProxyMiddleware({
  target: TARGETS.backend,
  pathRewrite: (path) => `/api${path}`,
  changeOrigin: true,
  ws: true,
  secure: false,
  logLevel: 'warn',
});

const phase2Proxy = createProxyMiddleware({
  target: TARGETS.phase2,
  changeOrigin: true,
  ws: true,
  secure: false,
  logLevel: 'warn',
});

const phase4Proxy = createProxyMiddleware({
  target: TARGETS.phase4,
  changeOrigin: true,
  ws: true,
  secure: false,
  logLevel: 'warn',
});

const frontendProxy = createProxyMiddleware({
  target: TARGETS.frontend,
  changeOrigin: true,
  ws: true,
  secure: false,
  logLevel: 'warn',
});

app.use('/api', apiProxy);
app.use('/phase2', phase2Proxy);
app.use('/phase4', phase4Proxy);
app.use('/', frontendProxy);

server.on('upgrade', apiProxy.upgrade);
server.on('upgrade', phase2Proxy.upgrade);
server.on('upgrade', phase4Proxy.upgrade);
server.on('upgrade', frontendProxy.upgrade);

const port = process.env.GATEWAY_PORT || 8080;
server.listen(port, () => {
  console.log(`Gateway running at http://127.0.0.1:${port}`);
  console.log('Routes:');
  console.log('  /       -> frontend (phase 1 UI)');
  console.log('  /api    -> backend (phase 1+3 API)');
  console.log('  /phase2 -> streamlit RAG (phase 2)');
  console.log('  /phase4 -> streamlit MCP chat (phase 4)');
  console.log('  /phase5 -> frontend Phase 5 underwriting page');
});
