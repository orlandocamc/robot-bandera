/*
 * robot_rc.c - Manejar el chasis Y mover el brazo y la rampa con el FlySky.
 * Robot bandera, Micros O2026. Blue Pill (STM32F103C8). Un solo archivo,
 * por registros, igual que servos_rc.c y motores_rc.c (los junta).
 *
 * ENTRADA: FS-iA6B en modo PPM -> PA8 (TIM1_CH1).
 * SALIDAS: motores TIM3 a 20 kHz. Cableado real del 25-nov (soldado):
 *            J7 -> driver de M1-M2 (izquierdo): PB1 = adelante, PB0 = atras
 *            J6 -> driver de M3-M4 (derecho):   PA6 = adelante, PA7 = atras
 *          (25-nov 19:50, prueba con el radio: PA7 movia M3-M4 hacia atras)
 *          PB5 = R_EN/L_EN de los dos BTS7960 (R3 de 10k a GND).
 *          servos TIM4 a 50 Hz: PB6 hombro, PB7 codo, PB8 pinza, PB9 rampa.
 *
 * CONTROL (modo 2). El SWITCH de CH5 decide que hace el stick DERECHO:
 *
 *   CH5 abajo (< 1400 us) = MANEJAR       CH5 arriba (> 1600 us) = BRAZO
 *   stick der. arriba/abajo = avance       stick der. arriba/abajo = hombro
 *   stick der. izq/der      = giro         stick der. izq/der      = pinza
 *                                          motores apagados (PB5 = 0)
 *
 *   En los DOS modos: stick izq. izq/der = codo (CH4),
 *                     acelerador (CH3)   = rampa (solo despues de verlo abajo).
 *
 *   En el control: Functions setup -> Aux. channels -> Channel 5 -> SwA
 *   (o el switch que quieran). Si no lo cambian, CH5 es la perilla VrA:
 *   girada a un lado = MANEJAR, al otro = BRAZO. Si el receptor manda menos
 *   de 5 canales, se queda en MANEJAR.
 *
 * SEGURIDAD:
 *  - Los motores solo se arman en MANEJAR, con radio OK y el stick derecho
 *    en neutro 0.5 s. Al pasar a BRAZO o perder el radio: PB5 = 0 al instante.
 *    Al regresar a MANEJAR hay que soltar el stick derecho otra vez.
 *  - Configuren el FAILSAFE del receptor (CH1 y CH2 al centro).
 *  - Duty maximo DUTY_MAX y rampa de aceleracion.
 *  - Servos: por velocidad (al soltar el stick se quedan); sin radio se quedan.
 *
 * LED PC13:
 *   encendido fijo              -> midiendo el centro de los sticks (no los toques)
 *   1 destello / s              -> no llega nada a PA8
 *   2 destellos / s             -> llega senal pero NO es PPM
 *   1 Hz, mitad encendido       -> MANEJAR, esperando stick derecho en neutro
 *   parpadeo rapido 5 Hz        -> MANEJAR armado: los motores responden
 *   casi siempre encendido, con un apagon corto cada segundo -> BRAZO
 *
 * Telemetria: USART1 TX = PA9, 115200 (CP2102 en J10).
 */
#include <stdint.h>

/* =================== AJUSTES: motores =================================== */
#define DUTY_MAX        70        /* % maximo (12 V / 16.8 V ~ 71 %). Prueben con 40 */
#define ESCALA_GIRO     80        /* % del giro en la mezcla */
#define RAMPA_PCT_S     200       /* % de duty por segundo (0 -> 100 % en 0.5 s) */
/* Canal de TIM3 de cada sentido: 0 = PA6, 1 = PA7, 2 = PB0, 3 = PB1 */
#define IZQ_CANAL_ADELANTE   3u   /* M1-M2: PB1 (J7) */
#define IZQ_CANAL_ATRAS      2u   /* M1-M2: PB0 (J7) */
#define DER_CANAL_ADELANTE   0u   /* M3-M4: PA6 (J6) */
#define DER_CANAL_ATRAS      1u   /* M3-M4: PA7 (J6) */
#define MOTOR_IZQ_INVERTIDO  0    /* 1 si ese lado gira al reves */
#define MOTOR_DER_INVERTIDO  0
#define INV_AVANCE      0         /* 1 si stick adelante = reversa */
#define INV_GIRO        0         /* 1 si gira al reves */
#define NEUTRO_MS       500       /* stick derecho en neutro este tiempo para armar */

