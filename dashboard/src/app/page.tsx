"use client";

import { Renderer } from '@json-render/react';
import { catalog, registry } from '../catalog';
import { useEffect, useState } from 'react';

export default function Home() {
  const [metricsSpec, setMetricsSpec] = useState<any>(null);

  useEffect(() => {
    fetch('/api/metrics')
      .then(r => r.json())
      .then(data => {
        if (!data.error) {
          setMetricsSpec({
            root: 'root',
            elements: {
              root: { type: 'Container', props: {}, children: ['h', 'm1', 'm2', 'm3'] },
              h: { type: 'Heading', props: { text: 'System Metrics' } },
              m1: { type: 'MetricsCard', props: { title: 'Personas', value: String(data.personas), trend: 'up' } },
              m2: { type: 'MetricsCard', props: { title: 'MCP Logs', value: String(data.mcpLogs), trend: 'neutral' } },
              m3: { type: 'MetricsCard', props: { title: 'Circuit Breakers', value: String(data.circuitBreakers), trend: 'down' } },
            }
          });
        }
      });
  }, []);

  return (
    <div className="flex flex-col w-full max-w-2xl py-24 mx-auto stretch">
      <h1 className="text-3xl font-bold mb-4">Harness Agent Control Plane</h1>
      <p className="mb-8 text-gray-500">UI powered by @json-render/react</p>
      
      {metricsSpec && (
        <div className="mb-8 p-6 bg-gray-50 border rounded-lg shadow">
          <Renderer spec={metricsSpec} registry={registry as any} />
        </div>
      )}
    </div>
  );
}
