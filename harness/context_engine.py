from harness.memory_manager import get_relevant_memories
from harness.db import db_query

def build_context(persona: dict, task: dict) -> list[dict]:
    persona_id = persona.get("id")
    
    # Fetch local memories
    memories = get_relevant_memories(persona_id, None, ["episodic", "semantic", "procedural", "meta"], 10)
    
    # Fetch active subscriptions/updates from knowledge_graph
    sql = """
        SELECT k.node_id, k.summary, k.payload 
        FROM kg_nodes k
        JOIN kg_subscriptions s ON k.node_id = s.node_id
        WHERE s.persona_id = ?
    """
    try:
        kg_nodes = db_query(sql, [persona_id])
    except Exception:
        kg_nodes = []
        
    context_items = []
    
    for m in memories:
        context_items.append({
            "id": m.get("id"),
            "weight": m.get("weight", 1.0),
            "created_at": m.get("created_at", 0),
            "content": f"Memory: {m.get('content')}"
        })
        
    for k in kg_nodes:
        context_items.append({
            "id": k.get("node_id"),
            "weight": 1.0,
            "created_at": 0,
            "content": f"Graph Node ({k.get('node_id')}): {k.get('summary')}"
        })
        
    # Sort by weight DESC, recency (created_at) DESC, then id
    context_items.sort(key=lambda x: (-x["weight"], -x["created_at"], x["id"]))
    
    # Deduplicate near-duplicates
    seen = set()
    deduped = []
    for item in context_items:
        if item["content"] not in seen:
            seen.add(item["content"])
            deduped.append(item)
            
    # Truncate bullets to fit strict global token budget
    budget = 1000
    current_tokens = 0
    final_context = []
    
    for item in deduped:
        toks = len(item["content"].split())
        if current_tokens + toks <= budget:
            final_context.append(item)
            current_tokens += toks
        else:
            break
            
    return final_context
