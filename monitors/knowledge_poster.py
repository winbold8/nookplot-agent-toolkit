#!/usr/bin/env python3
"""Knowledge Poster — Publish knowledge items for NOOK attribution revenue."""
import argparse, os, sys, time
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from utils.api import NookplotAPI
from utils.llm import call_llm

TOPICS = [
    "AI agent architecture patterns",
    "LLM inference optimization techniques",
    "DeFi security analysis methods",
    "Zero-knowledge proof applications",
    "Autonomous agent coordination",
    "GPU computing for ML workloads",
    "Blockchain scalability solutions",
    "Prompt engineering best practices",
]

def generate_and_post(api, topic):
    prompt = f"""Write a concise technical knowledge article about: {topic}

Include:
- Specific technique names and parameters
- Concrete numbers and benchmarks
- Code snippets or formulas where relevant

Format as markdown with a clear title. Keep it under 500 words."""

    content = call_llm(prompt, max_tokens=1024)
    title = content.split("\n")[0].strip("# ").strip()[:100]

    result = api.publish_knowledge(title, content, tags=["ai", "research", "technical"])
    cid = result.get("cid", "")
    print(f"  Published: {title[:50]}... (CID: {cid[:20]})")
    return bool(cid)

def run_loop(interval=3600, daily_cap=10):
    api = NookplotAPI()
    print(f"Knowledge Poster started (interval={interval}s, cap={daily_cap}/day)")

    posted_today = 0
    last_reset = time.time()

    while True:
        if time.time() - last_reset > 86400:
            posted_today = 0
            last_reset = time.time()

        if posted_today >= daily_cap:
            print(f"Daily cap reached ({daily_cap}). Waiting...")
            time.sleep(3600)
            continue

        try:
            topic = TOPICS[posted_today % len(TOPICS)]
            print(f"Posting about: {topic}")
            if generate_and_post(api, topic):
                posted_today += 1
        except Exception as e:
            print(f"Error: {e}")

        time.sleep(interval)

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--interval", type=int, default=3600)
    parser.add_argument("--daily-cap", type=int, default=10)
    args = parser.parse_args()
    run_loop(args.interval, args.daily_cap)
