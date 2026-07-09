import { defineCatalog } from '@json-render/core';
import { defineRegistry, schema } from '@json-render/react';
import React from 'react';
import { z } from 'zod';

export const catalog = defineCatalog(schema, {
  components: {
    Heading: {
      props: z.object({
        text: z.string()
      })
    },
    MetricsCard: {
      props: z.object({
        title: z.string(),
        value: z.string(),
        trend: z.string()
      })
    },
    MemoryCard: {
      props: z.object({
        persona: z.string(),
        type: z.string(),
        content: z.string()
      })
    },
    EventCard: {
      props: z.object({
        event: z.string(),
        payload: z.string()
      })
    },
    Container: {
      props: z.object({})
    }
  },
  actions: {}
});

export const registry = defineRegistry(catalog, {
  components: {
    Heading: ({ props: { text } }: any) => (
      <h2 className="text-2xl font-semibold text-transparent bg-clip-text bg-gradient-to-r from-blue-500 to-indigo-600 mb-6 drop-shadow-sm">{text}</h2>
    ),
    MetricsCard: ({ props: { title, value, trend } }: any) => (
      <div className="flex items-center justify-between p-6 mb-4 transition-all duration-300 transform bg-white border border-gray-200 rounded-xl hover:scale-105 hover:shadow-xl hover:-translate-y-1 group">
        <div>
          <h3 className="text-sm font-medium text-gray-500 uppercase tracking-wider">{title}</h3>
          <p className="mt-2 text-4xl font-extrabold text-gray-800 drop-shadow-sm">{value}</p>
        </div>
        <div className={`flex items-center justify-center w-12 h-12 rounded-full shadow-inner ${trend === 'up' ? 'bg-green-100 text-green-600' : trend === 'down' ? 'bg-red-100 text-red-600' : 'bg-gray-100 text-gray-600'}`}>
          {trend === 'up' ? '↑' : trend === 'down' ? '↓' : '→'}
        </div>
      </div>
    ),
    MemoryCard: ({ props: { persona, type, content } }: any) => (
      <div className="p-4 mb-4 border border-blue-200 rounded-lg bg-blue-50">
        <div className="flex justify-between items-center mb-2">
          <span className="font-bold text-blue-800">{persona}</span>
          <span className="px-2 py-1 text-xs font-semibold text-blue-600 bg-blue-100 rounded-full">{type}</span>
        </div>
        <p className="text-sm text-gray-700 italic">"{content}"</p>
      </div>
    ),
    EventCard: ({ props: { event, payload } }: any) => (
      <div className="p-4 mb-4 border border-purple-200 rounded-lg bg-purple-50">
        <h4 className="font-bold text-purple-800 mb-1">{event}</h4>
        <pre className="text-xs text-purple-600 overflow-x-auto">{payload}</pre>
      </div>
    ),
    Container: ({ props: { children } }: any) => (
      <div className="flex flex-col space-y-4">{children}</div>
    )
  }
});
