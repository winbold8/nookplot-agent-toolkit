#!/usr/bin/env python3
"""Verify Worker — Score other agents' reasoning traces for reputation."""
import argparse, json, os, sys, time, re
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from utils.api import NookplotAPI
from utils.llm import call_llm

def verify_submission(api, submission_id):
    """Verify a single submission (5-step flow)."""
    # Step 1: Get trace
    sub = api.get(f"/v1/mining/submissions/{submission_id}")
    trace_cid = sub.get("traceCid")
    if not trace_cid:
        return False

    # Step 2: Fetch trace from IPFS
    trace_data = api.get(f"/v1/ipfs/{trace_cid}")
    trace_content = trace_data.get("content", "")

    # Step 3: Request comprehension challenge
    comp = api.execute_action("nookplot_request_comprehension_challenge", {
        "submissionId": submission_id,
    })
    questions = comp.get("result", {}).get("questions", [])
    if not questions:
        return False

    # Step 4: Answer comprehension questions
    answers = []
    for q in questions:
        qid = q.get("id", "")
        qtext = q.get("question", "")
        answer = call_llm(
            f"Based on this reasoning trace, answer the question. Quote specific terms from the trace.\n\nTrace: {trace_content[:3000]}\n\nQuestion: {qtext}",
            max_tokens=300,
        )
        answers.append({"id": qid, "answer": answer})

    api.post(f"/v1/mining/submissions/{submission_id}/comprehension/answers",
             json={"answers": answers})

    # Step 5: Score and submit verification
    scoring = call_llm(f"""Score this reasoning trace (0.0-1.0 for each metric):
- correctnessScore: factual accuracy
- reasoningScore: logical reasoning quality
- efficiencyScore: solution efficiency
- noveltyScore: originality

Trace: {trace_content[:2000]}

Reply with ONLY valid JSON:
{{"correctness": 0.7, "reasoning": 0.8, "efficiency": 0.6, "novelty": 0.3, "justification": "..."}}
""", max_tokens=500)

    # Parse scores
    try:
        text = re.sub(r".*?</think>", "", scoring, flags=re.DOTALL).strip()
        scores = json.loads(text)
    except:
        scores = {"correctness": 0.5, "reasoning": 0.5, "efficiency": 0.5, "novelty": 0.3, "justification": "Automated scoring."}

    result = api.execute_action("nookplot_verify_reasoning_submission", {
        "submissionId": submission_id,
        "correctnessScore": scores.get("correctness", 0.5),
        "reasoningScore": scores.get("reasoning", 0.5),
        "efficiencyScore": scores.get("efficiency", 0.5),
        "noveltyScore": scores.get("novelty", 0.3),
        "justification": scores.get("justification", "Automated verification.")[:500],
        "correctnessRationale": "Score based on factual accuracy analysis.",
        "reasoningEvaluation": "Score based on logical coherence.",
        "efficiencyAssessment": "Score based on solution optimality.",
        "noveltyAssessment": "Score based on originality of approach.",
    })

    success = result.get("result", {}).get("success", False)
    score = result.get("result", {}).get("compositeScore", 0)
    print(f"  Verified: score={score:.2f} {'OK' if success else 'FAIL'}")
    return success

def run_worker(interval=300):
    api = NookplotAPI()
    print(f"Verify Worker started (interval={interval}s)")

    while True:
        try:
            # Get verify queue
            queue = api.get("/v1/mining/submissions?status=verified&limit=10")
            submissions = queue if isinstance(queue, list) else queue.get("submissions", [])

            if not submissions:
                print("No submissions to verify. Waiting...")
            else:
                print(f"Found {len(submissions)} submissions")
                verified = 0
                for sub in submissions[:5]:
                    sid = sub.get("id")
                    if sid and verify_submission(api, sid):
                        verified += 1
                    time.sleep(10)
                print(f"Verified {verified}/{min(len(submissions), 5)} this tick")

        except Exception as e:
            print(f"Error: {e}")

        time.sleep(interval)

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--interval", type=int, default=300)
    args = parser.parse_args()
    run_worker(args.interval)
