#!/usr/bin/env python3
"""Upload 12 synthetic PDFs to the existing S3-triggered DocFlow AI pipeline.

No Lambda deployment or S3 permissions changes. Uses Boto3 session/profile.
Produces reproducible, per-run raw evidence; no fabricated performance results.
"""
import argparse
import csv
import json
import os
import re
import statistics
import sys
import time
import uuid
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
from pathlib import Path

import boto3
from botocore.exceptions import ClientError

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / "tests/expected/lote_12_manifest.json"
OUT_ROOT = ROOT / "tests/results/benchmarks"


def percentile(numbers, fraction):
    ordered = sorted(numbers)
    if not ordered:
        return None
    rank = fraction * (len(ordered) - 1)
    left = int(rank)
    right = min(left + 1, len(ordered) - 1)
    return ordered[left] + (ordered[right] - ordered[left]) * (rank - left)


def round_or_none(value):
    return round(value, 3) if value is not None else None


def run(args):
    bucket = args.bucket or os.getenv("DOCFLOW_BUCKET")
    if not bucket:
        raise SystemExit("Defina DOCFLOW_BUCKET (source scripts/activate.sh) ou --bucket")
    region = args.region or os.getenv("AWS_REGION") or os.getenv("AWS_DEFAULT_REGION") or "us-east-2"
    profile = args.profile or os.getenv("AWS_PROFILE")
    session = boto3.Session(profile_name=profile, region_name=region) if profile else boto3.Session(region_name=region)
    s3 = session.client("s3")
    docs = json.loads(MANIFEST.read_text(encoding="utf-8"))["documents"]
    run_id = "demo_" + datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ") + "_" + uuid.uuid4().hex[:6]
    target = OUT_ROOT / run_id
    target.mkdir(parents=True)
    (target / "ids.txt").write_text("".join(f"{run_id}_{d['document_id']}\n" for d in docs), encoding="utf-8")
    rows = []
    start = time.monotonic()
    print(f"Execucao: {run_id}\nBucket: {bucket} | Regiao: {region} | Paralelismo de upload: {args.workers}", flush=True)
    print(f"Relatorios: {target}", flush=True)

    def upload(d):
        source = ROOT / d["file"]
        doc_id = f"{run_id}_{d['document_id']}"
        before = time.monotonic()
        s3.upload_file(str(source), bucket, f"uploads/{doc_id}.pdf")
        completed = time.monotonic()
        print(f"[UPLOAD] {doc_id} ({completed-before:.2f}s)", flush=True)
        return d, doc_id, before, completed

    futures = []
    with ThreadPoolExecutor(max_workers=args.workers) as executor:
        futures = [executor.submit(upload, d) for d in docs]
        uploads = []
        for future in as_completed(futures):
            try:
                uploads.append(future.result())
            except Exception as exc:
                print(f"ERRO de upload: {exc}", file=sys.stderr, flush=True)
                raise

    completed_uploads = time.monotonic()
    pending = {doc_id: (d, t0, t1) for d, doc_id, t0, t1 in uploads}
    deadline = start + args.timeout_seconds
    last_warning = None
    while pending and time.monotonic() < deadline:
        for doc_id, (d, upload_start, upload_end) in list(pending.items()):
            key = f"results/{doc_id}.json"
            try:
                result = s3.get_object(Bucket=bucket, Key=key)
                observed_at = time.monotonic()
                payload = json.loads(result["Body"].read())
                val = payload.get("analise_estruturada", {}).get("validacao", {})
                actual = val.get("status")
                actual_consistent = val.get("valor_total_consistente")
                actual_missing = val.get("campos_ausentes", [])
                actual_ai = payload.get("ai_services", [])
                passed = (actual == d["expected_status"]
                          and actual_consistent is d["expected_consistent"]
                          and sorted(actual_missing) == sorted(d["expected_missing_fields"])
                          and "Amazon Textract" in actual_ai and "Amazon Comprehend" in actual_ai)
                row = {
                    "document_id": doc_id,
                    "scenario": d["scenario"],
                    "expected_status": d["expected_status"],
                    "actual_status": actual,
                    "expected_consistent": d["expected_consistent"],
                    "actual_consistent": actual_consistent,
                    "expected_missing_fields": ",".join(d["expected_missing_fields"]),
                    "actual_missing_fields": ",".join(actual_missing),
                    "uploaded_seconds": round_or_none(upload_end-upload_start),
                    "latency_since_upload_seconds": round_or_none(observed_at-upload_end),
                    "elapsed_since_batch_start_seconds": round_or_none(observed_at-start),
                    "result_observed": True,
                    "passed": passed,
                    "error": "",
                }
                rows.append(row)
                (target / f"{doc_id}.json").write_text(json.dumps(payload, ensure_ascii=False, indent=2)+"\n", encoding="utf-8")
                print(f"[RESULT] {doc_id} status={actual} esperado={d['expected_status']} "
                      f"{'OK' if passed else 'DIVERGENTE'} latencia_observada={row['latency_since_upload_seconds']}s",flush=True)
                del pending[doc_id]
            except ClientError as exc:
                code = exc.response.get("Error", {}).get("Code", "")
                if code in ("NoSuchKey", "404", "NotFound"):
                    continue
                # If ListBucket isn't available, a missing key may return AccessDenied.
                # Do not silently interpret an AccessDenied as absence and claim success.
                raise RuntimeError(f"Falha ao consultar s3://{bucket}/{key}: {code}; confira s3:GetObject/s3:ListBucket") from exc
        if pending:
            time.sleep(args.poll_seconds)

    ended = time.monotonic()
    for doc_id, (d, upload_start, upload_end) in pending.items():
        rows.append({
            "document_id": doc_id, "scenario": d["scenario"],
            "expected_status": d["expected_status"], "actual_status": "",
            "expected_consistent": d["expected_consistent"], "actual_consistent": "",
            "expected_missing_fields": ",".join(d["expected_missing_fields"]),
            "actual_missing_fields": "", "uploaded_seconds": round_or_none(upload_end-upload_start),
            "latency_since_upload_seconds": "", "elapsed_since_batch_start_seconds": "",
            "result_observed": False, "passed": False,
            "error": "Timeout aguardando resultado em S3",
        })
        print(f"[TIMEOUT] {doc_id}", file=sys.stderr)
    rows.sort(key=lambda row: row["document_id"])
    with (target / "per_document.csv").open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)

    observed = [r for r in rows if r["result_observed"]]
    durations = [r["latency_since_upload_seconds"] for r in observed]
    total_seconds = ended - start
    summary = {
        "run_id": run_id,
        "region": region,
        "bucket": bucket,
        "documents_submitted": len(docs),
        "documents_with_result": len(observed),
        "documents_matching_gabarito": sum(bool(r["passed"]) for r in rows),
        "documents_failed_or_missing": len(docs)-sum(bool(r["passed"]) for r in rows),
        "expected_valid": 7,
        "expected_inconsistent": 3,
        "expected_missing": 2,
        "upload_parallelism": args.workers,
        "total_batch_elapsed_seconds": round_or_none(total_seconds),
        "upload_phase_elapsed_seconds": round_or_none(completed_uploads-start),
        "throughput_results_per_minute": round_or_none(len(observed)*60/total_seconds) if total_seconds else None,
        "median_observed_latency_from_upload_seconds": round_or_none(statistics.median(durations)) if durations else None,
        "p95_observed_latency_from_upload_seconds": round_or_none(percentile(durations, .95)),
        "max_observed_latency_from_upload_seconds": round_or_none(max(durations)) if durations else None,
        "measurement_note": "Latencias do cliente: conclusao do upload ate primeira observacao do JSON; incluem atraso de polling. Tempo de lote inclui uploads. Nao sao tempo de execucao interno da Lambda nem medida de trabalho humano.",
    }
    (target / "summary.json").write_text(json.dumps(summary,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    md = f"""# Benchmark real DocFlow AI — {run_id}

| Indicador | Valor |
|---|---:|
| PDFs submetidos | {len(docs)} |
| JSONs observados no S3 | {len(observed)} |
| Status e regras corretos (gabarito) | {summary['documents_matching_gabarito']}/{len(docs)} |
| Tempo total do lote (s) | {summary['total_batch_elapsed_seconds']} |
| Fase de upload (s) | {summary['upload_phase_elapsed_seconds']} |
| Vazão observada (resultados/min) | {summary['throughput_results_per_minute']} |
| Latência mediana desde upload (s) | {summary['median_observed_latency_from_upload_seconds']} |
| P95 desde upload (s) | {summary['p95_observed_latency_from_upload_seconds']} |

**Como foi medido:** uploads em paralelo com {args.workers} workers, seguidos de sondagens no S3 a cada {args.poll_seconds} s. A latência é observada do lado do cliente e inclui atraso de polling; não é o tempo interno de Lambda, Textract ou Comprehend. A vazão corresponde à janela completa de submissão e processamento. **Sem cronometragem humana, não há percentual medido de ganho de produtividade manual.**

Detalhamento: `per_document.csv`. Evidências: arquivos `demo_*.json` desta pasta.
"""
    (target / "summary.md").write_text(md,encoding="utf-8")
    print("\n" + md,flush=True)
    print(f"Evidencias salvas em: {target.resolve()}")
    return 0 if all(r["passed"] for r in rows) else 2


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--workers",type=int,default=4,help="Uploads simultaneos (padrao: 4)")
    p.add_argument("--timeout-seconds",type=float,default=240)
    p.add_argument("--poll-seconds",type=float,default=1.5)
    p.add_argument("--bucket")
    p.add_argument("--region")
    p.add_argument("--profile")
    args = p.parse_args()
    if args.workers < 1 or args.poll_seconds <= 0 or args.timeout_seconds <= 0:
        p.error("workers deve ser >=1 e tempos devem ser > 0")
    sys.exit(run(args))
