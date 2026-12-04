// =====================================================================
// modulo_medicao.h
// Módulo de instrumentação de tempos de execução para STM32F1 (Cortex-M3),
// usado na medição do estudo "RM versus EDF sob sobrecarga".
//
// Mede o tempo de execução de trechos de código com o contador de ciclos
// CYCCNT do bloco DWT (Data Watchpoint and Trace). A 72 MHz, 72 ciclos = 1 µs.
// Para cada medida, registra número de execuções, soma e máximo (em ciclos).
// Ao fim do teste (DURACAO_TESTE_MS, ou pino PINO_FIM_TESTE em GND por 3 s),
// mostra os resultados no próprio LCD 20x4, em 6 telas que se alternam a cada 4 s.
//
// Uso:
//   1. No sketch, defina MEDIR_TEMPOS antes de incluir este arquivo e declare
//      o objeto "lcd" (LiquidCrystal_I2C, 20x4).
//   2. Chame dwtIniciar() no setup().
//   3. Envolva cada trecho medido com T_INI(); ... T_FIM(ID);
//   4. No início do loop(): if (relatorioAtivo()) { ...; return; }
//
// Licença: CC BY-NC 4.0 (ver LICENSE na raiz do repositório).
// =====================================================================
#pragma once
#ifdef MEDIR_TEMPOS
#include <Arduino.h>

#ifndef LINE_COLS
#define LINE_COLS 20
#endif
#ifndef PINO_FIM_TESTE
#define PINO_FIM_TESTE PA1
#endif

#define CPU_MHZ 72UL
#define REG_DEMCR      (*(volatile uint32_t*)0xE000EDFCUL)
#define REG_DWT_CTRL   (*(volatile uint32_t*)0xE0001000UL)
#define REG_DWT_CYCCNT (*(volatile uint32_t*)0xE0001004UL)

inline void dwtIniciar() {
  REG_DEMCR |= (1UL << 24);     // TRCENA: habilita DWT/ITM
  REG_DWT_CYCCNT = 0;
  REG_DWT_CTRL |= 1UL;          // CYCCNTENA: liga o contador de ciclos
}
inline uint32_t ciclos() { return REG_DWT_CYCCNT; }

struct Estatistica {
  const char* nome;  // até 8 caracteres (cabe na linha do LCD)
  uint32_t n;
  uint32_t maxC;     // ciclos
  uint64_t somaC;    // ciclos (a média é calculada só na hora do relatório)
};

enum IdMedida {
  M_T1_JOG = 0,      // T1 - leitura do jog (cada chamada)
  M_T1_BOTOES,       // T1 - varredura dos botões + debounce + envio MIDI
  M_T1_PITCH,        // T1 - ADC do pitch (a cada 5 ms) + envio MIDI
  M_T2_POLL,         // T2 - MIDI.poll() completo (inclui os handlers)
  M_T2_CC,           // T2 - uma mensagem recebida (com o desenho feito dentro dela)
  M_T3_RENDER,       // T3b - redesenho de tempo e barra
  M_T3_TEXTO,        // T3a - quadro de título/artista
  M_T4_BLINK,        // T4 - decisão da piscada da barra
  M_T4_PITCHBOX,     // T4 - redesenho do pitch (a cada 500 ms)
  M_LOOP,            // volta completa do laço principal
  M_T2_PURA,         // T2 - uma mensagem recebida, SEM o desenho no LCD
  NUM_MEDIDAS
};

Estatistica est[NUM_MEDIDAS] = {
  {"T1 jog",   0, 0, 0}, {"T1 botao", 0, 0, 0}, {"T1 pitch", 0, 0, 0},
  {"T2 poll",  0, 0, 0}, {"T2 1msg",  0, 0, 0}, {"T3 rend",  0, 0, 0},
  {"T3 texto", 0, 0, 0}, {"T4 blink", 0, 0, 0}, {"T4 pitch", 0, 0, 0},
  {"LOOP",     0, 0, 0}, {"T2 pura",  0, 0, 0},
};

// Desenho no LCD feito dentro do tratamento de uma mensagem (descontado da T2 pura)
uint32_t desenhoAninhado = 0;
// Redesenhos de tempo/barra (T3b): menor intervalo e máximo por segundo
unsigned long ultimoRenderMs = 0;
unsigned long minIntervaloRenderMs = 0xFFFFFFFFUL;
unsigned long janelaRenderMs = 0;
uint16_t rendersNaJanela = 0;
uint16_t maxRendersPorSeg = 0;

// Fim do teste: por tempo ou pelo pino PINO_FIM_TESTE em GND por 3 s
const unsigned long DURACAO_TESTE_MS = 600000UL;   // 10 minutos
const unsigned long JUMPER_MS        = 3000UL;
bool modoRelatorio = false;
unsigned long inicioJumper = 0;
unsigned long fimTesteMs = 0;

uint32_t mensagensCC = 0;          // mensagens recebidas no teste
uint32_t maxMsgsPorPoll = 0;       // maior rajada tratada em um único poll
uint32_t msgsNestePoll = 0;

inline void registrar(uint8_t id, uint32_t c) {
  Estatistica& e = est[id];
  e.n++;
  e.somaC += c;
  if (c > e.maxC) e.maxC = c;
}

