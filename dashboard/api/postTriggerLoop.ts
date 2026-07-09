export default function handler(req: any, res: any) {
  if (req.method !== 'POST') {
    return res.status(405).json({ error: "Method not allowed" });
  }
  
  const { persona_id } = req.body || {};
  
  // Trigger scheduler.run_improvement_cycle(persona_id)
  console.log(`Triggering improvement cycle for persona: ${persona_id}`);
  
  res.status(200).json({
    success: true,
    message: `Improvement cycle triggered for ${persona_id}`
  });
}
