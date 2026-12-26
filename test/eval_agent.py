import json
import sys
import time
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
sys.path.append(str(ROOT_DIR))

from app.agent.graph import agent_app

#Gemini
def _value_matches(expected, rows: list[dict]) -> bool:
    # verifica si el valor esperado aparece en alguna celda de las filas devueltas
    for row in rows:
        for val in row.values():
            if val is None:
                continue
            if isinstance(expected, (int, float)):
                try:
                    if abs(float(val) - float(expected)) < 0.01:
                        return True
                except (ValueError, TypeError):
                    continue
            else:
                if str(expected).lower() in str(val).lower():
                    return True
    return False

def main():
    eval_path = ROOT_DIR / "data" / "eval_questions.json"
    with open(eval_path, "r", encoding="utf-8") as f:
        cases = json.load(f)

    passed = 0
    first_try = 0
    total_ms = 0.0
    results = []

    print(f"[+] Evaluando {len(cases)} casos...\n")

    for case in cases:
        t0 = time.perf_counter()
        res = agent_app.invoke(
            {
                "question": case["question"],
                "max_attempts": 3,
            }
        )
        latency_ms = (time.perf_counter() - t0) * 1000
        total_ms += latency_ms

        rows = (res.get("sql_result") or {}).get("rows", [])
        ok = res.get("error") is None and any(
            _value_matches(exp, rows) for exp in case["expected_values"]
        )

        if ok:
            passed += 1
        if ok and res.get("attempts") == 1:
            first_try += 1

        status = "PASS" if ok else "FAIL"
        print(
            f"[{status}] #{case['id']} | intentos={res.get('attempts')} | "
            f"{latency_ms:.0f}ms | SQL: {res.get('sql_query')}"
        )

        results.append(
            {
                "id": case["id"],
                "question": case["question"],
                "passed": ok,
                "attempts": res.get("attempts"),
                "latency_ms": round(latency_ms, 1),
                "sql_query": res.get("sql_query"),
                "error": res.get("error"),
            }
        )

    n = len(cases)
    summary = {
        "total_cases": n,
        "execution_accuracy": round((passed / n) * 100, 1),
        "first_pass_rate": round((first_try / n) * 100, 1),
        "avg_latency_ms": round(total_ms / n, 1),
        "results": results,
    }

    out_path = ROOT_DIR / "data" / "eval_results.json"
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2, ensure_ascii=False)

    print("\n=== RESUMEN ===")
    print(f"Execution Accuracy: {summary['execution_accuracy']}% ({passed}/{n})")
    print(f"First-Pass Rate:    {summary['first_pass_rate']}% ({first_try}/{n})")
    print(f"Avg Latency:        {summary['avg_latency_ms']} ms")
    print(f"Guardado en:        {out_path}")


if __name__ == "__main__":
    main()

# tiro 3 joins para 
# [+] MCP Server -> ok query. 
# [PASS] #7 | intentos=1 | 9249ms | SQL: SELECT c.city FROM customers c 
# JOIN orders o ON c.id = o.customer_id JOIN order_items oi ON o.id = oi.order_id JOIN products p ON p.id = oi.product_id WHERE c.name = 'Ana Torres'

# === RESUMEN ===
# Execution Accuracy: 100.0% (8/8)
# First-Pass Rate:    100.0% (8/8)
# Avg Latency:        8338.6 ms

# python -m test.eval_agent
