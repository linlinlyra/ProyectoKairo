import csv
import json
from pathlib import Path
import sys
import hashlib
import numpy as np
from kairo_control.politica_difusa import FuzzyPolicy,discretizar,entradas_desde_estado
from kairo_gym.env import KairoEnv


def main():
    project=Path(sys.argv[1]); version=sys.argv[2] if len(sys.argv)>2 else 'v1'
    root=project/'avance2/diseno'
    policy=FuzzyPolicy(project/f'ros2_ws/src/kairo_control/config/difuso_{version}.json')
    data=np.loadtxt(root/f'paridad_matlab_{version}.csv',delimiter=',')
    rows=[]
    for i,row in enumerate(data,1):
        v,w=policy.infer(row[:3])
        rows.append({'entrada':i,'angulo':row[0],'frontal':row[1],'lado':row[2],
            'w_matlab':row[3],'v_matlab':row[4],'w_python':w,'v_python':v,
            'error_w':abs(w-row[3]),'error_v':abs(v-row[4])})
    if len(rows)!=10 or max(r['error_w'] for r in rows)>=.06 or max(r['error_v'] for r in rows)>=.003:
        raise AssertionError('No cumple paridad menor al 2 % del rango')
    # Cobertura: extremos, signos, saturación y entradas del agente Gym.
    assert discretizar(.15,0)==0 and discretizar(.05,1.2)==2 and discretizar(.05,-1.2)==4
    assert entradas_desde_estado([.8,.6,.5,.2,.1,.5,.5]).tolist()==[90.,.4,1.]
    for angle in np.linspace(-180,180,25):
        for front in np.linspace(0,2,11):
            for side in (-2,-.15,0,.15,2):
                v,w=policy.infer([angle,front,side])
                assert 0<=v<=.15 and -1.5<=w<=1.5
    env=KairoEnv(); policy.reset()
    state,_=env.reset(seed=4200,options={'semilla_escenario':4200,'episodio':1})
    for _ in range(20):
        state,reward,terminated,truncated,info=env.step(policy.act(state))
        if terminated or truncated: break
    env.close()
    with (root/f'paridad_{version}.csv').open('w',newline='') as stream:
        writer=csv.DictWriter(stream,fieldnames=list(rows[0])); writer.writeheader(); writer.writerows(rows)
    output={'entradas':10,'error_w_max':max(r['error_w'] for r in rows),
        'error_v_max':max(r['error_v'] for r in rows),'tol_w':.06,'tol_v':.003,
        'cumple':True,'rejilla_inferencias_adicionales':1375,'agente_gym_verificado':True}
    output['sha256_config']=hashlib.sha256((project/f'ros2_ws/src/kairo_control/config/difuso_{version}.json').read_bytes()).hexdigest()
    output['sha256_motor_python']=hashlib.sha256((project/'ros2_ws/src/kairo_control/kairo_control/politica_difusa.py').read_bytes()).hexdigest()
    if version=='v2':
        temporal=np.loadtxt(root/'paridad_supervisor_matlab.csv',delimiter=',')
        policy.reset();errors=[]
        modes={'mamdani':0,'entrada_borde':1,'seguir_borde':2}
        for row in temporal:
            v,w=policy.control_inputs(row[1:4],row[0])
            if modes[policy.mode]!=int(row[6]):raise AssertionError('Difiere la máquina de estados')
            errors.append([abs(w-row[4]),abs(v-row[5])])
        error=np.max(errors,axis=0)
        if error[0]>=.06 or error[1]>=.003:raise AssertionError('Difiere supervisor MATLAB/Python')
        output.update(supervisor_pasos=len(temporal),supervisor_modos_identicos=True,
            supervisor_error_w_max=float(error[0]),supervisor_error_v_max=float(error[1]))
    coverage_path=root/f'cobertura_matlab_{version}.csv'
    if coverage_path.exists():
        coverage=np.loadtxt(coverage_path,delimiter=',');errors=[]
        for row in coverage:
            v,w=policy.infer(row[:3]);errors.append([abs(w-row[3]),abs(v-row[4])])
        error=np.max(errors,axis=0)
        if len(coverage)!=45 or error[0]>=.06 or error[1]>=.003:raise AssertionError('Difiere cobertura de reglas')
        output.update(reglas_cubiertas_matlab_python=45,cobertura_error_w_max=float(error[0]),cobertura_error_v_max=float(error[1]))
    (root/f'verificacion_{version}.json').write_text(json.dumps(output,indent=2)+'\n')
    print(json.dumps(output,indent=2))


if __name__=='__main__': main()
