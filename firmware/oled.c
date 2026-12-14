#define F_CPU 16000000UL
#include <avr/io.h>
static void go(uint8_t c){ TWCR=c|(1<<TWINT)|(1<<TWEN); while(!(TWCR&(1<<TWINT))); }
static void tx(uint8_t b){ TWDR=b; go(0); }
static void begin(uint8_t ctl){ go(1<<TWSTA); tx(0x78); tx(ctl); }
static void end(void){ TWCR=(1<<TWINT)|(1<<TWEN)|(1<<TWSTO); }
static const uint8_t font[10][3]={{31,17,31},{18,31,16},{29,21,23},{21,21,31},{7,4,31},{23,21,29},{31,21,29},{1,1,31},{31,21,31},{23,21,31}};
int main(void){
    TWBR=72; ADMUX=1<<REFS0; ADCSRA=(1<<ADEN)|7;
    static const uint8_t setup[]={0xAE,0x20,0x00,0x8D,0x14,0xAF};
    begin(0x00); for(uint8_t i=0;i<sizeof setup;i++) tx(setup[i]); end();
    uint8_t beat=0;
    for(;;){
        ADCSRA|=1<<ADSC; while(ADCSRA&(1<<ADSC));
        unsigned a=ADC;
        uint8_t d[4]={a/1000,a/100%10,a/10%10,a%10}, first=a>=1000?0:1;
        begin(0x00); tx(0x21); tx(0); tx(127); tx(0x22); tx(0); tx(7); end();
        begin(0x40);
        for(uint8_t p=0;p<8;p++) for(uint8_t x=0;x<128;x++){
            uint8_t v=0, k=x/16, c=(x%16)/4;
            if((p==1||p==2) && k<4-first && c<3){
                uint8_t col=font[d[k+first]][c]; unsigned big=0;
                for(uint8_t i=0;i<5;i++) if(col&(1<<i)) big|=3u<<(2*i);
                v=p==1?big:big>>8;
            }
            if((p==4||p==5) && x<a/8) v=0xFF;
            if(p==7 && x==beat) v=0xFF;
            tx(v);
        }
        end(); beat=(beat+4)&127;
    }
}
