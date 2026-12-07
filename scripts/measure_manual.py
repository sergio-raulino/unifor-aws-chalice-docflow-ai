#!/usr/bin/env python3
"""Cronometra revisao manual de PDFs sinteticos, inclusive a decisao de negocio.

Por padrao seleciona 3 cenarios. Para a gravacao use --documents com 2 IDs.
A comparacao com AWS e uma estimativa, nao comprovacao causal de produtividade.
"""
import argparse
import csv
import datetime as dt
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEFAULT = ["solicitacao_lote_001", "solicitacao_lote_008", "solicitacao_lote_011"]

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--documents", nargs="+", default=DEFAULT,
                    help="IDs sem .pdf em tests/samples/lote_12/")
parser.add_argument("--output", type=Path,
                    default=ROOT / "tests/results/benchmarks/manual_times.csv")
args = parser.parse_args()

files = []
for doc_id in args.documents:
    if not doc_id.startswith("solicitacao_lote_") or not doc_id.removeprefix("solicitacao_lote_").isdigit():
        parser.error(f"ID invalido: {doc_id}")
    pdf = ROOT / "tests/samples/lote_12" / (doc_id + ".pdf")
    if not pdf.is_file():
        parser.error(f"PDF nao encontrado: {pdf}")
    files.append((doc_id, pdf))

print("MEDICAO MANUAL REAL: conferir campos, recalcular total e decidir valid/review_required.")
print("Apos iniciar, leia o PDF sem automacao e calcule manualmente; informe a decisao antes de parar o relogio.")
print("Abra os PDFs somente para leitura; nunca consulte JSON ou gabarito durante a medicao.")
rows = []
for doc_id, pdf in files:
    print(f"\nDocumento: {pdf}")
    input("Abra o PDF e pressione ENTER para iniciar a conferencia: ")
    start = time.monotonic()
    while True:
        verdict = input("Informe a decisao apos conferir (valid/review_required): ").strip().lower()
        if verdict in ("valid", "review_required"):
            break
        print("Valor invalido. Use valid ou review_required.")
    seconds = time.monotonic() - start
    rows.append({
        "document_id": doc_id,
        "seconds": round(seconds, 3),
        "manual_status": verdict,
        "measured_at_utc": dt.datetime.now(dt.timezone.utc).isoformat(),
    })
    print(f"Tempo da conferencia e decisao: {seconds:.2f} s; decisao: {verdict}")

args.output.parent.mkdir(parents=True, exist_ok=True)
with args.output.open("w", newline="", encoding="utf-8") as f:
    writer = csv.DictWriter(f, fieldnames=["document_id", "seconds", "manual_status", "measured_at_utc"])
    writer.writeheader()
    writer.writerows(rows)
print(f"\nCSV de medições reais: {args.output}")
print(f"Foram medidos {len(rows)} PDFs; estimar 12 nao equivale a medir manualmente 12 PDFs.")
