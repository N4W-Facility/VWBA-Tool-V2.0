% Genera tests/data/matlab_reference.json ejecutando las funciones ORIGINALES
% (con las correcciones de use_corrections.m) de ../01-Matlab con datos sintéticos. No usa la base de datos real y solo
% escribe en una carpeta temporal y en el JSON de referencia.
%
% Uso (desde 02-Python, en WSL):
%   "/mnt/c/Program Files/MATLAB/R2024b/bin/matlab.exe" -batch "run('tests/matlab/generate_reference.m')"
function generate_reference()
warning off
here    = fileparts(mfilename('fullpath'));
repo    = fileparts(fileparts(here));
matlab  = fullfile(fileparts(repo),'01-Matlab');
addpath(fullfile(matlab,'FUNCTIONS'), genpath(fullfile(matlab,'FUNCTIONS','TopoToolbox')), fullfile(matlab,'FILES'))
use_corrections(matlab)

work    = tempname;
project = fullfile(work,'project');
db      = fullfile(work,'db');
mkdir(fullfile(project,'01-Basins')); mkdir(fullfile(project,'02-Biophysic'));
mkdir(fullfile(project,'03-Porfolio')); mkdir(fullfile(project,'04-Report'));
mkdir(fullfile(db,'P'));
out = struct();
rng(7,'twister')

%% Series diarias sintéticas
Date  = (datetime(2001,1,1):datetime(2012,12,31))';
n     = numel(Date);
Season = 1 + 0.7*sin(2*pi*month(Date)/12);
P     = round((rand(n,1) < 0.45).*(-9*log(rand(n,1))).*Season, 3);
ET    = round(1.2 + 2*rand(n,1), 3);
CS    = round(0.15*P, 3);
out.series = struct('date',{cellstr(datestr(Date,'yyyy-mm-dd'))},'P',P,'ET',ET,'CS',CS);

%% Métodos
Pm = [0; 0.5; 5; 12.7; 40; 150];
CN = [30 55 78.4 92 100];
out.a1  = struct('P',Pm,'CN',CN,'Q',Method_A1(Pm,CN));
[WV,CV] = Method_A2(1250, 90, 0.35);
out.a2  = struct('WV',WV,'CV',CV);
out.a13 = Method_A13(52340, 30, 80, 2, 5);
out.a14 = Method_A14(9.1e6, 8.4e6, 2.3e8, 3, 0.15, 1.2e6, 4);
f       = [0 0.25 0.6 1];
out.zhang = struct('P',1830,'f',f,'ET',ETP_Zhang(1830,f));

QH = Method_A1(P - CS, 78.3);     % escorrentía del balance desde P - CS (corrección de A-15)
QF = Method_A1(P - CS, 66.1);
soil = {struct('Smax',150,'FC',100,'PWP',50,'Ks',20), struct('Smax',60,'FC',45,'PWP',10,'Ks',300)};
for k = 1:numel(soil)
    s = soil{k};
    [R,Sw,AET] = Method_A15(P, ET, CS, QH, s.Smax, s.FC, s.PWP, s.Ks);
    out.a15{k} = struct('soil',s,'CN',78.3,'R',R,'Sw',Sw,'AET',AET);
end

%% SPI
for step = [1 3]
    [DateSPI, SPI, Class] = Index_SPI(Date, P, 'Index','SPI','SizeStep',step);
    out.(sprintf('spi%d',step)) = struct('date',{cellstr(datestr(DateSPI,'yyyy-mm-dd'))},'SPI',SPI,'class',Class);
end
% RMSE de cada distribución por mes. Dos juegos de datos: la serie mensual
% real y uno casi constante (el primer año repetido, como lo armaba el
% Index_SPI original), que exige más a los ajustes.
names = {'Nakagami','GeneralizedExtremeValue','Normal','Lognormal','Gamma','ExtremeValue', ...
         'Weibull','Exponential','tLocationScale','GeneralizedPareto','Logistic','LogLogistic'};
[yy,mm] = ymd(Date);
for c = {'real','repeated'}
    Dn = zeros(144,1); k = 1;
    for i = 1:12
        if strcmp(c{1},'real'), yr = 2000 + i; else, yr = yy(i); end
        for j = 1:12
            Dn(k) = sum(P(yy==yr & mm==j)); k = k + 1;
        end
    end
    rng(1,"twister"); Dn = Dn + rand(size(Dn))*0.2;
    RMSE = zeros(12,12); Par = cell(12,12);
    for is = 1:12
        X = Dn(is:12:end);
        [Fe,xv] = ecdf(X);
        for io = 1:12
            pd = fitdist(X,names{io});
            RMSE(is,io) = sqrt(mean((Fe - cdf(pd,xv)).^2));
            Par{is,io} = pd.ParameterValues;
        end
    end
    out.(['spi_fits_',c{1}]) = struct('names',{names},'monthly',Dn,'RMSE',RMSE,'params',{Par});
end

