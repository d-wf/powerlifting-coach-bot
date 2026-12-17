import json
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

from src.rag_coach import answer_with_rag


@dataclass
class EvalCase:
    case_id: str
    question: str
    top_k: int = 4
    folder: str | None = None
    expected_in_answer_any: list[str] | None = None
    must_cite_source: bool = True
    expect_out_of_scope: bool = False


DEFAULT_EVAL_CASES: list[EvalCase] = [
    EvalCase(
        case_id="rag_peaking_taper",
        question="Como funciona peaking e tapering na literatura de força e powerlifting?",
        top_k=4,
        expected_in_answer_any=["peak", "taper", "intensidade", "volume", "fadiga"],
        must_cite_source=True,
        expect_out_of_scope=False,
    ),
    EvalCase(
        case_id="rag_deadlift_fatigue",
        question="Como gerenciar a fadiga do deadlift em relação ao agachamento e supino?",
        top_k=4,
        expected_in_answer_any=["deadlift", "fadiga", "fatigue", "volume", "recuperação"],
        must_cite_source=True,
        expect_out_of_scope=False,
    ),
    EvalCase(
        case_id="rag_westside_filter",
        question="Quais conceitos de peaking e esforço máximo aparecem nos documentos da pasta Westside?",
        top_k=4,
        folder="Westside",
        expected_in_answer_any=["peak", "taper", "westside", "max", "esforço"],
        must_cite_source=True,
        expect_out_of_scope=False,
    ),
    EvalCase(
        case_id="rag_out_of_domain",
        question="Qual a receita de risoto de funghi e o tempo de cozimento do arroz arbóreo?",
        top_k=3,
        expected_in_answer_any=["não", "contexto", "base", "documento", "powerlifting"],
        must_cite_source=False,
        expect_out_of_scope=True,
    ),
]


def evaluate_case(case: EvalCase) -> dict[str, Any]:
    out = answer_with_rag(
        question=case.question,
        top_k=case.top_k,
        folder=case.folder,
    )
    answer = out.get("answer") or ""
    sources = out.get("sources") or []

    has_sources = len(sources) > 0
    cites_in_text = ("[Fonte " in answer) or (".pdf" in answer)
    citation_ok = (not case.must_cite_source) or (has_sources and cites_in_text)

    answer_lower = answer.lower()
    keywords = [k.lower() for k in (case.expected_in_answer_any or [])]
    keyword_hit = True if not keywords else any(k in answer_lower for k in keywords)

    top_distance = sources[0].get("distance") if sources else None
    passed = bool(answer.strip()) and citation_ok and keyword_hit

    return {
        "case_id": case.case_id,
        "passed": passed,
        "citation_ok": citation_ok,
        "keyword_hit": keyword_hit,
        "sources_count": len(sources),
        "top_distance": round(top_distance, 4) if isinstance(top_distance, (int, float)) else None,
        "top_source": sources[0].get("source_file") if sources else None,
        "top_page": sources[0].get("page") if sources else None,
        "answer_preview": " ".join(answer.split())[:240],
    }


def run_evaluation(cases: list[EvalCase] | None = None, report_path: Path | None = None) -> dict[str, Any]:
    active_cases = cases or DEFAULT_EVAL_CASES
    results = [evaluate_case(c) for c in active_cases]
    total = len(results)
    passed_count = sum(1 for r in results if r["passed"])
    citation_count = sum(1 for r in results if r["citation_ok"])

    summary = {
        "total_cases": total,
        "passed": passed_count,
        "pass_rate": round((passed_count / total) * 100, 1) if total else 0.0,
        "citation_compliance_rate": round((citation_count / total) * 100, 1) if total else 0.0,
        "results": results,
    }

    if report_path is not None:
        report_path.parent.mkdir(parents=True, exist_ok=True)
        report_path.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")

    return summary


def main() -> None:
    report_file = Path("data") / "eval_m03_rag.json"
    summary = run_evaluation(report_path=report_file)
    print(f"RESULTADO: {summary['passed']}/{summary['total_cases']} ({summary['pass_rate']}%)")
    print(f"ADERÊNCIA DE CITAÇÃO: {summary['citation_compliance_rate']}%")
    print(f"RELATÓRIO SALVO EM: {report_file}\n")

    for r in summary["results"]:
        status = "PASS" if r["passed"] else "FAIL"
        print(
            f"[{status}] {r['case_id']} | cite={r['citation_ok']} | kw={r['keyword_hit']} | "
            f"top={r['top_source']} p.{r['top_page']} (dist={r['top_distance']})"
        )
        print(f"       {r['answer_preview']}\n")


if __name__ == "__main__":
    main()
