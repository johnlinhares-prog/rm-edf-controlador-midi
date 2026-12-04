# Firmware: o que está nesta pasta

| Arquivo | Conteúdo |
|---|---|
| `modulo_medicao.h` | Módulo de instrumentação completo: contador de ciclos DWT, estatísticas (n, máximo, soma), fim do teste e relatório em 6 telas no LCD. Pode ser reutilizado em outros projetos com STM32F1. |
| `esqueleto_firmware.ino` | Estrutura do laço principal, divisão em tarefas (T1, T2, T3a, T3b, T4) e pontos de medição. **Não compila** e não funciona como controlador. |

O código completo do firmware (versão original e versão instrumentada) é protegido por registro de programa de computador no INPI (BR512025004765-7) e **não** está neste repositório. Ele pode ser fornecido aos avaliadores mediante solicitação.

## Ambiente usado nas medições

- Placa: STM32F103C6 (ARM Cortex-M3, 72 MHz, 32 KB de flash, 10 KB de RAM).
- IDE Arduino com o núcleo STM32F1 (Maple), versão 2022.9.26.
- Gravação pelo ST-Link (SWD em PA13/PA14).
- Bibliotecas: `LiquidCrystal_I2C` (LCD 20x4 com expansor PCF8574) e `USBComposite` (USB-MIDI nativo).
- Barramento I2C: 100 kHz (a configuração de 400 kHz depende de constantes que o núcleo STM32F1 não define).
- Diretiva `MEDIR_TEMPOS`: ativa a instrumentação; sem ela, o firmware volta ao original, sem custo de medição.
- Uso de memória: firmware original, 30.956 B de flash (94%) e 3.800 B de RAM (37%); versão instrumentada, 32.116 B (98%) e 3.984 B (38%).

## Como a medição funciona

1. `dwtIniciar()` liga o contador de ciclos no `setup()`.
2. Cada trecho medido fica entre `T_INI()` e `T_FIM(ID)`; a duração em ciclos é acumulada em `est[ID]`.
3. Após 600 s (ou com o pino PA1 em GND por 3 s), `relatorioAtivo()` interrompe a medição e mostra no LCD, a cada 4 s, uma das 6 telas: máximo/média (µs) de cada medida, pior laço, mensagens MIDI por segundo, número de execuções e intervalo mínimo entre redesenhos de T3b.
4. As telas foram fotografadas (pasta `02_medicao`) e transcritas (`dados_brutos.csv`).