/* =================== AJUSTES: servos ==================================== */
#define HOMBRO_MIN   1000
#define HOMBRO_MAX   2000
#define CODO_MIN     1000
#define CODO_MAX     2000
#define PINZA_MIN     800
#define PINZA_MAX    2200
#define RAMPA_MIN     900
#define RAMPA_MAX    2100

#define VEL_HOMBRO    400         /* us/s con el stick a tope (10 us ~ 1 grado) */
#define VEL_CODO      400
#define VEL_PINZA     800

#define RAMPA_SIGNO        1      /* -1 si al subir el acelerador la rampa empuja al piso */
#define RAMPA_RECORRIDO  360
#define RAMPA_VEL        300      /* us/s */

#define CODO_EN_J4    1           /* 26-nov: el codo va en J4 (PB9, XL4015 #2) porque el XL4015 #1
                                     no alcanza para 3 servos; la rampa queda en J2 (sin servo) */

#define INV_HOMBRO    1           /* 22-nov: hombro = Power HD 1501MG, gira al reves */
#define INV_CODO      0
#define INV_PINZA     0

/* =================== AJUSTES: radio ===================================== */
#define CH_GIRO       0           /* CH1: stick derecho izq/der   (MANEJAR: giro,   BRAZO: pinza) */
#define CH_AVANCE     1           /* CH2: stick derecho arr/abajo (MANEJAR: avance, BRAZO: hombro) */
#define CH_RAMPA      2           /* CH3: acelerador */
#define CH_CODO       3           /* CH4: stick izquierdo izq/der */
#define CH_MODO       4           /* CH5: switch MANEJAR / BRAZO */
#define MODO_BRAZO_US    1600     /* arriba de esto = BRAZO */
#define MODO_MANEJAR_US  1400     /* abajo de esto = MANEJAR (en medio no cambia) */

#define ZONA_MUERTA     60        /* us alrededor del centro de los sticks */
#define CENTRO_TRAMAS   25        /* ~0.5 s para medir el centro al arrancar */
#define CENTRO_MAX_DESV 150

/* =================== PPM ================================================ */
#define PPM_SYNC_MIN_US    3000u  /* hueco > 3 ms = inicio de trama */
#define PPM_PULSO_MIN_US    850u
#define PPM_PULSO_MAX_US   2150u
#define PPM_MIN_CANALES       4u
#define PPM_MAX_CANALES      10u
#define RC_TIMEOUT_MS       100u  /* trama mas vieja = sin radio */

/* =================== Registros (RM0008) ================================= */
#define REG(a)          (*(volatile uint32_t *)(a))
#define RCC_CFGR        REG(0x40021004u)
#define RCC_APB2ENR     REG(0x40021018u)
#define RCC_APB1ENR     REG(0x4002101Cu)
#define GPIOA_CRH       REG(0x40010804u)
#define GPIOA_ODR       REG(0x4001080Cu)
#define GPIOB_CRL       REG(0x40010C00u)
#define GPIOB_CRH       REG(0x40010C04u)
#define GPIOC_CRH       REG(0x40011004u)
#define GPIOC_ODR       REG(0x4001100Cu)

#define TIM4_BASE       0x40000800u
#define TIM4_CR1        REG(TIM4_BASE + 0x00u)
#define TIM4_EGR        REG(TIM4_BASE + 0x14u)
#define TIM4_CCMR1      REG(TIM4_BASE + 0x18u)
#define TIM4_CCMR2      REG(TIM4_BASE + 0x1Cu)
#define TIM4_CCER       REG(TIM4_BASE + 0x20u)
#define TIM4_PSC        REG(TIM4_BASE + 0x28u)
#define TIM4_ARR        REG(TIM4_BASE + 0x2Cu)
#define TIM4_CCR(n)     REG(TIM4_BASE + 0x34u + 4u * (uint32_t)(n))

