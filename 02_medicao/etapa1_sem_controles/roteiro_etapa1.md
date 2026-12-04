# Etapa 1 – medição sem controles físicos (11/11/2026)

- Firmware: versão instrumentada (ver `01_firmware`), sem alterações entre rodadas.
- Software de DJ: Traktor 2.10, com as mesmas cinco faixas de títulos e artistas longos em todas as rodadas.
- Nenhum controle físico conectado: as ações de pitch, jog, reprodução e cue foram feitas com cliques no próprio Traktor.
- Três rodadas de 10 min (600 s). Em cada uma, o roteiro combinou:
  - reprodução contínua;
  - trocas de faixa;
  - saltos de posição na faixa;
  - variação de pitch;
  - permanência entre 85% e 99% da duração da música (a partir de 85% a barra de progresso pisca; o limite de 99% evita que a faixa termine);
  - alternância dessas ações.
- Ao fim dos 600 s, as 6 telas do relatório no LCD foram fotografadas (`fotos/tela_N_etapa1_rodada_R.jpg`) e transcritas em `../dados_brutos.csv`.

O que esta etapa mediu: recepção MIDI (T2) e exibição (T3a, T3b, T4). Em T1, apenas o caminho sem eventos, pois nenhum controle enviava mensagens; T1 com os controles em uso foi medida na Etapa 2.
