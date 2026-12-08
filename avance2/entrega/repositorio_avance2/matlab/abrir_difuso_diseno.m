function abrir_difuso_diseno(project,version)
if nargin<2,version='v2';end
fis=readfis(fullfile(project,'avance2','diseno',['kairo_difuso_' version '.fis']));
fuzzyLogicDesigner(fis);
end