#define TIM1_BASE       0x40012C00u
#define TIM1_CR1        REG(TIM1_BASE + 0x00u)
#define TIM1_DIER       REG(TIM1_BASE + 0x0Cu)
#define TIM1_SR         REG(TIM1_BASE + 0x10u)
#define TIM1_EGR        REG(TIM1_BASE + 0x14u)
#define TIM1_CCMR1      REG(TIM1_BASE + 0x18u)
#define TIM1_CCER       REG(TIM1_BASE + 0x20u)
#define TIM1_PSC        REG(TIM1_BASE + 0x28u)
#define TIM1_ARR        REG(TIM1_BASE + 0x2Cu)
#define TIM1_CCR1       REG(TIM1_BASE + 0x34u)


#define TIM3_BASE       0x40000400u
#define TIM3_CR1        REG(TIM3_BASE + 0x00u)
#define TIM3_EGR        REG(TIM3_BASE + 0x14u)
#define TIM3_CCMR1      REG(TIM3_BASE + 0x18u)
#define TIM3_CCMR2      REG(TIM3_BASE + 0x1Cu)
#define TIM3_CCER       REG(TIM3_BASE + 0x20u)
#define TIM3_PSC        REG(TIM3_BASE + 0x28u)
#define TIM3_ARR        REG(TIM3_BASE + 0x2Cu)
#define TIM3_CCR(n)     REG(TIM3_BASE + 0x34u + 4u * (uint32_t)(n))
#define GPIOA_CRL       REG(0x40010800u)
#define GPIOB_ODR       REG(0x40010C0Cu)

#define USART1_BASE     0x40013800u
#define USART1_SR       REG(USART1_BASE + 0x00u)
#define USART1_DR       REG(USART1_BASE + 0x04u)
#define USART1_BRR      REG(USART1_BASE + 0x08u)
#define USART1_CR1      REG(USART1_BASE + 0x0Cu)

#define SYST_CSR        REG(0xE000E010u)
#define SYST_RVR        REG(0xE000E014u)
#define SYST_CVR        REG(0xE000E018u)
#define NVIC_ISER0      REG(0xE000E100u)
#define IRQ_TIM1_CC     27u

#define HSI_HZ 8000000u
#define HSE_HZ 8000000u           /* cristal de la Blue Pill */

#define IRQ_OFF()  __asm volatile ("cpsid i" ::: "memory")
#define IRQ_ON()   __asm volatile ("cpsie i" ::: "memory")

/* =================== Relojes (leidos de RCC) ============================ */
static uint32_t s_hclk, s_pclk2, s_tim_apb1, s_tim_apb2;

static void leer_relojes(void)
{
    static const uint16_t div_ahb[8] = { 2u, 4u, 8u, 16u, 64u, 128u, 256u, 512u };
    uint32_t cfgr = RCC_CFGR;
    uint32_t sws = (cfgr >> 2) & 3u;
    uint32_t sys, hpre, ppre1, ppre2, pclk1;

    if (sws == 1u) {
        sys = HSE_HZ;
    } else if (sws == 2u) {
        uint32_t mul = ((cfgr >> 18) & 0xFu) + 2u;
        uint32_t ent;
        if (mul > 16u) { mul = 16u; }
        if (cfgr & (1u << 16)) {
            ent = (cfgr & (1u << 17)) ? HSE_HZ / 2u : HSE_HZ;
        } else {
            ent = HSI_HZ / 2u;
        }
        sys = ent * mul;
    } else {
        sys = HSI_HZ;
    }
    hpre  = (cfgr >> 4) & 0xFu;
    s_hclk = (hpre < 8u) ? sys : sys / div_ahb[hpre - 8u];
    ppre1 = (cfgr >> 8) & 7u;
    ppre2 = (cfgr >> 11) & 7u;
    pclk1   = (ppre1 < 4u) ? s_hclk : (s_hclk >> (ppre1 - 3u));
    s_pclk2 = (ppre2 < 4u) ? s_hclk : (s_hclk >> (ppre2 - 3u));
    s_tim_apb1 = (ppre1 < 4u) ? pclk1 : pclk1 * 2u;
    s_tim_apb2 = (ppre2 < 4u) ? s_pclk2 : s_pclk2 * 2u;
}

/* =================== Tiempo: SysTick a 1 ms ============================= */
static volatile uint32_t s_ms = 0u;

