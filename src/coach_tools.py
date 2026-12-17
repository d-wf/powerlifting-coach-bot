import math
from typing import Any

from src.rag_retriever import retrieve_chunks

def estimate_1rm(weight_kg: float, reps: int) -> dict[str, Any]:
    if weight_kg <= 0:
        raise ValueError("weight_kg deve ser maior que zero.")
    if reps < 1:
        raise ValueError("reps deve ser maior ou igual a 1.")
    if reps == 1:
        e1rm = float(weight_kg)
        return {
            "input_weight_kg": weight_kg,
            "reps": reps,
            "average_1rm_kg": round(e1rm, 1),
            "formulas": {"exact": round(e1rm, 1)},
        }

    formulas = {
        "epley": weight_kg * (1.0 + reps / 30.0),
        "brzycki": weight_kg * (36.0 / (37.0 - reps)) if reps < 37 else None,
        "lombardi": weight_kg * (reps ** 0.10),
        "mayhew": (100.0 * weight_kg) / (52.2 + 41.9 * math.exp(-0.055 * reps)),
        "oconner": weight_kg * (1.0 + reps / 40.0),
        "wathan": (100.0 * weight_kg) / (48.8 + 53.8 * math.exp(-0.075 * reps)),
    }

    valid = {k: round(v, 1) for k, v in formulas.items() if v is not None}
    avg = sum(v for v in formulas.values() if v is not None) / len(valid)

    return {
        "input_weight_kg": weight_kg,
        "reps": reps,
        "average_1rm_kg": round(avg, 1),
        "formulas": valid,
    }


def working_weight_from_1rm(one_rm_kg: float, intensity_pct: float) -> dict[str, Any]:
    if one_rm_kg <= 0:
        raise ValueError("one_rm_kg deve ser maior que zero.")
    if not (0 < intensity_pct <= 100):
        raise ValueError("intensity_pct deve estar entre 0 e 100.")
    target = one_rm_kg * (intensity_pct / 100.0)
    return {
        "one_rm_kg": one_rm_kg,
        "intensity_pct": intensity_pct,
        "target_weight_kg": round(target, 1),
    }


def search_training_docs(query: str, top_k: int = 3, folder: str | None = None) -> list[dict[str, Any]]:
    hits = retrieve_chunks(query=query, top_k=top_k, folder=folder)
    return [
        {
            "source_file": (h.get("metadata") or {}).get("source_file"),
            "page": (h.get("metadata") or {}).get("page"),
            "folder": (h.get("metadata") or {}).get("folder"),
            "distance": h.get("distance"),
            "text": h.get("text"),
        }
        for h in hits
    ]


def main() -> None:
    print("1RM estimado (160 kg x 5):", estimate_1rm(160.0, 5))
    print("Carga 85% de 1RM (200 kg):", working_weight_from_1rm(200.0, 85.0))


if __name__ == "__main__":
    main()
