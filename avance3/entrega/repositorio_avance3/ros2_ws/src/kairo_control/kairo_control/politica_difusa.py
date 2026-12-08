"""Mamdani min–max/centroide con scikit-fuzzy y agente discreto para Gym."""
from collections import deque
import json
import math
from pathlib import Path
import numpy as np
import skfuzzy as fuzz
from .politica_dqn import ACTION_TABLE


def entradas_desde_estado(state):
    state=np.asarray(state,dtype=float)
    if state.shape!=(7,) or not np.isfinite(state).all() or np.any(state[:6]<-1e-6) or np.any(state[:6]>1+1e-6) or abs(state[6])>1+1e-6:
        raise ValueError('Estado normalizado inválido')
    r=np.clip(state[:5]*2,0,2)
    return np.array([np.clip(state[6]*180,-180,180),min(r[1:4]),min(r[:2])-min(r[3:])])


def discretizar(v,w):
    if not all(math.isfinite(x) for x in (v,w)):
        raise ValueError('Orden no finita')
    table=np.asarray(ACTION_TABLE)
    return int(np.argmin(((table[:,0]-v)/.15)**2+((table[:,1]-w)/1.5)**2))


class FuzzyPolicy:
    def __init__(self,path):
        self.config=json.loads(Path(path).read_text(encoding='utf-8-sig'))
        self.rules=np.array(self.config['reglas'],dtype=int)
        self.universes=[np.linspace(*v['rango'],self.config['muestras_salida']) for v in self.config['salidas']]
        self.output_mfs=[np.array([getattr(fuzz,m['tipo'])(u,m['parametros']) for m in v['membresias']])
            for u,v in zip(self.universes,self.config['salidas'])]
        self.reset()

    def reset(self):
        self.gym_time=0.
        self.history=deque()
        self.escape_until=None
        self.escape_started=None
        self.direction=1
        self.last_w=0.
        self.mode='mamdani'

    def infer(self,inputs):
        inputs=np.asarray(inputs,dtype=float)
        if inputs.shape!=(3,) or not np.isfinite(inputs).all():
            raise ValueError('Se necesitan tres entradas finitas')
        degrees=[]
        for value,var in zip(inputs,self.config['entradas']):
            if not var['rango'][0]-1e-6 <= value <= var['rango'][1]+1e-6:
                raise ValueError('Entrada fuera del universo')
            degrees.append(np.array([getattr(fuzz,m['tipo'])(np.array([value]),m['parametros'])[0] for m in var['membresias']]))
        fires=np.minimum.reduce([degrees[i][self.rules[:,i]-1] for i in range(3)])
        result=[]
        for i,(u,mfs) in enumerate(zip(self.universes,self.output_mfs)):
            heights=np.array([max(fires[self.rules[:,3+i]==j+1],default=0.) for j in range(len(mfs))])
            aggregate=np.max(np.minimum(heights[:,None],mfs),axis=0)
            if not np.any(aggregate):
                raise ValueError('Ninguna regla activa')
            result.append(float(fuzz.defuzz(u,aggregate,'centroid')))
        omega,velocity=result
        return velocity,omega

    def control_inputs(self,inputs,sim_time):
        v,w=self.infer(inputs)
        self.mode='mamdani'
        # El supervisor del rediseño se habilitará solo en una configuración separada.
        if self.config.get('supervisor_borde',False):
            v,w=self.border(inputs,sim_time,v,w)
        self.last_w=w
        return v,w

    def border(self,inputs,t,v,w):
        angle,front,side=map(float,inputs)
        self.history.append((float(t),angle,front,side,w))
        while self.history and t-self.history[0][0]>8:
            self.history.popleft()
        if self.escape_until is not None:
            if t>=self.escape_until or (t-self.escape_started>=3 and front>.6 and abs(angle)<25):
                self.escape_until=None
                self.history.clear()
            else:
                self.mode='seguir_borde'
                if front<.30:
                    return .004,self.direction*1.25
                return (.035 if front<.45 else .07),float(np.clip(2*(side-self.direction*.4),-.9,.9))
        if self.history and t-self.history[0][0]>=6:
            a=np.array(self.history)
            turns=a[:,4][np.abs(a[:,4])>.25]
            switches=int(np.count_nonzero(turns[1:]*turns[:-1]<0))
            stationary=(np.ptp(a[:,1])<12 and np.std(a[:,2])<.04 and np.std(a[:,3])<.08)
            if front<.6 and (switches>=4 or (stationary and (abs(angle)>25 or front<.28))):
                self.direction=1 if side>=-.05 else -1
                self.escape_started=float(t)
                self.escape_until=float(t)+20
                self.mode='entrada_borde'
                return .004,self.direction*1.25
        return v,w

    def control(self,state,sim_time):
        return self.control_inputs(entradas_desde_estado(state),sim_time)

    def act(self,state):
        # Agente para KairoEnv: mantiene el periodo y usa exactamente la métrica requerida.
        t=getattr(self,'gym_time',0.)
        v,w=self.control(state,t)
        self.gym_time=t+.2
        return discretizar(v,w)