void SysTick_Handler(void);
void SysTick_Handler(void)
{
    s_ms++;
}

/* =================== PPM por captura de TIM1_CH1 (PA8) ================== */
static volatile uint16_t s_canal[PPM_MAX_CANALES];  /* ultima trama buena */
static volatile uint8_t  s_n_canales   = 0u;
static volatile uint32_t s_t_trama_ms  = 0u;
static volatile uint8_t  s_hay_trama   = 0u;
static volatile uint32_t s_tramas_ok   = 0u;
static volatile uint32_t s_tramas_mal  = 0u;
static volatile uint32_t s_flancos     = 0u;        /* cualquier flanco en PA8 */
static volatile uint32_t s_sync_vacios = 0u;        /* sincronias sin canales (PWM) */

static uint16_t s_trabajo[PPM_MAX_CANALES];
static uint8_t  s_n_trabajo  = 0u;
static uint8_t  s_sincronizado = 0u;
static uint16_t s_cap_previa = 0u;
static uint32_t s_ms_previo  = 0u;
static uint8_t  s_hay_previo = 0u;

static void ppm_intervalo(uint32_t us, uint32_t ahora)
{
    uint8_t i;
    if (us >= PPM_SYNC_MIN_US) {                       /* sincronia */
        if (s_sincronizado) {
            if (s_n_trabajo >= PPM_MIN_CANALES) {
                for (i = 0u; i < s_n_trabajo; i++) { s_canal[i] = s_trabajo[i]; }
                s_n_canales  = s_n_trabajo;
                s_t_trama_ms = ahora;
                s_hay_trama  = 1u;
                s_tramas_ok++;
            } else if (s_n_trabajo == 0u) {
                s_sync_vacios++;                       /* parece PWM, no PPM */
            } else {
                s_tramas_mal++;
            }
        }
        s_sincronizado = 1u;
        s_n_trabajo = 0u;
        return;
    }
    if (!s_sincronizado) { return; }
    if (us < PPM_PULSO_MIN_US || us > PPM_PULSO_MAX_US ||
        s_n_trabajo >= PPM_MAX_CANALES) {
        s_tramas_mal++;                                /* ruido: esperar otra sync */
        s_sincronizado = 0u;
        s_n_trabajo = 0u;
        return;
    }
    s_trabajo[s_n_trabajo++] = (uint16_t)us;
}

void TIM1_CC_IRQHandler(void);
void TIM1_CC_IRQHandler(void)
{
    uint32_t sr = TIM1_SR;
    if (sr & (1u << 1)) {                              /* CC1IF */
        uint16_t cap   = (uint16_t)TIM1_CCR1;          /* leer CCR1 borra CC1IF */
        uint32_t ahora = s_ms;
        uint32_t intervalo;
        if (sr & (1u << 9)) {                          /* CC1OF: se perdio un flanco */
            TIM1_SR = ~(1u << 9);
        }
        if (!s_hay_previo || (uint32_t)(ahora - s_ms_previo) > 50u) {
            intervalo = 60000u;                        /* hueco largo = sincronia */
        } else {
            intervalo = (uint16_t)(cap - s_cap_previa);
        }
        s_cap_previa = cap;
        s_ms_previo  = ahora;
        s_hay_previo = 1u;
        s_flancos++;
        ppm_intervalo(intervalo, ahora);
    }
}

/* =================== Telemetria por USART1 (sin bloquear) =============== */
static char     s_tx[260];
static uint16_t s_tx_len = 0u, s_tx_idx = 0u;

static void tx_txt(const char *s)
{
    while (*s && s_tx_len < sizeof(s_tx) - 1u) { s_tx[s_tx_len++] = *s++; }
}

static void tx_num(int32_t v)
{
    char tmp[12];
    int n = 0;
    uint32_t u;
    if (v < 0) { tx_txt("-"); u = (uint32_t)(-v); } else { u = (uint32_t)v; }
    do { tmp[n++] = (char)('0' + (u % 10u)); u /= 10u; } while (u && n < 11);
    while (n > 0 && s_tx_len < sizeof(s_tx) - 1u) { s_tx[s_tx_len++] = tmp[--n]; }
}

