"""Ajuste fino con validación separada, checkpoints persistentes y selección."""
import argparse
from dataclasses import asdict
import json
from pathlib import Path
import shutil
import time
from filelock import FileLock
import numpy as np
import torch
from .dqn import DQNAgent, DQNConfig
from .gazebo_env import GazeboKairoEnv
from .policy import NumpyPolicy
from .train import write_json, write_csv
from .train_gazebo import sha256, verify_checkpoint
from .warm_start import warm_start


def best_validation(records):
    if not records or records[0]['episodio_entrenamiento'] != 0:
        raise ValueError('Falta referencia inicial de validación')
    epochs = [r['episodio_entrenamiento'] for r in records]
    if len(set(epochs)) != len(epochs):
        raise ValueError('Validaciones duplicadas')
    return max(records, key=lambda r: r['metas'])  # max conserva el primero si empatan.


def atomic_copy(source, destination):
    tmp = destination.with_name(destination.name+'.tmp')
    shutil.copyfile(source, tmp)
    tmp.replace(destination)


def refresh_best(root, validations):
    if not validations:
        return
    best = best_validation(validations)
    folder = root/f"validacion_{best['episodio_entrenamiento']:04d}"
    if sha256(folder/'politica_evaluada.npz') != best['sha256_politica']:
        raise ValueError('Pesos del checkpoint seleccionado modificados')
    atomic_copy(folder/'politica_evaluada.npz', root/'politica_mejor.npz')
    atomic_copy(folder/'checkpoint.pt', root/'checkpoint_mejor.pt')
    write_json(root/'seleccion.json', {'episodio_seleccionado': best['episodio_entrenamiento'],
        'metas_validacion': best['metas'], 'episodios_validacion': 3,
        'sha256_politica_mejor': best['sha256_politica'],
        'regla': 'Mayor número de metas; los empates conservan el checkpoint más antiguo.',
        'es_referencia_inicial': best['episodio_entrenamiento'] == 0,
        'alcance': 'Selección sobre validación de 3 escenarios, no prueba formal de 20 episodios.'})