#define T_INI()     uint32_t _t0 = ciclos()
#define T_FIM(id)   registrar((id), ciclos() - _t0)

// Registra um redesenho de T3b (intervalo mínimo e pico por segundo) e mede sua duração.
#define T3B_MEDIR(chamada) do {                                              \
    unsigned long agoraMs = millis();                                         \
    if (ultimoRenderMs != 0 && agoraMs - ultimoRenderMs < minIntervaloRenderMs) \
      minIntervaloRenderMs = agoraMs - ultimoRenderMs;                        \
    ultimoRenderMs = agoraMs;                                                 \
    if (agoraMs - janelaRenderMs >= 1000UL) { janelaRenderMs = agoraMs; rendersNaJanela = 0; } \
    if (++rendersNaJanela > maxRendersPorSeg) maxRendersPorSeg = rendersNaJanela; \
    uint32_t _tr = ciclos(); chamada; uint32_t _dr = ciclos() - _tr;          \
    registrar(M_T3_RENDER, _dr); desenhoAninhado += _dr;                      \
  } while (0)

// ===================== RELATÓRIO NO LCD =====================
// Telas 1-3: "nome  max/med" em µs (3 medidas por tela).
// Tela 4: LOOP, taxa média de mensagens MIDI, maior rajada, duração do teste.
// Tela 5: número de execuções das tarefas de exibição.
// Tela 6: T2 pura e intervalo mínimo / pico por segundo dos redesenhos de T3b.

inline void linhaLCD(uint8_t lin, const char* txt) {
  lcd.setCursor(0, lin);
  uint8_t i = 0;
  for (; txt[i] && i < LINE_COLS; i++) lcd.print(txt[i]);
  for (; i < LINE_COLS; i++) lcd.print(' ');
}

// Média em ciclos sem divisão de 64 bits: reduz soma e n pela mesma potência de 2.
inline uint32_t mediaCiclos(const Estatistica& e) {
  uint64_t soma = e.somaC;
  uint32_t n = e.n;
  while ((soma >> 32) != 0) { soma >>= 1; n >>= 1; }
  if (n == 0) n = 1;
  return (uint32_t)soma / n;
}

inline void linhaMedida(uint8_t lin, uint8_t i, char* buf) {
  Estatistica& e = est[i];
  snprintf(buf, LINE_COLS + 1, "%-8s%6lu/%5lu", e.nome,
           (unsigned long)(e.maxC / CPU_MHZ),
           (unsigned long)(mediaCiclos(e) / CPU_MHZ));
  linhaLCD(lin, buf);
}

inline void linhaN(uint8_t lin, uint8_t i, char* buf) {
  snprintf(buf, LINE_COLS + 1, "n %-8s%10lu", est[i].nome, (unsigned long)est[i].n);
  linhaLCD(lin, buf);
}

inline void mostrarTelaRelatorio(uint8_t tela) {
  char buf[LINE_COLS + 1];
  snprintf(buf, sizeof(buf), "%s  tela %u/6", tela == 4 ? "EXECUCOES " : "MAX/MED us", tela + 1);
  linhaLCD(0, buf);
  if (tela < 3) {
    for (uint8_t k = 0; k < 3; k++) linhaMedida(k + 1, tela * 3 + k, buf);
  } else if (tela == 3) {
    linhaMedida(1, M_LOOP, buf);
    unsigned long seg = fimTesteMs / 1000UL;
    if (seg == 0) seg = 1;
    snprintf(buf, sizeof(buf), "msgs/s %lu raj %lu", (unsigned long)(mensagensCC / seg),
             (unsigned long)maxMsgsPorPoll);
    linhaLCD(2, buf);
    snprintf(buf, sizeof(buf), "teste %lus", seg);
    linhaLCD(3, buf);
  } else if (tela == 4) {
    linhaN(1, M_T3_RENDER, buf);
    linhaN(2, M_T3_TEXTO, buf);
    linhaN(3, M_T4_PITCHBOX, buf);
  } else {
    linhaMedida(1, M_T2_PURA, buf);
    snprintf(buf, sizeof(buf), "T3b min %lums %u/s",
             (unsigned long)(minIntervaloRenderMs == 0xFFFFFFFFUL ? 0 : minIntervaloRenderMs),
             (unsigned)maxRendersPorSeg);
    linhaLCD(2, buf);
    linhaLCD(3, "");
  }
}

// Verifica se o teste terminou; devolve true quando o relatório está ativo.
inline bool relatorioAtivo() {
  unsigned long agora = millis();
  if (!modoRelatorio) {
    bool jumper = (digitalRead(PINO_FIM_TESTE) == LOW);
    if (!jumper) inicioJumper = agora;
    if (agora >= DURACAO_TESTE_MS || (jumper && agora - inicioJumper >= JUMPER_MS)) {
      modoRelatorio = true;
      fimTesteMs = agora;
      lcd.clear();
    } else {
      return false;
    }
  }
  static unsigned long ultimaTroca = 0;
  static uint8_t tela = 5;
  if (agora - ultimaTroca >= 4000UL) {
    ultimaTroca = agora;
    tela = (tela + 1) % 6;
    mostrarTelaRelatorio(tela);
  }
  return true;
}

#else
#define T_INI()
#define T_FIM(id)
#define T3B_MEDIR(chamada) chamada
#endif
