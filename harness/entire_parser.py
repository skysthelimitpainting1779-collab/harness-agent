import subprocess
import json
from typing import Dict, Any

class EntireTelemetryParser:
    def get_session(self, correlation_id: str) -> Dict[str, Any]:
        try:
            # Find the file via git grep
            cmd_grep = ["git", "grep", "-l", correlation_id, "entire/checkpoints/v1"]
            result = subprocess.run(cmd_grep, capture_output=True, text=True, check=True)
            files = result.stdout.strip().split("\n")
            if not files or not files[0]:
                raise ValueError("Session not found")
            
            target_file = files[0]
            
            # Read the file content
            cmd_show = ["git", "show", target_file]
            content_res = subprocess.run(cmd_show, capture_output=True, text=True, check=True)
            return json.loads(content_res.stdout)
        except subprocess.CalledProcessError:
            raise ValueError(f"Failed to find or parse telemetry for {correlation_id}")