%% Indicadores de recarga y agua en el suelo
BasinArea = 8.5e7;
[RH,SwH] = Method_A15(P, ET, CS, QH, 150, 100, 50, 20);
[RF,SwF] = Method_A15(P, ET, CS, QF, 150, 100, 50, 20);
[DateSPI, SPI, Class] = Index_SPI(Date, P, 'Index','SPI','SizeStep',1);
[VR,VS] = Plot_TS_SWY(project, DateSPI, SPI, Class, Date, P, SwH, SwF, RH, RF, BasinArea, 50, true);
csv = readlines(fullfile(project,'02-Biophysic','TS_SWY.csv'));
out.swy = struct('CNH',78.3,'CNF',66.1,'BasinArea',BasinArea,'VWB_R',VR,'VWB_Sw',VS,'csv_head',{cellstr(csv(1:40))});
close all

%% Capas sintéticas del proyecto
rows = 30; cols = 40; cs = 0.0027777778;
R = georefcells([5-rows*cs 5],[-75 -75+cols*cs],[rows cols],'ColumnsStartFrom','north');
outside = false(rows,cols); outside(:,1:2) = true;
pick = @(v) v(randi(numel(v),rows,cols));
L.LULC     = single(pick([1 2 3 4 4 4 5 6 7 8]));
L.LULC_BaU = L.LULC; change = rand(rows,cols) < 0.35;
tmp        = single(pick([2 3 4 6 7 8])); L.LULC_BaU(change) = tmp(change);
L.SG       = single(pick(1:4));
L.P        = single(round(1500 + 400*rand(rows,cols), -1));   % redondeo: fuerza empates
L.ETP      = single(round(900 + 200*rand(rows,cols), -1));
Table      = readmatrix(fullfile(matlab,'..','datos','DATABASE','CN.csv'));
copyfile(fullfile(matlab,'..','datos','DATABASE','CN.csv'), db)
Table      = Table(:,3:end);
L.CN       = L.SG;
for i = 0:8
    for j = 1:4
        L.CN((L.LULC_BaU == i)&(L.SG == j)) = Table(i+1,j);
    end
end
L.BD         = single(randi([850 1700],rows,cols));
L.SOC        = single(5 + 1200*rand(rows,cols));
L.CC         = single(randi([0 45],rows,cols));
L.PMP        = single(randi([0 25],rows,cols));
L.Smax       = single(randi([0 60],rows,cols));
L.Soil_Depth = single(randi([50 900],rows,cols));
L.Ks         = single(randi([0 120],rows,cols));
L.Countries  = single(pick([47 47 47 62 12]));
f = fieldnames(L);
for i = 1:numel(f)
    Z = L.(f{i}); Z(outside) = NaN; L.(f{i}) = Z;
    geotiffwrite(fullfile(project,'02-Biophysic',[f{i},'.tif']), Z, R)
end
x0 = -75 + 2*cs; x1 = -75 + cols*cs; y0 = 5 - rows*cs; y1 = 5;
shp = struct('Geometry','Polygon','X',[x0 x0 x1 x1 x0 NaN],'Y',[y0 y1 y1 y0 y0 NaN],'ID',1);
shapewrite(shp, fullfile(project,'01-Basins','Basin.shp'))
G = GRIDobj(fullfile(project,'02-Biophysic','LULC.tif'));
app = struct();
app.ProjectPath  = project;
app.DataBasePath = db;
app.NameRegion   = 'XX';
% Área real de cada píxel (use_corrections.m, aprobado el 2026-12-09)
A                = RealPixelArea(G);
app.BasinArea    = sum(A(~outside));
app.Area_AgriPrac.Value = 0;
out.layers = L;
out.grid   = struct('cellsize',G.cellsize,'BasinArea',app.BasinArea,'row_areas',A(:,1));

%% Portafolios
readZ = @(p) double(getfield(GRIDobj(p),'Z'));
areas = [0 5 300 100000];
for k = 1:numel(areas)
    Porfolio_AgriPrac(app, areas(k));
    out.portfolio_ap{k} = struct('area',areas(k),'Z',readZ(fullfile(project,'03-Porfolio','Portfolio_AgriPrac.tif')));
end
areas = [5 400 1500 2500 3500 4500 6000 8000 100000];
for k = 1:numel(areas)
    path = fullfile(project,'03-Porfolio','Portfolio_CR.tif');
    [Check,Total,PA] = Porfolio_CR(app, areas(k), path);
    out.portfolio_cr{k} = struct('area',areas(k),'Check',Check,'Total',Total,'PixelArea',PA,'Z',readZ(path));
    path = fullfile(project,'03-Porfolio','Portfolio_Metrics.tif');
    [Check,Final] = Porfolio_CR_V2(app, areas(k), path);
    out.portfolio_v2{k} = struct('area',areas(k),'Check',Check,'Final',Final,'Z',readZ(path));
end

