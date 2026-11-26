/*
 * centrar_servos.c - Pulso fijo para centrar servos antes de poner los horns.
 * Robot bandera, Micros O2026. Blue Pill (STM32F103C8).
 *
 * Saca 50 Hz por PB6..PB9 (TIM4 CH1..CH4), los mismos pines que el firmware:
 *   PB6 = J1   PB7 = J2   PB8 = J3   PB9 = J4
 * El LED de PC13 parpadea 1 vez por segundo = el programa esta corriendo.
 *
 * No usa ningun header del fabricante (solo direcciones de registros del
 * RM0008), asi que compila en cualquier proyecto de Keil para F103: quiten
 * su main.c y pongan este.
 * Calcula solo el reloj del timer leyendo RCC (funciona igual si el
 * SystemInit del proyecto dejo el micro en 8 MHz o en 72 MHz).
 *
 * CONEXION (un servo a la vez):
 *   Servo rojo  -> +6.0 V del XL4015 (o +5 V del Mini560)
 *   Servo cafe  -> GND del regulador  Y  GND de la Blue Pill (tierra comun)
 *   Servo senal -> PB6 (o el pin que quieran; todos dan su pulso)
 *   NUNCA alimenten un servo grande del 5V/3V3 de la Blue Pill ni del USB.
 */
#include <stdint.h>

/* ---- Pulsos en microsegundos (cambien aqui y vuelvan a grabar) -------- */
static const uint16_t PULSO_US[4] = { 1500u, 1500u, 1500u, 1500u };

/* ---- Registros (RM0008) ------------------------------------------------ */
#define REG(a)          (*(volatile uint32_t *)(a))
#define RCC_CFGR        REG(0x40021004u)
#define RCC_APB2ENR     REG(0x40021018u)
#define RCC_APB1ENR     REG(0x4002101Cu)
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

#define HSI_HZ 8000000u
#define HSE_HZ 8000000u          /* cristal de la Blue Pill */

/* Reloj que le llega a TIM4 (APB1 x1 o x2), leido de RCC_CFGR. */
static uint32_t reloj_tim4_hz(void)
{
    uint32_t cfgr = RCC_CFGR;
    uint32_t sws = (cfgr >> 2) & 3u;
    uint32_t sys;
    if (sws == 1u) {
        sys = HSE_HZ;
    } else if (sws == 2u) {
        uint32_t mul = ((cfgr >> 18) & 0xFu) + 2u;
        uint32_t ent;
        if (mul > 16u) { mul = 16u; }
        if (cfgr & (1u << 16)) {                       /* PLLSRC = HSE */
            ent = (cfgr & (1u << 17)) ? HSE_HZ / 2u : HSE_HZ;
        } else {
            ent = HSI_HZ / 2u;
        }
        sys = ent * mul;
    } else {
        sys = HSI_HZ;
    }
    {
        static const uint16_t div_ahb[8] = { 2u, 4u, 8u, 16u, 64u, 128u, 256u, 512u };
        uint32_t hpre = (cfgr >> 4) & 0xFu;
        uint32_t hclk = (hpre < 8u) ? sys : sys / div_ahb[hpre - 8u];
        uint32_t ppre1 = (cfgr >> 8) & 7u;
        if (ppre1 < 4u) {
            return hclk;                               /* APB1 /1 -> x1 */
        }
        return (hclk >> (ppre1 - 3u)) * 2u;            /* APB1 /n -> x2 */
    }
}

static void espera_aprox_ms(uint32_t ms, uint32_t f_cpu)
{
    volatile uint32_t n = (f_cpu / 4000u) * ms;        /* ~4 ciclos por vuelta */
    while (n--) { }
}

int main(void)
{
    uint32_t f_tim = reloj_tim4_hz();
    uint32_t i;

    RCC_APB2ENR |= (1u << 0) | (1u << 3) | (1u << 4);  /* AFIO, GPIOB, GPIOC */
    RCC_APB1ENR |= (1u << 2);                          /* TIM4 */

    /* TIM4: 1 cuenta = 1 us, periodo 20 ms */
    TIM4_CR1  = 0u;
    TIM4_PSC  = f_tim / 1000000u - 1u;
    TIM4_ARR  = 20000u - 1u;
    for (i = 0u; i < 4u; i++) {
        uint16_t us = PULSO_US[i];
        if (us < 500u)  { us = 500u; }
        if (us > 2500u) { us = 2500u; }
        TIM4_CCR(i) = us;
    }
    /* PWM modo 1 con precarga en los 4 canales */
    TIM4_CCMR1 = (6u << 4) | (1u << 3) | (6u << 12) | (1u << 11);
    TIM4_CCMR2 = (6u << 4) | (1u << 3) | (6u << 12) | (1u << 11);
    TIM4_CCER  = (1u << 0) | (1u << 4) | (1u << 8) | (1u << 12);
    TIM4_CR1   = (1u << 7);                            /* ARPE */
    TIM4_EGR   = 1u;                                   /* UG: carga PSC/CCR */
    TIM4_CR1  |= 1u;                                   /* CEN */

    /* PB6, PB7 (CRL) y PB8, PB9 (CRH): alterna push-pull 50 MHz = 0xB */
    GPIOB_CRL = (GPIOB_CRL & ~(0xFFu << 24)) | (0xBBu << 24);
    GPIOB_CRH = (GPIOB_CRH & ~0xFFu) | 0xBBu;

    /* PC13 (LED, activo en bajo): salida push-pull 2 MHz = 0x2 */
    GPIOC_CRH = (GPIOC_CRH & ~(0xFu << 20)) | (0x2u << 20);

    for (;;) {
        GPIOC_ODR &= ~(1u << 13);                      /* LED encendido */
        espera_aprox_ms(100u, f_tim);
        GPIOC_ODR |= (1u << 13);                       /* LED apagado */
        espera_aprox_ms(900u, f_tim);
    }
}
