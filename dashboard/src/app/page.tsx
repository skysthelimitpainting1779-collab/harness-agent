'use client';
import { useEffect, useState } from 'react';
import { Renderer, StateProvider, VisibilityProvider } from '@json-render/react';
import { registry } from '../../registry';

export default function Home() {
  const [spec, setSpec] = useState(null);

  useEffect(() => {
    fetch('/api/harness')
      .then(res => res.json())
      .then(data => setSpec(data))
      .catch(err => console.error("Failed to load harness spec", err));
  }, []);

  if (!spec) return <div className="p-10 font-mono text-gray-500">Loading Harness Control Plane...</div>;

  return (
    <main className="min-h-screen bg-black text-white p-12">
      <div className="max-w-6xl mx-auto border border-gray-800 p-8 rounded-lg shadow-2xl">
        <StateProvider initialState={{}}>
          <VisibilityProvider>
            <Renderer spec={spec} registry={registry} />
          </VisibilityProvider>
        </StateProvider>
      </div>
    </main>
  );
}
