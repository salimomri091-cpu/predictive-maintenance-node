#include "edge_ai.h"
#include "dht22.h"
#include "rf_model.h"
#include "multisensor_model.h"
#include <math.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

static SPI_HandleTypeDef *spi;
static UART_HandleTypeDef *uart;
static int16_t raw[1600];
static float samples[1000], rotation;
static char command[32];
static unsigned used;
static int sensor_ready;
static int env_valid, distance_valid;
static int env_temp_x10, env_humidity_x10;
static float distance_cm;
static uint32_t env_time, distance_time;
static const char *ms_labels[]={"HEALTHY","MISALIGNMENT","UNBALANCE","PROCESS_ALERT"};
static const char *labels[]={"HEALTHY","MISALIGNMENT","UNBALANCE"};

static void gap(void) {
    uint32_t start=DWT->CYCCNT, ticks=(SystemCoreClock/1000000U)*6U;
    while ((uint32_t)(DWT->CYCCNT-start)<ticks) {}
}
static int transfer(uint8_t reg,uint8_t *buf,uint16_t n,int read) {
    uint8_t cmd=reg|(read?0x80:0)|(n>1?0x40:0);
    HAL_GPIO_WritePin(GPIOB,GPIO_PIN_6,GPIO_PIN_RESET);
    HAL_StatusTypeDef s=HAL_SPI_Transmit(spi,&cmd,1,20);
    if (s==HAL_OK) s=read?HAL_SPI_Receive(spi,buf,n,20):HAL_SPI_Transmit(spi,buf,n,20);
    HAL_GPIO_WritePin(GPIOB,GPIO_PIN_6,GPIO_PIN_SET);
    gap();
    return s==HAL_OK;
}
static int wr(uint8_t r,uint8_t v) {return transfer(r,&v,1,0);}
static int rd(uint8_t r,uint8_t *b,uint16_t n) {return transfer(r,b,n,1);}
static void send(const char *s) {HAL_UART_Transmit(uart,(uint8_t *)s,strlen(s),100);}
void EdgeAI_SetRotationHz(float hz) {rotation=isfinite(hz)&&hz>0&&hz<=500?hz:0;}
void EdgeAI_SetDistanceCm(float cm) {
    distance_valid=isfinite(cm)&&cm>0&&cm<=10000;
    if (distance_valid) {
        distance_cm=cm; distance_time=HAL_GetTick();
        /* Call from the main loop after a valid measurement. */
        char msg[80];
        snprintf(msg,sizeof(msg),"{\"sensor\":\"DISTANCE\",\"distance_cm_x10\":%ld}\r\n",(long)(cm*10));
        /* Encode tenths of a centimetre to avoid float printf support. */
        send(msg);
    }
}
static void command_poll(void) {
    uint8_t c;
    if (HAL_UART_Receive(uart,&c,1,0)!=HAL_OK) return;
    if(c=='\r') return;
    if(c=='\n') {
        command[used]=0;
        if(strncmp(command,"HZ ",3)==0) EdgeAI_SetRotationHz(strtof(command+3,0));
        used=0;
    } else if(used<sizeof(command)-1) command[used++]=(char)c;
    else used=0;
}
static int start_sensor(void) {
    return wr(0x2D,0)&&wr(0x38,0)&&wr(0x38,0x90)&&wr(0x2D,0x08);
}
static int init_vibration(void) {
    uint8_t id=0;
    HAL_GPIO_WritePin(GPIOB,GPIO_PIN_6,GPIO_PIN_SET);
    return rd(0,&id,1)&&id==0xE5&&wr(0x2D,0)&&wr(0x38,0)&&
           wr(0x31,0x09)&&wr(0x2C,0x0E)&&start_sensor();
}
int EdgeAI_Init(SPI_HandleTypeDef *s,UART_HandleTypeDef *u) {
    spi=s; uart=u;
    CoreDebug->DEMCR|=CoreDebug_DEMCR_TRCENA_Msk;
    DWT->CYCCNT=0; DWT->CTRL|=DWT_CTRL_CYCCNTENA_Msk;
    sensor_ready=init_vibration();
    return 1; /* Environmental readings remain available without ADXL345. */
}
static int acquire(void) {
    unsigned n=0; uint32_t last=HAL_GetTick();
    while(n<1600) {
        uint8_t status;
        command_poll();
        if(!rd(0x39,&status,1)) return 0;
        unsigned count=status&0x3F;
        if(count>=32||(uint32_t)(HAL_GetTick()-last)>100) return 0;
        if(count<16) continue;
        for(unsigned j=0;j<count&&n<1600;j++) {
            uint8_t b[6];
            if(!rd(0x32,b,6)) return 0;
            raw[n++]=(int16_t)((uint16_t)b[0]|((uint16_t)b[1]<<8));
        }
        last=HAL_GetTick();
    }
    return wr(0x2D,0)&&wr(0x38,0);
}
static void resample(void) {
    float mean=0;
    for(unsigned j=0;j<1000;j++) {
        unsigned a=j*8,end=a+8; float sum=0;
        while(a<end) {
            unsigned i=a/5,next=(i+1)*5;
            if(next>end) next=end;
            sum+=raw[i]*(float)(next-a); a=next;
        }
        samples[j]=sum*(0.0039f/8); mean+=samples[j];
    }
    mean/=1000;
    for(unsigned j=0;j<1000;j++) samples[j]-=mean;
}
static unsigned dominant(void) {
    double best=-1; unsigned bin=0;
    for(unsigned k=0;k<=500;k++) {
        double c=2*cos(6.2831853071795864769*k/1000),s1=0,s2=0;
        for(unsigned i=0;i<1000;i++) {
            double s=samples[i]+c*s1-s2; s2=s1; s1=s;
        }
        double p=s1*s1+s2*s2-c*s1*s2;
        if(p>best) {best=p; bin=k;}
    }
    return bin;
}
static int extract(float x[7]) {
    if(rotation<=0) return 0;
    double sq=0,fourth=0,peak=0;
    for(unsigned i=0;i<1000;i++) {
        double v=samples[i],v2=v*v;
        sq+=v2; fourth+=v2*v2;
        if(fabs(v)>peak) peak=fabs(v);
    }
    sq/=1000; fourth/=1000;
    if(sq<1e-12) return 0;
    x[0]=sqrt(sq); x[1]=sq; x[2]=peak; x[3]=fourth/(sq*sq)-3;
    x[4]=dominant(); x[5]=sq; x[6]=x[4]/rotation;
    return 1;
}
void EdgeAI_Run(void) {
    send("Edge AI ready. Send HZ <rotation Hz> then Enter\r\n");
    uint32_t last_env=0;
    for(;;) {
        uint32_t now=HAL_GetTick();
        if ((uint32_t)(now-last_env)>=2500U) {
            int temp, humidity;
            if (DHT22_Read(&temp,&humidity)) {
                env_valid=1; env_temp_x10=temp; env_humidity_x10=humidity;
                env_time=HAL_GetTick();
                char env[96];
                snprintf(env,sizeof(env),"{\"sensor\":\"DHT22\",\"temp_c_x10\":%d,\"humidity_pct_x10\":%d}\r\n",temp,humidity);
                send(env);
            } else {
                env_valid=0;
                send("{\"sensor\":\"DHT22\",\"error\":\"read_failed\"}\r\n");
            }
            last_env=HAL_GetTick();
        }
        if (!sensor_ready) {
            sensor_ready=init_vibration();
            HAL_Delay(100);
            continue;
        }
        if(acquire()) {
            float x[10],p[4]={0};
            resample();
            if(extract(x)) {
                uint32_t tick=HAL_GetTick();
                int use_env=env_valid&&(uint32_t)(tick-env_time)<10000U;
                int use_dist=distance_valid&&(uint32_t)(tick-distance_time)<10000U;
                int c;
                const char *state, *scope;
                if (use_env) {
                    x[7]=env_temp_x10/10.0f; x[8]=env_humidity_x10/10.0f;
                    x[9]=use_dist?distance_cm:0;
                    c=use_dist?ms_full_predict(x,p):ms_env_predict(x,p);
                    state=ms_labels[c]; scope=use_dist?"all":"vibration_environment";
                } else {
                    float old_p[3];
                    c=rf_predict(x,old_p); p[c]=old_p[c];
                    state=labels[c]; scope="vibration";
                }
                char msg[224];
                snprintf(msg,sizeof(msg),"{\"state\":\"%s\",\"model_scope\":\"%s\",\"score_permille\":%d,\"rms_mg\":%d,\"dominant_hz\":%d}\r\n",
                         state,scope,(int)(p[c]*1000),(int)(x[0]*1000),(int)x[4]);
                send(msg);
            } else send("{\"error\":\"rotation_or_signal_invalid\"}\r\n");
        } else send("{\"error\":\"acquisition\"}\r\n");
        if(!start_sensor()) {sensor_ready=0; send("{\"error\":\"sensor_restart\"}\r\n"); HAL_Delay(100);}
    }
}


