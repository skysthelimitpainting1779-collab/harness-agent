import React from 'react';

export const registry = {
  Dashboard: ({ title, stats, proposals }: any) => (
    <div className="space-y-8 font-sans">
      <h1 className="text-4xl font-bold tracking-tight text-transparent bg-clip-text bg-gradient-to-r from-blue-400 to-emerald-400">
        {title}
      </h1>
      
      <div className="grid grid-cols-3 gap-6">
        {stats.map((stat: any, i: number) => (
          <div key={i} className="bg-gray-900 border border-gray-800 p-6 rounded-xl flex flex-col items-center justify-center transition-transform hover:scale-105">
            <span className="text-gray-400 text-sm uppercase tracking-widest">{stat.label}</span>
            <span className="text-5xl font-black mt-2">{stat.value}</span>
          </div>
        ))}
      </div>

      <div className="mt-12">
        <h2 className="text-2xl font-semibold mb-6 border-b border-gray-800 pb-2">Pending Meta-Proposals</h2>
        <div className="space-y-4">
          {proposals.map((prop: any) => (
            <div key={prop.id} className="bg-gray-900 border border-gray-800 p-6 rounded-lg flex justify-between items-center">
              <div>
                <p className="text-lg font-medium">{prop.description}</p>
                <div className="flex gap-4 mt-2 text-sm text-gray-400">
                  <span>Δ in: <strong className="text-emerald-400">+{prop.delta_in}</strong></span>
                  <span>Δ ho: <strong className="text-emerald-400">+{prop.delta_ho}</strong></span>
                </div>
              </div>
              <button className="bg-blue-600 hover:bg-blue-700 px-6 py-2 rounded-md font-bold transition-colors">
                Approve & Deploy
              </button>
            </div>
          ))}
        </div>
      </div>
    </div>
  )
};