def validate(agent, env, root, completed, noise, base_episode):
    folder = root/f'validacion_{completed:04d}'
    folder.mkdir(exist_ok=True)
    snapshot = folder/'politica_evaluada.npz'
    if snapshot.exists():
        policy = NumpyPolicy(snapshot)
        for i, layer in enumerate((agent.online.layers[0],agent.online.layers[2],agent.online.layers[4]),1):
            np.testing.assert_array_equal(policy.arrays[f'w{i}'], layer.weight.detach().cpu().numpy())
            np.testing.assert_array_equal(policy.arrays[f'b{i}'], layer.bias.detach().cpu().numpy())
    else:
        agent.export(snapshot, completed, phase='gazebo_validation_snapshot',
            base_training_episode=base_episode, noise=noise)
        policy = NumpyPolicy(snapshot)
    digest = sha256(snapshot)
    previous_output = env.output
    env.output = folder/'escenarios'
    counts_before = (agent.total_steps, agent.updates, agent.replay.size)
    rng_before = json.dumps(agent.rng.bit_generator.state, sort_keys=True)
    online_before = {key: value.clone() for key,value in agent.online.state_dict().items()}
    results = []
    try:
        for episode in range(1,4):
            path = folder/f'resultado_{episode:02d}.json'
            if path.exists():
                result = json.loads(path.read_text())
                if result['sha256_politica'] != digest or result['semilla'] != 4070 or result['episodio'] != episode:
                    raise ValueError('Validación persistida no coincide')
                results.append(result)
                continue
            write_json(root/'estado.json', {'estado':'validando','episodio_checkpoint':completed,
                'escenario_validacion':episode,'validaciones_completas':len(results),
                'pasos_entrenamiento':agent.total_steps,'actualizaciones':agent.updates})
            state, info = env.reset(seed=4070+episode,
                options={'semilla_escenario':4070,'episodio':episode})
            rows, total = [], 0.
            try:
                while True:
                    action = policy.act(state)  # Greedy sin consumir RNG de exploración del agente.
                    state, reward, terminated, truncated, info = env.step(action)
                    total += reward
                    rows.append({'paso':info['pasos'],'accion':action,'recompensa':reward,
                        'resultado':info['resultado'],'scan_ns':info['scan_ns'],
                        'distancia_meta_m':info['distancia_meta_m'],'min_centro_m':info['min_centro_m'],
                        'terminated':terminated,'truncated':truncated})
                    if len(rows)%25 == 0:
                        write_json(root/'estado.json', {'estado':'validando','episodio_checkpoint':completed,
                            'escenario_validacion':episode,'pasos_escenario':len(rows),
                            'pasos_entrenamiento':agent.total_steps,'actualizaciones':agent.updates})
                    if terminated or truncated:
                        break
            except BaseException:
                if rows:
                    write_csv(folder/f'transiciones_{episode:02d}_interrumpidas_{time.time_ns()}.csv',rows)
                raise
            result = {'episodio':episode,'semilla':4070,'sha256_politica':digest,
                'ejecucion_id':info['ejecucion_id'],'resultado':info['resultado'],
                'pasos':info['pasos'],'recompensa':total,'tiempo_simulado_s':info['tiempo_simulado_s'],
                'distancia_meta_m':info['distancia_meta_m'],'min_centro_m':info['min_centro_m']}
            write_csv(folder/f'transiciones_{episode:02d}.csv',rows)
            write_json(path,result)
            results.append(result)
            print(json.dumps({'fase':'validacion','checkpoint':completed,**result}),flush=True)
    finally:
        env.output = previous_output
    if counts_before != (agent.total_steps,agent.updates,agent.replay.size) or rng_before != json.dumps(agent.rng.bit_generator.state,sort_keys=True):
        raise AssertionError('La validación modificó el aprendizaje o la exploración')
    for key,value in agent.online.state_dict().items():
        if not torch.equal(value,online_before[key]):
            raise AssertionError('La validación modificó pesos')
    record = {'episodio_entrenamiento':completed,'semilla_validacion':4070,'episodios':3,
        'metas':sum(r['resultado']=='meta' for r in results),
        'colisiones':sum(r['resultado']=='colision' for r in results),
        'tiempos_agotados':sum(r['resultado']=='tiempo_agotado' for r in results),
        'recompensa_media':float(np.mean([r['recompensa'] for r in results])),
        'sha256_politica':digest,'sin_cambios_replay_pesos_rng':True}
    write_json(folder/'resumen.json',record)
    return record


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--salida',type=Path,required=True)
    parser.add_argument('--episodios',type=int,default=10)
    parser.add_argument('--reanudar',action='store_true')
    args = parser.parse_args()
    if args.episodios < 1:
        parser.error('El total debe ser positivo')
    torch.set_num_threads(1)
    root = args.salida
    root.mkdir(parents=True,exist_ok=True)
    with FileLock(str(root/'.entrenamiento.lock'),timeout=0):
        initial = NumpyPolicy(root/'politica_inicial.npz')
        noise = initial.metadata.get('noise',{'sigma_dist':.01,'sigma_pos':.005,'sigma_yaw':.01})
        config = DQNConfig(seed=4100,learning_rate=.00005)
        cfg = {'fase':'gazebo_validacion_periodica','dqn':asdict(config),'epsilon_inicial':.2,
            'semilla_entrenamiento':4100,'semilla_validacion':4070,'semilla_prueba_reservada':4090,
            'validar_cada':5,'episodios_validacion':3,'ruido':noise,
            'sha256_inicial':sha256(root/'politica_inicial.npz'),
            'sha256_modelo':sha256(root/'modelo_evaluado.sdf'),'sha256_mundo':sha256(root/'mundo_evaluado.sdf'),
            'regla_seleccion':'Solo aumenta el número de metas; empates conservan el anterior.'}
        checkpoint = root/'checkpoint_actual.pt'
        if args.reanudar:
            if json.loads((root/'configuracion.json').read_text()) != cfg:
                raise ValueError('Cambió la configuración o una entrada')
            agent,data = DQNAgent.restore(checkpoint)
            history,validations = data['history'],data['validation']
            completed = data['completed']
            if completed != len(history) or completed > args.episodios:
                raise ValueError('Historial incoherente u objetivo inferior al checkpoint')
            refresh_best(root,validations)
        else:
            if checkpoint.exists() or (root/'configuracion.json').exists():
                raise FileExistsError('Usar salida nueva o --reanudar')
            agent = DQNAgent(config)
            warm_start(agent,root/'politica_inicial.npz')
            history,validations,completed = [],[],0
            write_json(root/'configuracion.json',cfg)
            agent.checkpoint(checkpoint,0,history,validations,(0.,0.),noise)
        write_csv(root/'historial.csv',history)
        write_csv(root/'validaciones.csv',validations)
        env = None
        rows,episode = [],completed+1
        start = time.perf_counter()
        def commit_validation(milestone):
            record = validate(agent,env,root,milestone,noise,initial.metadata['episode'])
            validations.append(record)
            best = best_validation(validations)
            score = (float(best['metas']),0.)
            folder = root/f'validacion_{milestone:04d}'
            agent.checkpoint(folder/'checkpoint.pt',milestone,history,validations,score,noise)
            agent.checkpoint(checkpoint,milestone,history,validations,score,noise)
            write_csv(root/'validaciones.csv',validations)
            refresh_best(root,validations)
            print(json.dumps({'fase':'seleccion','checkpoint':milestone,
                'mejor_checkpoint':best['episodio_entrenamiento'],'metas_mejor':best['metas']}),flush=True)
        try:
            pending = not validations or (completed > 0 and (completed%5==0 or completed==args.episodios)
                and completed not in {v['episodio_entrenamiento'] for v in validations})
            if completed < args.episodios or pending:
                env = GazeboKairoEnv(root/'episodios',**noise)
            if pending:
                commit_validation(completed)
            for episode in range(completed+1,args.episodios+1):
                rows = []
                epsilon = max(config.epsilon_min,.2*config.epsilon_decay**(episode-1))
                write_json(root/'estado.json',{'estado':'entrenando','episodio_actual':episode,
                    'completados':len(history),'objetivo':args.episodios,
                    'pasos':agent.total_steps,'actualizaciones':agent.updates})
                state,info = env.reset(seed=4100+episode,
                    options={'semilla_escenario':4100,'episodio':episode})
                rows,losses,total = [],[],0.
                while True:
                    action = agent.act(state,epsilon)
                    next_state,reward,terminated,truncated,info = env.step(action)
                    loss = agent.observe(state,action,reward,next_state,terminated)
                    total += reward
                    if loss is not None:
                        losses.append(loss)
                    rows.append({'paso':info['pasos'],'accion':action,'recompensa':reward,
                        'terminated':terminated,'truncated':truncated,'loss':loss,
                        'estado':json.dumps(state.tolist()),'siguiente_estado':json.dumps(next_state.tolist()),
                        'scan_ns':info['scan_ns'],'edad_scan_s':info['edad_scan_s']})
                    state = next_state
                    if len(rows)%10==0:
                        write_json(root/'estado.json',{'estado':'entrenando','episodio_actual':episode,
                            'completados':len(history),'objetivo':args.episodios,'pasos_episodio':len(rows),
                            'pasos':agent.total_steps,'actualizaciones':agent.updates})
                    if terminated or truncated:
                        break
                history.append({'episodio':episode,'semilla':4100,'epsilon':epsilon,
                    'ejecucion_id':info['ejecucion_id'],'resultado':info['resultado'],'pasos':info['pasos'],
                    'recompensa':total,'loss_media':float(np.mean(losses)) if losses else None,
                    'pasos_acumulados':agent.total_steps,'actualizaciones':agent.updates})
                write_csv(root/f'transiciones_{episode:04d}.csv',rows)
                best = best_validation(validations)
                agent.checkpoint(checkpoint,episode,history,validations,(float(best['metas']),0.),noise)
                write_csv(root/'historial.csv',history)
                agent.export(root/'politica_actual.npz',episode,phase='gazebo_validated_training',
                    base_training_episode=initial.metadata['episode'],noise=noise,validation_selected=False)
                print(json.dumps({'fase':'entrenamiento',**history[-1]}),flush=True)
                if episode%5==0 or episode==args.episodios:
                    rows = []  # El episodio ya está confirmado; un fallo aquí pertenece a validación.
                    commit_validation(episode)
            refresh_best(root,validations)
            write_json(root/'verificacion_checkpoint.json',verify_checkpoint(agent,checkpoint))
            best = best_validation(validations)
            final = {'estado':'completo','episodios':len(history),'pasos':agent.total_steps,
                'actualizaciones':agent.updates,'validaciones':validations,
                'checkpoint_seleccionado':best['episodio_entrenamiento'],'metas_validacion_mejor':best['metas'],
                'wall_s_esta_invocacion':time.perf_counter()-start,
                'alcance':'Selección por 3 escenarios de validación; no es prueba formal ni publicación de pesos.'}
            write_json(root/'estado.json',final)
            print(json.dumps(final,indent=2),flush=True)
        except BaseException as exc:
            if rows:
                write_csv(root/f'transiciones_{episode:04d}_interrumpidas_{time.time_ns()}.csv',rows)
            write_json(root/'estado.json',{'estado':'interrumpido','error':str(exc),
                'completados_checkpoint':len(history),'validaciones_confirmadas':len(validations),
                'nota':'Reanudar desde checkpoint; resultados válidos de validación se conservan.'})
            raise
        finally:
            if env is not None:
                env.close()


if __name__ == '__main__':
    main()
