"""
RM x EDF em um controlador MIDI com STM32 (SimSo 0.8.5, modo script)

Executa no SimSo oficial:
  1) o cenario base (sistema medido) e os cenarios S1 a S6, com RM e EDF;
  2) a busca da utilizacao de ruptura (resolucao de 1 ponto percentual).

Unidade de tempo: microssegundos (us). cycles_per_ms = 1000 (1 ciclo = 1 ns).
Saidas (na mesma pasta do script):
  resultados_tarefas.csv  - por cenario, politica e tarefa
  resultados_resumo.csv   - por cenario e politica (DMR global)
  resultados_ruptura.csv  - utilizacao de ruptura de cada politica
  resultados_sensibilidade_janela.csv - DMR global do S6 com janelas de 3 s e 30 s
                                        (so com --sensibilidade)
Uso:
  python rodar_cenarios.py                  # janela de 30 s (resultados do artigo)
  python rodar_cenarios.py --janela 3       # mesma execucao com janela de 3 s
  python rodar_cenarios.py --sensibilidade  # tambem roda o S6 com 3 s e 30 s
"""
import argparse
import csv
import os
import sys
import time

from simso.configuration import Configuration
from simso.core import Model

# ---------------- Modelo de tarefas (C e T em us; D = T) ----------------
TAREFAS = [  # nome, C (us), T (us)
    ("T1", 184.0, 5000),     # composicao da Etapa 1 (T1 medido na Etapa 2: 448 us)
    ("T2", 33.0, 1443),
    ("T3a", 27209.0, 65000),
    ("T3b", 55830.0, 371000),
    ("T4", 10678.0, 500000),
]
U0 = sum(c / t for _, c, t in TAREFAS)          # utilizacao base (~0,650)
CENARIOS = [("Base", None), ("S1", 0.50), ("S2", 0.70), ("S3", 0.80),
            ("S4", 0.90), ("S5", 1.00), ("S6", 1.20)]
POLITICAS = [("RM", "simso.schedulers.RM_mono"),
             ("EDF", "simso.schedulers.EDF_mono")]
DURACAO_US = 30000000         # janela de simulacao: 30 s (resultados do artigo)
CYCLES_PER_MS = 1000          # tempos em us -> 1 "ms" do SimSo = 1 us aqui
PASTA = os.path.dirname(os.path.abspath(__file__))


def simular(fator, classe, duracao_us=DURACAO_US):
    cfg = Configuration()
    cfg.cycles_per_ms = CYCLES_PER_MS
    cfg.duration = duracao_us * CYCLES_PER_MS
    for i, (nome, c, t) in enumerate(TAREFAS, start=1):
        cfg.add_task(name=nome, identifier=i, task_type="Periodic",
                     abort_on_miss=False, period=t, activation_date=0,
                     wcet=c * fator, deadline=t)
    cfg.add_processor(name="P0", identifier=1)
    cfg.scheduler_info.clas = classe
    cfg.check_all()
    model = Model(cfg)
    model.run_model()

    fim = cfg.duration
    linhas = {}
    for task, tr in model.results.tasks.items():
        liberados = perdidos = 0
        respostas = []
        for j in tr.jobs:
            dl = j.absolute_deadline            # em ciclos
            if dl > fim:                        # prazo fora da janela: nao conta
                continue
            liberados += 1
            if j.end_date is None or j.end_date > dl or j.aborted:
                perdidos += 1
            if j.end_date is not None:
                respostas.append(j.response_time / CYCLES_PER_MS)   # em us
        linhas[task.name] = {
            "liberados": liberados,
            "perdidos": perdidos,
            "resp_max_us": max(respostas) if respostas else None,
            "resp_min_us": min(respostas) if respostas else None,
            "preempcoes": tr.preemption_count,
        }
    return linhas


def sem_perdas(fator, classe, duracao_us=DURACAO_US):
    r = simular(fator, classe, duracao_us)
    return all(v["perdidos"] == 0 for v in r.values())


