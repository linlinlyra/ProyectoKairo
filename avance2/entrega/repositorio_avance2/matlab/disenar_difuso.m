function disenar_difuso(project, version)
if nargin<2, version='v1'; end
root=fullfile(project,'avance2','diseno');
c=jsondecode(fileread(fullfile(project,'ros2_ws','src','kairo_control','config',['difuso_' version '.json'])));
fis=mamfis('Name',c.nombre,'AndMethod','min','OrMethod','max', ...
    'ImplicationMethod','min','AggregationMethod','max','DefuzzificationMethod','centroid');
for k=1:numel(c.entradas)
    a=c.entradas(k); fis=addInput(fis,reshape(a.rango,1,[]),'Name',a.nombre);
    for j=1:numel(a.membresias)
        m=a.membresias(j); fis=addMF(fis,a.nombre,m.tipo,reshape(m.parametros,1,[]),'Name',m.nombre);
    end
end
for k=1:numel(c.salidas)
    a=c.salidas(k); fis=addOutput(fis,reshape(a.rango,1,[]),'Name',a.nombre);
    for j=1:numel(a.membresias)
        m=a.membresias(j); fis=addMF(fis,a.nombre,m.tipo,reshape(m.parametros,1,[]),'Name',m.nombre);
    end
end
fis=addRule(fis,c.reglas);
writeFIS(fis,fullfile(root,['kairo_difuso_' version '.fis']));
x=jsondecode(fileread(fullfile(root,'entradas_paridad.json')));
options=evalfisOptions('NumSamplePoints',c.muestras_salida);
y=evalfis(fis,x,options);
writematrix([x y],fullfile(root,['paridad_matlab_' version '.csv']));
coveragePath=fullfile(root,'entradas_cobertura.json');
if isfile(coveragePath)
    coverage=jsondecode(fileread(coveragePath));
    coverageOutput=evalfis(fis,coverage,options);
    writematrix([coverage coverageOutput],fullfile(root,['cobertura_matlab_' version '.csv']));
end
save(fullfile(root,['diseno_' version '.mat']),'fis','x','y');
fprintf('FIS %s exportado; %d reglas y %d entradas de paridad.\n',version,numel(fis.Rules),size(x,1));
end