static void tx_servicio(void)
{
    if (s_tx_idx < s_tx_len && (USART1_SR & (1u << 7))) {   /* TXE */
        USART1_DR = (uint8_t)s_tx[s_tx_idx++];
    }
}

/* Salida de TIM4 de cada servo (0 = PB6/J1, 1 = PB7/J2, 2 = PB8/J3, 3 = PB9/J4) */
static const uint8_t salida_servo[4] = {
    0u,                         /* hombro -> J1 */
    CODO_EN_J4 ? 3u : 1u,       /* codo   -> J4 o J2 */
    2u,                         /* pinza  -> J3 */
    CODO_EN_J4 ? 1u : 3u        /* rampa  -> J2 o J4 */
};

/* =================== Utilidades ========================================= */
static int32_t limitar(int32_t v, int32_t lo, int32_t hi)
{
    if (v < lo) { return lo; }
    if (v > hi) { return hi; }
    return v;
}

/* Stick -> -1000..+1000 (milesimas), con zona muerta y sin salto al salir */
static int32_t stick_mil(uint16_t ch_us, int32_t centro, int invertir)
{
    int32_t d = limitar((int32_t)ch_us - centro, -500, 500);
    if (d > -ZONA_MUERTA && d < ZONA_MUERTA) { return 0; }
    d = (d > 0) ? d - ZONA_MUERTA : d + ZONA_MUERTA;
    d = (d * 1000) / (500 - ZONA_MUERTA);
    return invertir ? -d : d;
}

/* Paso de un servo por tick de 20 ms, en milesimas de us: stick a tope = vel us/s */
static int32_t paso_servo(int32_t mil, int32_t vel)
{
    return (mil * vel * 20) / 1000;
}

static uint32_t s_arr = 3599u;

/* duty en milesimas -1000..+1000: positivo = canal ch_r (adelante), negativo = ch_l (atras) */
static void motor(uint32_t ch_r, uint32_t ch_l, int32_t duty, int invertido)
{
    uint32_t c;
    if (invertido) { duty = -duty; }
    c = (uint32_t)((duty < 0 ? -duty : duty) * (int32_t)(s_arr + 1u) / 1000);
    if (duty > 0)      { TIM3_CCR(ch_r) = c;  TIM3_CCR(ch_l) = 0u; }
    else if (duty < 0) { TIM3_CCR(ch_r) = 0u; TIM3_CCR(ch_l) = c;  }
    else               { TIM3_CCR(ch_r) = 0u; TIM3_CCR(ch_l) = 0u; }
}

static void habilitar(int on)
{
    if (on) { GPIOB_ODR |= (1u << 5); } else { GPIOB_ODR &= ~(1u << 5); }
}