def sensibilidade_janela():
    """Teste de sensibilidade do artigo: S6 (120%) com janelas de 3 s e 30 s."""
    fator = 1.20 / U0
    with open(os.path.join(PASTA, "resultados_sensibilidade_janela.csv"), "w", newline="", encoding="utf-8") as f4:
        w4 = csv.writer(f4, delimiter=";")
        w4.writerow(["cenario", "janela_s", "politica", "liberados", "perdidos", "DMR_%"])
        for janela_s in (3, 30):
            for pol, classe in POLITICAS:
                r = simular(fator, classe, janela_s * 1_000_000)
                tl = sum(v["liberados"] for v in r.values())
                tp = sum(v["perdidos"] for v in r.values())
                w4.writerow(["S6", janela_s, pol, tl, tp, f"{100.0*tp/tl:.2f}"])
                print(f"Sensibilidade S6 janela={janela_s:2d} s  {pol:3s}  DMR {100.0*tp/tl:.2f}%")
                sys.stdout.flush()


def main():
    ap = argparse.ArgumentParser(description="RM x EDF no SimSo")
    ap.add_argument("--janela", type=float, default=DURACAO_US / 1_000_000,
                    help="janela de simulacao em segundos (padrao: 30)")
    ap.add_argument("--sensibilidade", action="store_true",
                    help="roda tambem o S6 com janelas de 3 s e 30 s")
    args = ap.parse_args()
    duracao = int(args.janela * 1_000_000)
    t0 = time.time()
    print(f"U base = {U0*100:.2f}%  janela = {duracao/1_000_000:g} s")
    with open(os.path.join(PASTA, "resultados_tarefas.csv"), "w", newline="", encoding="utf-8") as f1, \
         open(os.path.join(PASTA, "resultados_resumo.csv"), "w", newline="", encoding="utf-8") as f2:
        w1 = csv.writer(f1, delimiter=";")
        w2 = csv.writer(f2, delimiter=";")
        w1.writerow(["cenario", "U_alvo_%", "fator", "politica", "tarefa", "liberados",
                     "perdidos", "DMR_%", "resp_max_us", "resp_min_us", "jitter_us", "preempcoes"])
        w2.writerow(["cenario", "U_alvo_%", "fator", "politica", "liberados", "perdidos", "DMR_%"])
        for nome_c, u_alvo in CENARIOS:
            fator = 1.0 if u_alvo is None else u_alvo / U0
            u = U0 * fator * 100
            for pol, classe in POLITICAS:
                r = simular(fator, classe, duracao)
                tl = sum(v["liberados"] for v in r.values())
                tp = sum(v["perdidos"] for v in r.values())
                for tn, v in r.items():
                    dmr = 100.0 * v["perdidos"] / v["liberados"] if v["liberados"] else 0.0
                    jit = (v["resp_max_us"] - v["resp_min_us"]) if v["resp_max_us"] is not None else None
                    w1.writerow([nome_c, f"{u:.1f}", f"{fator:.4f}", pol, tn, v["liberados"], v["perdidos"],
                                 f"{dmr:.2f}", v["resp_max_us"], v["resp_min_us"], jit, v["preempcoes"]])
                w2.writerow([nome_c, f"{u:.1f}", f"{fator:.4f}", pol, tl, tp, f"{100.0*tp/tl:.2f}"])
                print(f"{nome_c:5s} U={u:6.1f}%  {pol:3s}  perdidos {tp}/{tl}  "
                      + "  ".join(f"{tn}:{v['perdidos']}" for tn, v in r.items()))
                sys.stdout.flush()

    # ---- utilizacao de ruptura (busca binaria em pontos percentuais inteiros) ----
    with open(os.path.join(PASTA, "resultados_ruptura.csv"), "w", newline="", encoding="utf-8") as f3:
        w3 = csv.writer(f3, delimiter=";")
        w3.writerow(["politica", "utilizacao_de_ruptura_%"])
        for pol, classe in POLITICAS:
            lo, hi = 50, 130          # lo: sem perdas; hi: com perdas
            if not sem_perdas(lo / 100 / U0, classe, duracao) or sem_perdas(hi / 100 / U0, classe, duracao):
                print(f"{pol}: intervalo de busca inadequado"); continue
            while hi - lo > 1:
                mid = (lo + hi) // 2
                if sem_perdas(mid / 100 / U0, classe, duracao):
                    lo = mid
                else:
                    hi = mid
            w3.writerow([pol, lo])
            print(f"Ruptura {pol}: {lo}% (perde a partir de {hi}%)")
    if args.sensibilidade:
        sensibilidade_janela()
    print(f"Concluido em {time.time()-t0:.0f} s. Arquivos CSV salvos em: {PASTA}")


if __name__ == "__main__":
    main()
