#define F_CPU 16000000UL
#include <avr/io.h>
#include <util/delay.h>
int main(void){
    DDRD=(1<<6)|(1<<3); DDRB=1<<1; PORTD=1<<2;
    TCCR0A=(1<<COM0A1)|(1<<WGM01)|(1<<WGM00); TCCR0B=(1<<CS01)|(1<<CS00);
    TCCR1A=(1<<COM1A1)|(1<<WGM11); TCCR1B=(1<<WGM13)|(1<<WGM12)|(1<<CS11); ICR1=39999; OCR1A=3000;
    TCCR2B=1<<CS22;
    ADMUX=1<<REFS0; ADCSRA=(1<<ADEN)|7;
    for(;;){
        ADCSRA|=1<<ADSC; while(ADCSRA&(1<<ADSC));
        unsigned a=ADC;
        OCR0A=a>>2; OCR1A=2000+a*2; OCR2A=249-(a>>3);
        TCCR2A=(PIND&(1<<2)) ? (1<<WGM21) : ((1<<WGM21)|(1<<COM2B0));
        _delay_ms(10);
    }
}