/* =================== Programa =========================================== */
int main(void)
{
    /* Servos: posiciones en milesimas de us (0 hombro, 1 codo, 2 pinza, 3 rampa) */
    int32_t pos[4] = { 1500000, 1500000, 1500000, 1500000 };
    static const int32_t lim_min[4] = { HOMBRO_MIN, CODO_MIN, PINZA_MIN, RAMPA_MIN };
    static const int32_t lim_max[4] = { HOMBRO_MAX, CODO_MAX, PINZA_MAX, RAMPA_MAX };
    /* Motores */
    int32_t  duty_izq = 0, duty_der = 0;
    /* Centro de los sticks: 0 = CH1, 1 = CH2, 2 = CH4 */
    int32_t  centro[3] = { 1500, 1500, 1500 };
    int32_t  suma[3] = { 0, 0, 0 };
    static const uint8_t ch_centro[3] = { CH_GIRO, CH_AVANCE, CH_CODO };
    uint32_t n_centro = 0u, ok_prev = 0u;
    uint32_t t_ctrl = 0u, t_tele = 0u, t_neutro = 0u;
    uint32_t vacios_prev = 0u, t_vacio = 0u;
    uint8_t  hubo_vacio = 0u, armado = 0u, en_neutro = 0u, rampa_armada = 0u;
    uint8_t  modo_brazo = 0u;
    uint32_t i;

    leer_relojes();

    RCC_APB2ENR |= (1u << 0) | (1u << 2) | (1u << 3) | (1u << 4)   /* AFIO, A, B, C */
                 | (1u << 11) | (1u << 14);                         /* TIM1, USART1  */
    RCC_APB1ENR |= (1u << 1) | (1u << 2);                           /* TIM3, TIM4 */

    SYST_RVR = s_hclk / 1000u - 1u;
    SYST_CVR = 0u;
    SYST_CSR = 7u;

    /* ---- PB5 = EN de los drivers: salida en BAJO desde el inicio ---- */
    habilitar(0);
    GPIOB_CRL = (GPIOB_CRL & ~(0xFu << 20)) | (0x2u << 20);

    /* ---- TIM3: PWM de motores a 20 kHz, todo en 0 ---- */
    s_arr = s_tim_apb1 / 20000u - 1u;
    TIM3_CR1  = 0u;
    TIM3_PSC  = 0u;
    TIM3_ARR  = s_arr;
    for (i = 0u; i < 4u; i++) { TIM3_CCR(i) = 0u; }
    TIM3_CCMR1 = (6u << 4) | (1u << 3) | (6u << 12) | (1u << 11);
    TIM3_CCMR2 = (6u << 4) | (1u << 3) | (6u << 12) | (1u << 11);
    TIM3_CCER  = (1u << 0) | (1u << 4) | (1u << 8) | (1u << 12);
    TIM3_CR1   = (1u << 7);
    TIM3_EGR   = 1u;
    TIM3_CR1  |= 1u;
    GPIOA_CRL = (GPIOA_CRL & ~(0xFFu << 24)) | (0xBBu << 24);   /* PA6, PA7 */
    GPIOB_CRL = (GPIOB_CRL & ~0xFFu) | 0xBBu;                   /* PB0, PB1 */

    /* ---- TIM4: servos, 1 cuenta = 1 us, periodo 20 ms, todos en 1500 ---- */
    TIM4_CR1  = 0u;
    TIM4_PSC  = s_tim_apb1 / 1000000u - 1u;
    TIM4_ARR  = 20000u - 1u;
    for (i = 0u; i < 4u; i++) { TIM4_CCR(i) = 1500u; }
    TIM4_CCMR1 = (6u << 4) | (1u << 3) | (6u << 12) | (1u << 11);
    TIM4_CCMR2 = (6u << 4) | (1u << 3) | (6u << 12) | (1u << 11);
    TIM4_CCER  = (1u << 0) | (1u << 4) | (1u << 8) | (1u << 12);
    TIM4_CR1   = (1u << 7);
    TIM4_EGR   = 1u;
    TIM4_CR1  |= 1u;
    GPIOB_CRL = (GPIOB_CRL & ~(0xFFu << 24)) | (0xBBu << 24);   /* PB6, PB7 */
    GPIOB_CRH = (GPIOB_CRH & ~0xFFu) | 0xBBu;                   /* PB8, PB9 */

    /* ---- PA8 captura PPM (pull-up), PA9 USART1 TX ---- */
    GPIOA_CRH = (GPIOA_CRH & ~0xFFu) | 0xB8u;
    GPIOA_ODR |= (1u << 8);
    TIM1_CR1   = 0u;
    TIM1_PSC   = s_tim_apb2 / 1000000u - 1u;
    TIM1_ARR   = 0xFFFFu;
    TIM1_CCMR1 = (1u << 0) | (3u << 4);       /* CC1S = TI1, filtro N = 8 */
    TIM1_CCER  = (1u << 0);                   /* flanco de subida */
    TIM1_EGR   = 1u;
    TIM1_SR    = 0u;
    TIM1_DIER  = (1u << 1);                   /* CC1IE */
    TIM1_CR1   = 1u;
    NVIC_ISER0 = (1u << IRQ_TIM1_CC);
    USART1_BRR = (s_pclk2 + 57600u) / 115200u;
    USART1_CR1 = (1u << 13) | (1u << 3);      /* UE, TE */

    /* ---- LED PC13 ---- */
    GPIOC_CRH = (GPIOC_CRH & ~(0xFu << 20)) | (0x2u << 20);

    tx_txt("\r\nrobot_rc: CH5 abajo=MANEJAR arriba=BRAZO | codo=CH4 rampa=CH3\r\n");

    for (;;) {
        uint32_t ahora = s_ms;
        uint16_t ch[PPM_MAX_CANALES];
        uint8_t  n, hay, rc_ok, listo;
        uint32_t t_trama, ok, mal, vacios;
        int32_t  s_giro = 0, s_avance = 0, s_codo = 0;

        tx_servicio();
        if ((uint32_t)(ahora - t_ctrl) < 20u) { continue; }
        t_ctrl = ahora;

        /* Copia atomica de la ultima trama */
        IRQ_OFF();
        n = s_n_canales;
        for (i = 0u; i < PPM_MAX_CANALES; i++) { ch[i] = s_canal[i]; }
        hay = s_hay_trama; t_trama = s_t_trama_ms;
        ok = s_tramas_ok; mal = s_tramas_mal; vacios = s_sync_vacios;
        IRQ_ON();

        rc_ok = hay && ((uint32_t)(ahora - t_trama) <= RC_TIMEOUT_MS) && (n >= 4u);
        if (vacios != vacios_prev) { vacios_prev = vacios; t_vacio = ahora; hubo_vacio = 1u; }

        /* ---- Centro de los sticks con las primeras tramas (no tocarlos) ---- */
        if (rc_ok && n_centro < CENTRO_TRAMAS && ok != ok_prev) {
            for (i = 0u; i < 3u; i++) { suma[i] += ch[ch_centro[i]]; }
            n_centro++;
            if (n_centro == CENTRO_TRAMAS) {
                for (i = 0u; i < 3u; i++) {
                    int32_t c = suma[i] / (int32_t)CENTRO_TRAMAS;
                    centro[i] = (c > 1500 - CENTRO_MAX_DESV && c < 1500 + CENTRO_MAX_DESV) ? c : 1500;
                }
            }
        }
        ok_prev = ok;
        listo = rc_ok && (n_centro >= CENTRO_TRAMAS);

        /* ---- Modo: switch de CH5 con histeresis ---- */
        if (listo) {
            if (n > CH_MODO) {
                if (ch[CH_MODO] > MODO_BRAZO_US)        { modo_brazo = 1u; }
                else if (ch[CH_MODO] < MODO_MANEJAR_US) { modo_brazo = 0u; }
            } else {
                modo_brazo = 0u;                         /* sin CH5: solo manejar */
            }
            s_giro   = stick_mil(ch[CH_GIRO],   centro[0], 0);
            s_avance = stick_mil(ch[CH_AVANCE], centro[1], 0);
            s_codo   = stick_mil(ch[CH_CODO],   centro[2], INV_CODO);
        }

        /* ---- Servos (cada 20 ms) ---- */
        if (listo) {
            int32_t objetivo, paso_max;

            pos[1] += paso_servo(s_codo, VEL_CODO);              /* codo: siempre */
            if (modo_brazo) {                                    /* stick derecho = brazo */
                pos[0] += paso_servo(INV_HOMBRO ? -s_avance : s_avance, VEL_HOMBRO);
                pos[2] += paso_servo(INV_PINZA  ? -s_giro   : s_giro,   VEL_PINZA);
            }

            /* Rampa: posicion segun el acelerador, con velocidad limitada */
            if (ch[CH_RAMPA] < 1100u) { rampa_armada = 1u; }
            if (rampa_armada) {
                int32_t a = limitar((int32_t)ch[CH_RAMPA], 1000, 2000) - 1000;
                objetivo = (1500 + RAMPA_SIGNO * (a * RAMPA_RECORRIDO) / 1000) * 1000;
                paso_max = RAMPA_VEL * 20;
                if (objetivo > pos[3] + paso_max)      { pos[3] += paso_max; }
                else if (objetivo < pos[3] - paso_max) { pos[3] -= paso_max; }
                else                                   { pos[3] = objetivo; }
            }
        }
        for (i = 0u; i < 4u; i++) {
            pos[i] = limitar(pos[i], lim_min[i] * 1000, lim_max[i] * 1000);
            TIM4_CCR(salida_servo[i]) = (uint32_t)((pos[i] + 500) / 1000);
        }

        /* ---- Motores ---- */
        {
            int32_t obj_izq = 0, obj_der = 0, paso = RAMPA_PCT_S * 20 / 100;   /* milesimas por tick */
            if (listo && !modo_brazo) {
                int32_t g = (INV_GIRO ? -s_giro : s_giro) * ESCALA_GIRO / 100;
                int32_t a = INV_AVANCE ? -s_avance : s_avance;
                int32_t mx, ai, ad;
                obj_izq = a + g;
                obj_der = a - g;
                ai = (obj_izq < 0) ? -obj_izq : obj_izq;
                ad = (obj_der < 0) ? -obj_der : obj_der;
                mx = (ai > ad) ? ai : ad;
                if (mx > 1000) { obj_izq = obj_izq * 1000 / mx; obj_der = obj_der * 1000 / mx; }
                obj_izq = obj_izq * DUTY_MAX / 100;
                obj_der = obj_der * DUTY_MAX / 100;

                /* Armado: stick derecho en neutro NEUTRO_MS */
                if (a == 0 && g == 0) {
                    if (!en_neutro) { en_neutro = 1u; t_neutro = ahora; }
                    if (!armado && (uint32_t)(ahora - t_neutro) >= NEUTRO_MS) { armado = 1u; }
                } else {
                    en_neutro = 0u;
                }
            } else {
                armado = 0u;                       /* sin radio o en BRAZO: desarmar */
                en_neutro = 0u;
            }

            if (!armado) {
                duty_izq = 0; duty_der = 0;        /* corte inmediato */
            } else {
                duty_izq += limitar(obj_izq - duty_izq, -paso, paso);
                duty_der += limitar(obj_der - duty_der, -paso, paso);
            }
            habilitar(armado);
            motor(IZQ_CANAL_ADELANTE, IZQ_CANAL_ATRAS, duty_izq, MOTOR_IZQ_INVERTIDO);   /* J7: PB1 / PB0 */
            motor(DER_CANAL_ADELANTE, DER_CANAL_ATRAS, duty_der, MOTOR_DER_INVERTIDO);   /* J6: PA6 / PA7 */
        }

        /* ---- LED ---- */
        {
            uint32_t f = ahora % 1000u;
            uint8_t on;
            if (rc_ok && n_centro < CENTRO_TRAMAS) { on = 1u; }           /* midiendo centro */
            else if (listo && modo_brazo)  { on = f >= 100u; }            /* BRAZO: apagon corto */
            else if (listo && armado)      { on = (ahora % 200u) < 100u; } /* MANEJAR armado */
            else if (listo)                { on = f < 500u; }             /* esperando neutro */
            else if (hubo_vacio && (uint32_t)(ahora - t_vacio) < 500u) {
                on = (f < 80u) || (f >= 200u && f < 280u);                 /* no es PPM */
            } else                         { on = f < 80u; }              /* sin senal */
            if (on) { GPIOC_ODR &= ~(1u << 13); } else { GPIOC_ODR |= (1u << 13); }
        }

        /* ---- Telemetria cada 100 ms ---- */
        if ((uint32_t)(ahora - t_tele) >= 100u && s_tx_idx >= s_tx_len) {
            t_tele = ahora;
            s_tx_len = 0u; s_tx_idx = 0u;
            tx_txt("rc="); tx_num(rc_ok);
            tx_txt(modo_brazo ? " BRAZO" : " MANEJAR");
            tx_txt(" arm="); tx_num(armado);
            tx_txt(" n="); tx_num(n);
            tx_txt(" ok="); tx_num((int32_t)ok);
            tx_txt(" mal="); tx_num((int32_t)mal);
            tx_txt(" | ch");
            for (i = 0u; i < 6u; i++) { tx_txt(" "); tx_num(ch[i]); }
            tx_txt(" | c "); tx_num(centro[0]); tx_txt(" "); tx_num(centro[1]); tx_txt(" "); tx_num(centro[2]);
            tx_txt(" | izq "); tx_num(duty_izq / 10); tx_txt("% der "); tx_num(duty_der / 10);
            tx_txt("% | hom "); tx_num((pos[0] + 500) / 1000);
            tx_txt(" cod ");    tx_num((pos[1] + 500) / 1000);
            tx_txt(" pin ");    tx_num((pos[2] + 500) / 1000);
            tx_txt(" ram ");    tx_num((pos[3] + 500) / 1000);
            tx_txt("\r\n");
        }
    }
}
