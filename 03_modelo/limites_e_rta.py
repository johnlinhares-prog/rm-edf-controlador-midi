"""Utilização, limites teóricos e análise de tempo de resposta (RTA) do modelo de tarefas.

Uso: python limites_e_rta.py
Lê tarefas.csv e imprime, para as duas composições (Etapa 1, usada nas simulações,
e atual, com T1 medido na Etapa 2): a utilização U, o limite de Liu e Layland para RM,
n(2^(1/n) - 1), o teste do EDF (U <= 1) e os tempos de resposta do RM pela RTA
(Joseph e Pandya, 1986), com prioridades por período (menor período = maior prioridade).
"""
import csv, math, os

def rta(tarefas):
    """tarefas: lista de (nome, C, T) em ordem de prioridade decrescente. D = T."""
    res = {}
    for i, (nome, c, t) in enumerate(tarefas):
        hp = tarefas[:i]
        r = c
        while True:
            novo = c + sum(math.ceil(r / tj) * cj for _, cj, tj in hp)
            if abs(novo - r) < 1e-12:
                break
            r = novo
            if r > t:
                break
        res[nome] = r
    return res

def main():
    caminho = os.path.join(os.path.dirname(os.path.abspath(__file__)), "tarefas.csv")
    with open(caminho, encoding="utf-8") as f:
        linhas = list(csv.DictReader(f))
    n = len(linhas)
    limite_rm = n * (2 ** (1 / n) - 1)
    for coluna, titulo in (("C_ms_etapa1", "Composição da Etapa 1 (usada nas simulações)"),
                           ("C_ms_atual", "Composição atual (T1 medido na Etapa 2)")):
        tarefas = sorted(((l["tarefa"], float(l[coluna]), float(l["T_ms"])) for l in linhas),
                         key=lambda x: x[2])
        u = sum(c / t for _, c, t in tarefas)
        print(f"\n{titulo}")
        for nome, c, t in tarefas:
            print(f"  {nome:4s} C = {c:8.3f} ms  T = {t:8.3f} ms  C/T = {100*c/t:6.2f}%")
        print(f"  U = {100*u:.2f}%   limite RM (n = {n}) = {100*limite_rm:.1f}%   EDF: U <= 1 -> {u <= 1}")
        print("  RTA (RM), tempo de resposta máximo:")
        for nome, r in rta(tarefas).items():
            t = next(t for nm, _, t in tarefas if nm == nome)
            print(f"    {nome:4s} R = {r:9.3f} ms  (D = {t} ms) {'ok' if r <= t else 'PERDE'}")

if __name__ == "__main__":
    main()
