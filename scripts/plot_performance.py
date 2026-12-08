#!/usr/bin/env python3
"""Gráfico de desempenho baseado em dados medidos e projeção humana rotulada."""
import argparse
import csv
import json
import statistics
from pathlib import Path

p=argparse.ArgumentParser()
p.add_argument('summary_json',type=Path)
p.add_argument('--manual-csv',type=Path)
a=p.parse_args()
s=json.loads(a.summary_json.read_text(encoding='utf-8'))
if not a.manual_csv:
    raise SystemExit('Para uma comparação de produtividade, informe --manual-csv com tempos humanos cronometrados.')
with a.manual_csv.open(newline='',encoding='utf-8') as file:
    rows=list(csv.DictReader(file))
if not rows:
    raise SystemExit('Não há medições humanas no CSV')
try:
    import matplotlib.pyplot as plt
except ImportError as exc:
    raise SystemExit('Instale matplotlib no ambiente: python -m pip install matplotlib') from exc
values=[float(x['seconds']) for x in rows]
auto=s['total_batch_elapsed_seconds']
manual_projection=statistics.mean(values)*s['documents_submitted']
fig,ax=plt.subplots(figsize=(9.5,4.8))
labels=['AWS - lote real\n(medido)', 'Manual sequencial - lote\n(projecao a partir da amostra)']
bars=ax.barh(labels,[auto,manual_projection])
ax.set_xlabel('Tempo em segundos')
ax.set_title('DocFlow AI: tempo de lote medido vs projecao manual (tarefas nao identicas)')
for b,value in zip(bars,[auto,manual_projection]):
    ax.text(b.get_width(),b.get_y()+b.get_height()/2,f' {value:.1f}s',va='center')
ax.set_xlim(0,max(auto,manual_projection)*1.25)
fig.text(.02,.01,f'AWS: {s["documents_with_result"]}/{s["documents_submitted"]} JSONs observados | Manual: {len(values)} PDFs cronometrados; projecao nao medida | Qualidade deve ser avaliada separadamente',fontsize=8)
fig.tight_layout(rect=[0,.055,1,1])
out=a.summary_json.parent/'performance_comparison.png'
fig.savefig(out,dpi=180)
print(out)
