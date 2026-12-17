import pytest

from src.coach_agent import TOOL_DEFINITIONS
from src.coach_tools import estimate_1rm, working_weight_from_1rm
from src.rag_eval import EvalCase, evaluate_case


def test_estimate_1rm_single_and_multi_rep():
    single = estimate_1rm(160.0, 1)
    assert single["average_1rm_kg"] == 160.0

    multi = estimate_1rm(160.0, 5)
    assert multi["average_1rm_kg"] > 160.0
    assert "epley" in multi["formulas"]
    assert "brzycki" in multi["formulas"]


def test_working_weight_from_1rm_validation_and_calc():
    out = working_weight_from_1rm(200.0, 85.0)
    assert out["target_weight_kg"] == 170.0

    with pytest.raises(ValueError):
        estimate_1rm(0, 5)

    with pytest.raises(ValueError):
        working_weight_from_1rm(200.0, 105.0)


def test_tool_definitions_registered():
    names = {t["function"]["name"] for t in TOOL_DEFINITIONS}
    assert {"estimate_1rm", "working_weight_from_1rm", "search_training_docs"}.issubset(names)


def test_evaluate_case_structure(monkeypatch):
    def fake_answer_with_rag(question: str, top_k: int = 4, folder: str | None = None):
        return {
            "question": question,
            "answer": "Peaking reduz o volume e mantém a especificidade [Fonte 1: guia.pdf, p. 12].",
            "sources": [{"source_file": "guia.pdf", "page": 12, "distance": 0.31}],
        }

    monkeypatch.setattr("src.rag_eval.answer_with_rag", fake_answer_with_rag)
    case = EvalCase(
        case_id="sample_peaking",
        question="O que é peaking?",
        expected_in_answer_any=["peaking", "volume"],
        must_cite_source=True,
    )
    res = evaluate_case(case)
    assert res["passed"] is True
    assert res["citation_ok"] is True
    assert res["keyword_hit"] is True
