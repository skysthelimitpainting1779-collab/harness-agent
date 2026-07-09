from http.server import BaseHTTPRequestHandler
import json

class handler(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.send_header('Content-type', 'application/json')
        self.end_headers()
        
        # This is a mock json-render spec that acts as the Dashboard
        # In a real environment, this would query Turso/harness.db
        spec = {
            "type": "Dashboard",
            "props": {
                "title": "Harness Operator Control Plane",
                "stats": [
                    {"label": "Active Personas", "value": 3},
                    {"label": "Pending Meta-Proposals", "value": 1},
                    {"label": "Weakness Clusters", "value": 12}
                ],
                "proposals": [
                    {
                        "id": "prop_1",
                        "status": "pending_approval",
                        "description": "Increase max_tokens for Municipal Bidder due to 40% truncation failures.",
                        "delta_in": 0.05,
                        "delta_ho": 0.03
                    }
                ]
            }
        }
        
        self.wfile.write(json.dumps(spec).encode('utf-8'))
