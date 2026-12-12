# RM × EDF em um controlador MIDI com STM32

Dados, scripts e resultados que acompanham o artigo **"Rate Monotonic versus Earliest Deadline First sob Sobrecarga: Estudo de Caso em um Controlador MIDI com STM32"**.

O estudo compara dois escalonadores de tempo real, Rate Monotonic (RM) e Earliest Deadline First (EDF), em um controlador MIDI com microcontrolador STM32F103C6. O tempo de execução das tarefas foi medido no próprio hardware com o contador de ciclos DWT (72 ciclos = 1 µs). Os valores medidos alimentam um modelo de cinco tarefas periódicas, que foi analisado pela teoria (limite de Liu e Layland, condição U ≤ 1 do EDF e análise de tempo de resposta) e simulado no SimSo 0.8.5 em cenários de 50% a 120% de carga.

## Principais resultados

| | RM | EDF |
|---|---|---|
| Utilização de ruptura (simulação) | 95% | 100% |
| Taxa de perda de prazos em 120% de carga | 0,51% (perdas concentradas em T3b e T4) | 98,7% (efeito dominó) |

Na carga medida (≈ 65% na composição da Etapa 1; ≈ 70,3% com T1 medido na Etapa 2), as duas políticas cumprem todos os prazos.

## Organização

| Pasta | Conteúdo |
|---|---|
| `01_firmware/` | Módulo de medição completo (`modulo_medicao.h`) e esqueleto do firmware com a ordem real das chamadas (`esqueleto_firmware.ino`, não compila sozinho). Ver `COMPILACAO.md`. |
| `02_medicao/` | Fotos das 6 telas do relatório no LCD (3 rodadas de 10 min por etapa), transcrição em `dados_brutos.csv`/`.xlsx`, registro completo em PDF e roteiros das rodadas. |
| `02_medicao/etapa1_sem_controles/` | Etapa 1 (11/11/2026): ações feitas no software de DJ, sem controles físicos. |
| `02_medicao/etapa2_com_controles/` | Etapa 2 (03/12/2026): jog, botões e pitch em uso; ligação dos controles em `ligacao_controles.csv`. |
| `03_modelo/` | Modelo de tarefas (`tarefas.csv`, `modelo_tarefas.xlsx` com fórmulas) e `limites_e_rta.py` (utilização, limites e RTA). |
| `04_simulacao/` | Script do SimSo (`rodar_cenarios.py`), cenários, resultados em CSV e gráfico da taxa de perda de prazos × carga. |
| `05_validacao/` | Conjunto didático A/B (SimSoWeb × simulador de referência) e comparação RTA × SimSo na carga base. |

## Modelo de tarefas

| Tarefa | Função | C Etapa 1 (ms) | C atual (ms) | T = D (ms) |
|---|---|---|---|---|
| T1 | controles físicos e envio MIDI | 0,184 | 0,448 | 5 |
| T2 | recepção de uma mensagem MIDI | 0,033 | 0,033 | 1,443 |
| T3a | título e artista | 27,209 | 27,209 | 65 |
| T3b | tempo e barra de progresso | 55,830 | 55,830 | 371 |
| T4 | pitch no visor | 10,678 | 10,678 | 500 |

As simulações usaram a composição da Etapa 1. O T1 medido na Etapa 2 eleva a carga para ≈ 70,3%, valor coberto pelo cenário S2 (70%) e ainda abaixo do limite de Liu e Layland para cinco tarefas (74,3%).

## Como reproduzir

```bash
# 1) Limites teóricos e RTA (só Python padrão)
python 03_modelo/limites_e_rta.py

# 2) Simulações no SimSo (Python 3.13)
pip install -r 04_simulacao/requirements.txt
python 04_simulacao/rodar_cenarios.py      # gera os CSV em 04_simulacao/
python 04_simulacao/rodar_cenarios.py --sensibilidade   # também roda o S6 com janelas de 3 s e 30 s

# 3) Validação com o conjunto didático A/B
python 05_validacao/simulador_referencia.py
```

Janela de simulação: 30 s; jobs atrasados não são abortados (`abort_on_miss=False`); utilização de ruptura buscada com resolução de 1 ponto percentual.

## Firmware

O firmware completo do controlador é protegido por registro de programa de computador no INPI (BR512025004765-7) e **não** está neste repositório. Aqui estão o módulo de medição, que é o necessário para reproduzir o método em outro firmware, e um esqueleto que mostra onde cada medição é feita e a ordem das chamadas no laço principal. O código completo pode ser disponibilizado a avaliadores mediante solicitação aos autores.

## Licença

Conteúdo deste repositório: [Creative Commons Atribuição-NãoComercial 4.0 Internacional (CC BY-NC 4.0)](https://creativecommons.org/licenses/by-nc/4.0/deed.pt-br). Ver `LICENSE`.

## Como citar

Ver `CITATION.cff`.
