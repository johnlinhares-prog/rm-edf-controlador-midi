"""Simulador discreto simples de RM e EDF (monoprocessador, preemptivo, D = T).
Unidade de tempo inteira. Usado como referência independente para conferir os resultados do SimSo no conjunto didático A/B."""
from math import gcd
from functools import reduce


def lcm(a, b):
    return a * b // gcd(a, b)


def simulate(tasks, policy, duration, abort_on_miss=False):
    # tasks: list of (name, C, T); D = T, ativação em 0
    jobs = []  # dicts: task, release, deadline, remaining
    stats = {n: {'released': 0, 'missed': 0, 'done': 0, 'resp_max': 0, 'preempt': 0} for n, _, _ in tasks}
    prio = {n: T for n, _, T in tasks}  # RM: menor período = maior prioridade
    running = None
    misses_log = []
    for t in range(duration):
        for n, C, T in tasks:
            if t % T == 0:
                jobs.append({'task': n, 'rel': t, 'dl': t + T, 'rem': C, 'missed': False})
                stats[n]['released'] += 1
        # deadline check
        for j in list(jobs):
            if t >= j['dl'] and not j['missed']:
                j['missed'] = True
                stats[j['task']]['missed'] += 1
                misses_log.append((j['task'], j['dl']))
                if abort_on_miss:
                    jobs.remove(j)
                    if running is j:
                        running = None
        if not jobs:
            running = None
            continue
        if policy == 'RM':
            pick = min(jobs, key=lambda j: (prio[j['task']], j['rel']))
        else:
            pick = min(jobs, key=lambda j: (j['dl'], prio[j['task']]))
        if running is not None and running is not pick and running in jobs:
            stats[running['task']]['preempt'] += 1
        running = pick
        pick['rem'] -= 1
        if pick['rem'] == 0:
            jobs.remove(pick)
            st = stats[pick['task']]
            st['done'] += 1
            st['resp_max'] = max(st['resp_max'], t + 1 - pick['rel'])
            running = None
    return stats, misses_log


def report(label, tasks, duration, abort=False):
    U = sum(C / T for _, C, T in tasks)
    print(f'\n=== {label}  U = {U*100:.1f}%  duração = {duration}  abort={abort}')
    for pol in ('RM', 'EDF'):
        st, log = simulate(tasks, pol, duration, abort)
        tot_r = sum(s['released'] for s in st.values()); tot_m = sum(s['missed'] for s in st.values())
        print(f'  {pol}: perdidos {tot_m}/{tot_r} (DMR {100*tot_m/tot_r:.2f}%)  primeira perda: {log[0] if log else "-"}')
        for n in st:
            s = st[n]
            print(f'     {n}: liberados {s["released"]}, perdidos {s["missed"]}, resp. máx {s["resp_max"]}, preempções {s["preempt"]}')


if __name__ == '__main__':
    report('Conjunto didático A/B', [('A', 2, 5), ('B', 4, 7)], 35)
