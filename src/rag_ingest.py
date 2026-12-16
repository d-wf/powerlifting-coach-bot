from pathlib import Path
from typing import Any

from pypdf import PdfReader


def fallback_extract_image_page(pdf_path: Path, page_idx: int) -> str:
    """
    Gancho para fallback em páginas sem texto selecionável (ex.: PDF escaneado/imagem).
    Implementar com OCR local (PyMuPDF + pytesseract) ou visão/Document Intelligence
    quando for processar PDFs de imagem.
    """
    return ""


def extract_pdf_pages(raw_dir: Path, use_fallback: bool = False) -> list[dict[str, Any]]:
    if not raw_dir.exists():
        raise FileNotFoundError(f"Diretório não encontrado: {raw_dir}")

    pdf_files = sorted(raw_dir.rglob("*.pdf"))
    records: list[dict[str, Any]] = []
    skipped_files = 0
    empty_pages = 0
    zero_text_files: list[str] = []

    for pdf_path in pdf_files:
        try:
            reader = PdfReader(str(pdf_path))
        except Exception as exc:
            skipped_files += 1
            print(f"[AVISO] Falha ao abrir '{pdf_path.name}': {exc}")
            continue

        rel_path = pdf_path.relative_to(raw_dir).as_posix()
        folder = pdf_path.parent.relative_to(raw_dir).as_posix()
        if folder == ".":
            folder = "root"

        extracted_for_this_file = 0

        for page_idx, page in enumerate(reader.pages, start=1):
            try:
                text = (page.extract_text() or "").strip()
            except Exception:
                text = ""

            if not text and use_fallback:
                text = fallback_extract_image_page(pdf_path, page_idx).strip()

            if not text:
                empty_pages += 1
                continue

            extracted_for_this_file += 1
            records.append(
                {
                    "text": text,
                    "metadata": {
                        "source_file": pdf_path.name,
                        "relative_path": rel_path,
                        "folder": folder,
                        "page": page_idx,
                    },
                }
            )

        if extracted_for_this_file == 0:
            zero_text_files.append(rel_path)

    print(
        f"PDFs encontrados: {len(pdf_files)} | Arquivos ignorados: {skipped_files} | "
        f"Páginas com texto extraído: {len(records)} | Páginas vazias/sem texto: {empty_pages}"
    )

    if zero_text_files:
        print(f"[AVISO] {len(zero_text_files)} arquivo(s) sem texto selecionável (provável imagem/scan):")
        for item in zero_text_files:
            print(f"  - {item}")

    return records


def main() -> None:
    raw_dir = Path("data") / "raw"
    pages = extract_pdf_pages(raw_dir, use_fallback=False)
    if pages:
        sample = pages[0]
        print("Amostra metadados:", sample["metadata"])
        print("Amostra texto (300 chars):", sample["text"][:300].replace("\n", " "))


if __name__ == "__main__":
    main()
