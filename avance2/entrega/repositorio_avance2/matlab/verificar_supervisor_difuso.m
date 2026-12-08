function verificar_supervisor_difuso(project)
root=fullfile(project,'avance2','diseno');
fis=readfis(fullfile(root,'kairo_difuso_v2.fis'));
x=jsondecode(fileread(fullfile(root,'secuencia_supervisor.json')));
y=evalfis(fis,x(:,2:4),evalfisOptions('NumSamplePoints',1001));
history=[];until=NaN;started=NaN;direction=1;modes=zeros(size(x,1),1);
for i=1:size(x,1)
    t=x(i,1);angle=x(i,2);front=x(i,3);side=x(i,4);w=y(i,1);v=y(i,2);
    history=[history;t angle front side w]; %#ok<AGROW>
    history=history(t-history(:,1)<=8,:);
    if ~isnan(until)
        if t>=until || (t-started>=3 && front>.6 && abs(angle)<25)
            until=NaN;history=[];
        else
            modes(i)=2;
            if front<.30, v=.004;w=direction*1.25;
            else
                if front<.45,v=.035;else,v=.07;end
                w=max(-.9,min(.9,2*(side-direction*.4)));
            end
            y(i,:)=[w v];continue;
        end
    end
    if ~isempty(history) && t-history(1,1)>=6
        turns=history(abs(history(:,5))>.25,5);
        switches=sum(turns(2:end).*turns(1:end-1)<0);
        stationary=(max(history(:,2))-min(history(:,2))<12 && std(history(:,3),1)<.04 && std(history(:,4),1)<.08);
        if front<.6 && (switches>=4 || (stationary && (abs(angle)>25 || front<.28)))
            if side>=-.05,direction=1;else,direction=-1;end
            started=t;until=t+20;modes(i)=1;v=.004;w=direction*1.25;
        end
    end
    y(i,:)=[w v];
end
writematrix([x y modes],fullfile(root,'paridad_supervisor_matlab.csv'));
fprintf('Supervisor: %d pasos verificados en referencia MATLAB.\n',size(x,1));
end
