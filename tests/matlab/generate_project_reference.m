% Genera tests/data/matlab_project_reference.json ejecutando las funciones
% de MATLAB (con las correcciones de use_corrections.m y el píxel real) sobre una COPIA temporal de ../Project_Dummy.
% El proyecto original no se modifica.
%
% Uso (desde 02-Python, en WSL):
%   "/mnt/c/Program Files/MATLAB/R2024b/bin/matlab.exe" -batch "run('tests/matlab/generate_project_reference.m')"
function generate_project_reference()
warning off
here    = fileparts(mfilename('fullpath'));
repo    = fileparts(fileparts(here));
root    = fileparts(repo);
addpath(fullfile(root,'01-Matlab','FUNCTIONS'), genpath(fullfile(root,'01-Matlab','FUNCTIONS','TopoToolbox')))
use_corrections(fullfile(root,'01-Matlab'))

project = fullfile(tempname,'project');
copyfile(fullfile(root,'Project_Dummy'), project)
S       = load(fullfile(project,'Project.mat'));
U       = S.UserData;

app = struct();
app.ProjectPath  = project;
app.DataBasePath = fullfile(root,'datos','DATABASE');
app.NameRegion   = U.NameRegion;
app.BasinArea    = double(U.BasinArea);
app.ForestArea   = double(U.ForestArea);
app.Area_AgriPrac.Value = 579;
out = struct();
readZ = @(p) double(getfield(GRIDobj(p),'Z'));

% Portafolios guardados por la app original (con el píxel estirado)
out.saved_portfolio_ap = readZ(fullfile(project,'03-Porfolio','Portfolio_AgriPrac.tif'));
out.saved_portfolio_cr = readZ(fullfile(project,'03-Porfolio','Portfolio_CR.tif'));
% Corrección del píxel en la COPIA: ClipInfo guardó las capas como "postings";
% se reescriben como celdas sobre los mismos límites (el recorte real)
files = dir(fullfile(project,'02-Biophysic','*.tif'));
for k = 1:numel(files)
    file  = fullfile(files(k).folder, files(k).name);
    [Z,R] = readgeoraster(file);
    assert(isa(R,'map.rasterref.GeographicPostingsReference'), 'La capa ya no es de postings')
    cells = georefcells(R.LatitudeLimits, R.LongitudeLimits, size(Z), 'ColumnsStartFrom','north');
    geotiffwrite(file, Z, cells)
end
% Área de la cuenca con el área real de cada píxel (aprobado el 2026-12-09)
L = GRIDobj(fullfile(project,'02-Biophysic','LULC.tif'));  A = RealPixelArea(L);
app.BasinArea = sum(A(~isnan(L.Z)));
out.basin_area = app.BasinArea;
PorAP = fullfile(project,'03-Porfolio','Portfolio_AgriPrac.tif');
PorCR = fullfile(project,'03-Porfolio','Portfolio_CR.tif');
areas = [100 1500 100000];
for k = 1:numel(areas)
    Porfolio_AgriPrac(app, areas(k));
    out.portfolio_ap{k} = struct('area',areas(k),'Z',readZ(PorAP));
    [Check,Total,PA] = Porfolio_CR(app, areas(k), PorCR);
    out.portfolio_cr{k} = struct('area',areas(k),'Z',readZ(PorCR),'Check',Check,'Total',Total,'PixelArea',PA);
end
Porfolio_AgriPrac(app, 579);
Porfolio_CR(app, 249, PorCR);

% Parámetros ("Global Database")
v = struct();
v.cn_without      = CN_Without_AgriPrac(app);
v.cn_agricultural = CN_With_AgriPrac(app, PorAP);
v.cn_conservation = CN_With_CR(app, PorCR);
v.bulk_density    = BD_Without_AgriPrac(app);
v.co2e_baseline   = CO2e_Without_AgriPrac(app);
v.co2e_practices  = CO2e_With_AgriPrac(app);
v.field_capacity  = CC_Avg(app);
v.wilting_point   = PWP_Avg(app);
v.max_storage     = Smax_Avg(app);
v.conductivity    = Ks_Avg(app);

T    = readmatrix(fullfile(project,'02-Biophysic','P.csv'));
Date = datetime(T(:,1),T(:,2),T(:,3));  P = T(:,4);
T    = readmatrix(fullfile(project,'02-Biophysic','ETP.csv'));  ET = T(:,4);
T    = readmatrix(fullfile(project,'02-Biophysic','CS.csv'));   CS = T(:,4);
annual = @(x) mean(sum(x.*(year(Date)==unique(year(Date))')));
v.annual_rain   = annual(P);
v.runoff_volume = annual((Method_A1(P, v.cn_without)/1000)*app.BasinArea);
v.et_without    = ETP_Zhang(v.annual_rain, app.ForestArea/app.BasinArea);
AA = min(120*1E4, app.ForestArea);
v.et_with       = ETP_Zhang(v.annual_rain, (app.ForestArea - AA)/app.BasinArea);
% Serie de dosel recalculada como Processing_TS_CS
G = GRIDobj(fullfile(project,'02-Biophysic','CS.tif'));  G.Z(G.Z == 0) = NaN;
v.canopy = P.*(AreaMean(G.Z, RealPixelArea(G))/100);     % promedio ponderado por área
CS = v.canopy;
out.values = v;

% Indicadores (código de los botones de App_1_VWBA_Tools)
r = struct();
r.ap1 = annual((Method_A1(P,v.cn_without)/1000)*app.BasinArea) - annual((Method_A1(P,v.cn_agricultural)/1000)*app.BasinArea);
RootArea = 579*1E4;
r.ap2 = Method_A14(v.co2e_practices*1000, v.co2e_baseline*1000, (RootArea*0.15)*v.bulk_density, 3, 0.15, RootArea, 2);
r.cr_runoff = ((annual(Method_A1(P,v.cn_without)) - annual(Method_A1(P,v.cn_conservation)))/1000)*app.BasinArea;
QH = Method_A1(P - CS, v.cn_without);  QF = Method_A1(P - CS, v.cn_conservation);
[RH,SwH] = Method_A15(P, ET, CS, QH, v.max_storage, v.field_capacity, v.wilting_point, v.conductivity);
[RF,SwF] = Method_A15(P, ET, CS, QF, v.max_storage, v.field_capacity, v.wilting_point, v.conductivity);
[DateSPI, SPI, Class] = Index_SPI(Date, P, 'Index','SPI','SizeStep',1);
[r.cr_recharge, r.cr_soil_water] = Plot_TS_SWY(project, DateSPI, SPI, Class, Date, P, SwH, SwF, RH, RF, app.BasinArea, v.wilting_point, false);
close all
out.results = r;
out.spi = SPI;

fid = fopen(fullfile(repo,'tests','data','matlab_project_reference.json'),'w','n','UTF-8');
fwrite(fid, jsonencode(out), 'char'); fclose(fid);
rmdir(fileparts(project),'s')
disp('REFERENCIA GENERADA')
end
