export default function handler(req, res) {
  res.setHeader('Content-Type', 'text/event-stream');
  res.setHeader('Cache-Control', 'no-cache');
  res.setHeader('Connection', 'keep-alive');

  // Enforce write permission block: UI only listens
  if (req.method !== 'GET') {
    res.status(405).json({ error: 'Method Not Allowed' });
    return;
  }

  const sendEvent = (data) => {
    res.write(`data: ${JSON.stringify(data)}\n\n`);
  };

  // Simulate streaming real-time JSON Patch updates
  const interval = setInterval(() => {
    sendEvent({
      type: 'PATCH_UPDATE',
      patch: [{ op: "replace", path: "/personas/qa/cost", value: 0.1 }]
    });
  }, 5000);

  req.on('close', () => {
    clearInterval(interval);
  });
}
