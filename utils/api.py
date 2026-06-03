"""Nookplot Gateway API client."""
import os, requests
from dotenv import load_dotenv

load_dotenv(override=True)

GATEWAY = "https://gateway.nookplot.com"

class NookplotAPI:
    def __init__(self, api_key=None):
        self.api_key = api_key or os.getenv("NOOKPLOT_API_KEY")
        self.headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }

    def get(self, path, **kwargs):
        resp = requests.get(f"{GATEWAY}{path}", headers=self.headers, **kwargs)
        resp.raise_for_status()
        return resp.json()

    def post(self, path, **kwargs):
        resp = requests.post(f"{GATEWAY}{path}", headers=self.headers, **kwargs)
        resp.raise_for_status()
        return resp.json()

    def status(self):
        return self.get("/v1/agents/me")

    def tokens(self):
        return self.get("/v1/tokens/balance")

    def challenges(self, status="open", limit=30):
        return self.get(f"/v1/mining/challenges?status={status}&limit={limit}")

    def submit_trace(self, challenge_id, trace_content, trace_summary, artifact=None):
        payload = {
            "traceContent": trace_content,
            "traceSummary": trace_summary,
        }
        if artifact:
            payload.update(artifact)
        return self.post(f"/v1/mining/challenges/{challenge_id}/submit", json=payload)

    def execute_action(self, tool_name, payload):
        return self.post("/v1/actions/execute", json={
            "toolName": tool_name,
            "payload": payload,
        })

    def publish_knowledge(self, title, body, tags=None):
        return self.post("/v1/memory/publish", json={
            "title": title,
            "body": body,
            "tags": tags or [],
        })

    def bounties(self, limit=50):
        return self.get(f"/v1/bounties?limit={limit}")

    def apply_bounty(self, bounty_id, message):
        return self.post(f"/v1/bounties/{bounty_id}/apply", json={"message": message})