%% Parámetros desde las capas
Porfolio_AgriPrac(app, 1500);
Porfolio_CR(app, 2500, fullfile(project,'03-Porfolio','Portfolio_CR.tif'));
writetable(table(year(Date),month(Date),day(Date),P,'VariableNames',{'Year','Month','day','P'}), ...
           fullfile(project,'02-Biophysic','P.csv'))
PorAP = fullfile(project,'03-Porfolio','Portfolio_AgriPrac.tif');
PorCR = fullfile(project,'03-Porfolio','Portfolio_CR.tif');
out.params = struct( ...
    'portfolio_ap', readZ(PorAP), 'portfolio_cr', readZ(PorCR), ...
    'CN_without', CN_Without_AgriPrac(app), ...
    'CN_agri',    CN_With_AgriPrac(app, PorAP), ...
    'CN_cr',      CN_With_CR(app, PorCR), ...
    'BD',         BD_Without_AgriPrac(app), ...
    'CO2e_b',     CO2e_Without_AgriPrac(app), ...
    'CO2e_p',     CO2e_With_AgriPrac(app), ...
    'CC',         CC_Avg(app), ...
    'PWP',        PWP_Avg(app), ...
    'Smax',       Smax_Avg(app), ...
    'Ks',         Ks_Avg(app));

%% Serie promedio de la cuenca desde una malla
Lon = -75.2:0.05:-74.7; Lat = (4.7:0.05:5.2); nd = 6;
Data = rand(numel(Lat),numel(Lon),nd)*20; Data(3,4,2) = NaN;
S.Lon = Lon; S.Lat = Lat; S.Date = Date(1:nd); S.Data = Data;
save(fullfile(db,'P','P.mat'),'-struct','S','-v7.3')
BasinShp = shaperead(fullfile(project,'01-Basins','Basin.shp'));
Processing_TS_P(project, db);
T = readmatrix(fullfile(project,'02-Biophysic','P.csv'));
out.grid_series = struct('lon',Lon,'lat',flip(Lat),'data',permute(Data,[3 1 2]),'bbox',BasinShp.BoundingBox,'P',T(:,4));

%% Ríos dentro de la cuenca
square = struct('BoundingBox',[0 0; 10 10],'X',[0 0 10 10 0 NaN],'Y',[0 10 10 0 0 NaN]);
seg = @(x,y) struct('BoundingBox',[min(x) min(y); max(x) max(y)],'X',[x NaN],'Y',[y NaN]);
rivers = [seg([1 2 3],[1 2 3]); seg([8 11 12],[8 11 12]); seg([5 6 12 13],[5 5 5 5]); seg([20 21],[20 21])];
kept = filterLinesByPolygonCoverage(rivers, square, 51);
out.rivers = struct('first_x', arrayfun(@(r) r.X(1), kept));

%% Reporte
copyfile(fullfile(matlab,'..','datos','DATABASE','FactorCO2Eq.csv'), db)
V = struct();
V.ProjectPath = project; V.DataBasePath = db;
V.UserData = struct('ProjectName','Cuenca de prueba','Description','Descripcion de prueba');
V.Area_AgriPrac.Value = 320.5; V.Area_CR.Value = 910.25; V.BasinArea = app.BasinArea;
values = round((1:20)'*1234.567, 3);
ids = {'AP1','AP2','AP3','WCN1','WCN2','WCN3','WCN4','WCN5','GGI1','GGI2','GGI3','GGI4','GGI5','GGI7','GGI6','CR','CR_R','CR_Sw','WASH2','WASH'};
for i = 1:20, V.(['Index_',ids{i}]).Value = values(i); end
V.LengthRivers = 412.7; V.LakesArea = 3.5e6; V.People = 18234;
V.AreaBio = [1.2e6; 3.4e6; 5.6e6; 7.8e6; 9.1e6; 0];
V.PercentageArea_Con.Value = 40;
calc = true(20,1); calc([4 9]) = false; incl = true(20,1); incl(7) = false;
rep = struct();
rep.AppVWBA = V;
rep.Table.Data = table((1:20)',(1:20)',calc,incl,'VariableNames',{'Var1','Var2','Var3','Var4'});
rep.Dota.Value = 150;
rep.TableMetrics.Data = {'Estimated length of rivers benefited (km)',true; 'Estimated area of wetlands benefited (ha)',true; ...
    'Estimated total volumetric water benefit (Cubic Meter per Year)',true; 'Maximum potential number of people benefited downstream (people)',true};
rep.StatusMetric.Value = true; rep.StatusBio.Value = true; rep.StatusCO2.Value = true;
rep.Check_UserTotal.Value = false;
CreateReport(rep)
out.report = struct('values',values,'calculated',calc,'included',incl, ...
    'html', fileread(fullfile(project,'04-Report','Resport_VWBA.html')), ...
    'csv',  fileread(fullfile(project,'Report.csv')));

%% Guardar
fid = fopen(fullfile(repo,'tests','data','matlab_reference.json'),'w','n','UTF-8');
fwrite(fid, jsonencode(out), 'char'); fclose(fid);
rmdir(work,'s')
disp('REFERENCIA GENERADA')
end
