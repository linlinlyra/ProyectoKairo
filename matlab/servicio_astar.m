function servicio_astar(root)
% Planificación y Pure Pursuit oficiales de MATLAB; transporte JSON con WSL.
try
protocol = jsondecode(fileread(fullfile(root, 'protocolo.json')));
routes = struct([]);
for i = 1:numel(protocol.casos)
    c = protocol.casos(i);
    map = binaryOccupancyMap(2, 2, 20);
    map.GridLocationInWorld = [-1 -1];
    [xx, yy] = meshgrid(-.975:.05:.975, -.975:.05:.975);
    points = [xx(:) yy(:)];
    % Radio de cilindro 0.075 + robot 0.13 + margen 0.025 m.
    occupied = abs(points(:,1)) > .845 | abs(points(:,2)) > .845;
    for j = 1:numel(c.obstaculos_mapa)
        o = c.obstaculos_mapa(j);
        occupied = occupied | hypot(points(:,1)-o.x, points(:,2)-o.y) <= .23;
    end
    setOccupancy(map, points, double(occupied));
    planner = plannerAStarGrid(map, 'DiagonalSearch', 'off');
    start = [c.robot.x c.robot.y];
    goal = [c.meta.x c.meta.y];
    status = 'ruta'; explanation = '';
    tic;
    try
        gridPath = plan(planner, world2grid(map, start), world2grid(map, goal));
        if isempty(gridPath)
            status = 'sin_ruta'; route = zeros(0, 2);
        else
            route = [start; grid2world(map, gridPath); goal];
            route = route([true; any(abs(diff(route)) > 1e-9, 2)], :);
        end
    catch error
        % Un inicio o una meta ocupados en el mapa antiguo son fallos de planificación.
        if checkOccupancy(map, start) || checkOccupancy(map, goal)
            status = 'sin_ruta'; route = zeros(0, 2); explanation = error.message;
        else
            rethrow(error);
        end
    end
    planMs = toc*1000;
    routes(i).modo = c.modo;
    routes(i).episodio = c.episodio;
    routes(i).episodio_mapa = c.episodio_mapa;
    routes(i).estado = status;
    routes(i).explicacion = explanation;
    routes(i).puntos = route;
    routes(i).tiempo_planificacion_ms = planMs;
    routes(i).longitud_planificada_m = sum(vecnorm(diff(route), 2, 2));
end
writeJson(fullfile(root, 'rutas.json'), struct('matlab', version, ...
    'planificador', 'plannerAStarGrid', 'seguidor', 'controllerPurePursuit', 'rutas', routes));
% Compilar/inicializar el seguidor antes de iniciar el reloj de los episodios.
ticWarmup = tic;
firstRoute = find(strcmp({routes.estado}, 'ruta'), 1);
warmup = controllerPurePursuit('Waypoints', routes(firstRoute).puntos, ...
    'DesiredLinearVelocity', .12, 'MaxAngularVelocity', 1.2, 'LookaheadDistance', .18);
warmup([routes(firstRoute).puntos(1,:) 0]);
warmupMs = toc(ticWarmup)*1000;
mkdir(fullfile(root, 'solicitudes')); mkdir(fullfile(root, 'respuestas'));
writeJson(fullfile(root, 'listo.json'), struct('estado', 'listo', 'rutas', numel(routes), 'calentamiento_ms', warmupMs));
completed = containers.Map('KeyType', 'char', 'ValueType', 'logical');
currentUid = ''; controller = []; served = 0;
timer = tic;
while ~isfile(fullfile(root, 'detener'))
    if toc(timer) > 7200
        error('Kairo:Timeout', 'El servicio superó dos horas.');
    end
    files = dir(fullfile(root, 'solicitudes', '*.json'));
    if isempty(files), pause(.01); continue; end
    files = files(~cellfun(@(name) isKey(completed,name), {files.name}));
    if isempty(files), pause(.01); continue; end
    [~, order] = sort([files.datenum]);
    file = files(order(1));
    requestPath = fullfile(file.folder, file.name);
    try
        request = jsondecode(fileread(requestPath));
    catch
        % Una entrada recién visible en NTFS/WSL puede aún no abrirse.
        pause(.01); continue;
    end
    index = find(strcmp({routes.modo}, request.modo) & [routes.episodio] == request.episodio, 1);
    if isempty(index), error('Kairo:Ruta', 'No existe el caso solicitado.'); end
    if ~strcmp(request.ejecucion_id, currentUid)
        currentUid = request.ejecucion_id;
        if strcmp(routes(index).estado, 'ruta')
            controller = controllerPurePursuit('Waypoints', routes(index).puntos, ...
                'DesiredLinearVelocity', .12, 'MaxAngularVelocity', 1.2, 'LookaheadDistance', .18);
        else
            controller = [];
        end
    end
    ticControl = tic;
    if isempty(controller)
        v = 0; w = 0;
    else
        [v, w] = controller(reshape(request.pose, 1, 3));
        goal = routes(index).puntos(end,:);
        if norm(reshape(request.pose(1:2),1,2)-goal) < .12, v = 0; w = 0; end
    end
    controlMs = toc(ticControl)*1000;
    writeJson(fullfile(root, 'respuestas', [request.id '.json']), struct('id', request.id, ...
        'ejecucion_id', currentUid, 'v', v, 'w', w, 'tiempo_control_ms', controlMs, ...
        'estado_ruta', routes(index).estado));
    completed(file.name) = true; served = served+1;
end
writeJson(fullfile(root, 'servicio_final.json'), struct('solicitudes', served, 'estado', 'cerrado'));
catch error
    writeJson(fullfile(root, 'error_servidor.json'), struct('mensaje', error.message, 'identificador', error.identifier));
    rethrow(error);
end
end

function writeJson(path, value)
tmp = [path '.tmp'];
stream = fopen(tmp, 'w');
assert(stream >= 0, 'No se pudo escribir el intercambio JSON');
cleanup = onCleanup(@() fclose(stream));
fwrite(stream, jsonencode(value), 'char');
clear cleanup;
movefile(tmp, path, 'f');
end
