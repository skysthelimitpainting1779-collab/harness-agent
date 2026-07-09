import { NextResponse } from 'next/server';
import { createClient } from '@libsql/client';
import path from 'path';

export async function GET() {
  try {
    // Determine the absolute path to harness.db in the project root
    const dbPath = path.resolve(process.cwd(), '../harness.db');
    
    // Connect using @tursodatabase/serverless
    const client = createClient({
      url: `file:${dbPath}`,
    });

    const personas = await client.execute("SELECT COUNT(*) as count FROM personas");
    const mcpLogs = await client.execute("SELECT COUNT(*) as count FROM mcp_tool_log");
    const circuitBreakers = await client.execute("SELECT COUNT(*) as count FROM system_events WHERE event_type = 'circuit_breaker_tripped'");
    
    // Fetch memories and events
    const memories = await client.execute("SELECT persona_id, memory_type, content FROM memories ORDER BY created_at DESC LIMIT 5");
    const events = await client.execute("SELECT event_type, payload FROM system_events ORDER BY created_at DESC LIMIT 5");

    return NextResponse.json({
      personas: personas.rows[0].count,
      mcpLogs: mcpLogs.rows[0].count,
      circuitBreakers: circuitBreakers.rows[0].count,
      memories: memories.rows,
      events: events.rows,
    });
  } catch (err: any) {
    return NextResponse.json({ error: err.message }, { status: 500 });
  }
}
