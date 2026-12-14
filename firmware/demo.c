#define F_CPU 16000000UL
#include <avr/io.h>
#include <util/delay.h>
static void tx(char c){ while(!(UCSR0A&(1<<UDRE0))); UDR0=c; }
static void put(const char*s){ while(*s) tx(*s++); }
static void num(unsigned v){ char b[5]; int n=0; do{ b[n++]='0'+v%10; v/=10; }while(v); while(n) tx(b[--n]); }
int main(void){
    DDRB=1<<5; PORTD=1<<2;
    UCSR0A=1<<U2X0; UBRR0=207; UCSR0B=(1<<RXEN0)|(1<<TXEN0);
    ADMUX=1<<REFS0; ADCSRA=(1<<ADEN)|7;
    put("ready\n");
    unsigned t=0, led=0; unsigned char was=0;
    for(;;){
        ADCSRA|=1<<ADSC; while(ADCSRA&(1<<ADSC));
        unsigned a=ADC;
        unsigned char down=!(PIND&(1<<2));
        if(down!=was){ was=down; put(down?"button down\n":"button up\n"); }
        if(UCSR0A&(1<<RXC0)){ char c=UDR0; tx(c); }
        if(++led>=5+a/16){ led=0; PINB=1<<5; }
        if(down) PORTB|=1<<5;
        if(++t>=100){ t=0; put("A0="); num(a); tx('\n'); }
        _delay_ms(10);
    }
}
