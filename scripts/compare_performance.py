#!/usr/bin/env python3
"""Mostra diferença entre observação em AWS, tempo humano medido e projeção."""
import argparse,csv,json,statistics
from pathlib import Path
p=argparse.ArgumentParser()
p.add_argument('summary_json',type=Path)
p.add_argument('--manual-csv',required=True,type=Path)
a=p.parse_args()
s=json.loads(a.summary_json.read_text(encoding='utf-8'))
with a.manual_csv.open(newline='',encoding='utf-8') as f:
    rows=list(csv.DictReader(f))
if not rows:raise SystemExit('Arquivo manual vazio')
times=[float(r['seconds']) for r in rows]
avg=statistics.mean(times)
projection=avg*s['documents_submitted']
auto=s['total_batch_elapsed_seconds']
print(f"AWS — lote observado: {s['documents_with_result']}/{s['documents_submitted']} JSONs; {auto:.2f} s")
print(f"Humano — amostra cronometrada: {len(times)} documentos; media {avg:.2f} s/documento")
print(f"Humano — PROJECAO para {s['documents_submitted']} documentos (nao medida): {projection:.2f} s")
print(f"Razao projetada entre trabalho humano sequencial e tempo total automatizado: {projection/auto:.2f}x" if auto>0 else 'Sem comparacao')
print('ATENCAO: cenarios diferentes; ganho de produtividade NAO esta comprovado por 12 documentos cronometrados.')
print('A etapa humana mede conferencia/transcricao; a etapa AWS mede espera automatica por resultados. Qualidade deve ser comparada separadamente.')
