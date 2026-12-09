% La app corrige algunos errores de las funciones de MATLAB (docs/estado.md).
% Esta función crea copias temporales con SOLO esas líneas corregidas y las
% antepone en la ruta, para que las referencias usen las correcciones.
% Los archivos originales de 01-Matlab no se modifican.
function use_corrections(matlab_folder)
folder = tempname; mkdir(folder)
% SPI: la suma mensual toma el año del bloque i, no el del registro i
patch('Index_SPI', {'(y == y(i))', '(y == y(1) + i - 1)', 1})
% Indicadores estacionales: promedio anual según los años de la serie
% Recarga y almacenamiento estacional (aprobado el 2026-12-09): diferencias netas, sin
% poner en cero los días negativos; el agua del suelo es una existencia y se promedia
% en los días secos en vez de sumarse día a día
store_old = 'VWB_Sw      = sum(SwR(SPInew < 0),''omitnan'')/10;';
store_new = ['Dry = SPInew < 0; dSw = (SwF_T(Dry) - SwH_T(Dry))*ConFac*BasinArea; ', ...
             'if ~any(isfinite(dSw)), dSw = 0; end; ', ...
             'VWB_Sw = mean(dSw,''omitnan'') + sum(R(Dry),''omitnan'')/numel(unique(year(Date)));'];
patch('Plot_TS_SWY', {'R(R<0) = 0;', '', 1}, {'SwR(SwR<0)  = 0;', '', 1}, {store_old, store_new, 1}, ...
      {'''omitnan'')/10;', '''omitnan'')/numel(unique(year(Date)));', 1})
% Portafolio de conservación: recalcular los píxeles en la tercera etapa y
% limitar el área a la de la cuenca con unidades correctas
third = 'Def         = find((LULC.Z == 7)&(Porfolio.Z==0));';
% Conservación: solo bosque actual que se pierde en BaU (no el que aparece en BaU)
forest = {'(LULC.Z == 2)~=(LULC_BaU.Z == 2)', '(LULC.Z == 2)&(LULC_BaU.Z ~= 2)', 1};
% Portafolios con el área real de cada píxel: se toman los píxeles cuya área acumulada cabe
pa_cr = {'PixelArea   = (LULC.cellsize*110567)^2;', ['PixelArea   = (LULC.cellsize*110567)^2; ', ...
         'PA = RealPixelArea(LULC); fit = @(D, Ap) sum(cumsum(PA(D(:,1))) <= Ap*(1 + 1e-12));'], 1};
patch('Porfolio_CR', {third, [third, newline, 'np = floor(Ap./PixelArea);'], 1}, ...
      {'TotalArea = floor(app.BasinArea*1E4);', 'TotalArea = floor(app.BasinArea/PixelArea);', 1}, forest, ...
      pa_cr, {'if numel(Prio) > np', ['np = fit(DataP, Ap);', newline, 'if numel(Prio) > np'], 5}, ...
      {'(numel(Prio)*PixelArea)', 'sum(PA(DataP(:,1)))', 5})
patch('Porfolio_AgriPrac', {'PixelArea   = (Basin.cellsize*110567)^2;', ...
      'PixelArea   = (Basin.cellsize*110567)^2; PA = RealPixelArea(Basin);', 1}, ...
      {'np = floor((Ap*1E4)./PixelArea);', 'np = sum(cumsum(PA(DataP(:,1))) <= Ap*1E4*(1 + 1e-12));', 1})
patch('Porfolio_CR_V2', forest)
% CN con prácticas (aprobado el 2026-12-09): un píxel sin escorrentía con la lluvia de
% diseño conserva su CN; una escorrentía reducida menor que la tabla toma el menor CN con
% escorrentía (interp1 los dejaba en NaN y salían del promedio)
cn_old = 'CN.Z(Porfolio.Z == 1) = interp1(Q_T(id),CN_T(id),Q);';
cn_new = ['CNp = CN.Z(Porfolio.Z == 1); Q0 = Method_A1(Pm, CNp); ', ...
          'CNr = interp1(Q_T(id),CN_T(id),Q); CNt = CN_T(id); ', ...
          'CNr(isnan(CNr) & (Q0 > 0) & (Q < Q_T(find(id,1)))) = CNt(1); ', ...
          'CNr(Q0 <= 0) = CNp(Q0 <= 0); CN.Z(Porfolio.Z == 1) = CNr;'];
patch('CN_With_AgriPrac', {cn_old, cn_new, 1}, ...
      {'mean(CN.Z(:),''omitnan'')', 'AreaMean(CN.Z, RealPixelArea(CN))', 1})
% Área real de cada píxel (elipsoide WGS84) en vez de (cellsize*110567)^2, y promedios
% ponderados por área (aprobado el 2026-12-09). RealPixelArea y AreaMean son funciones
% nuevas que se escriben en la carpeta temporal
helper('RealPixelArea', { ...
    'function A = RealPixelArea(G)', ...
    '% Área real (m2) de cada píxel de un GRIDobj en grados, elipsoide WGS84', ...
    '[x, y] = getcoordinates(G); y = double(y(:)); cs = double(G.cellsize);', ...
    'a = 6378137; f = 1/298.257223563; e2 = f*(2 - f); e = sqrt(e2); b2 = (a*(1 - f))^2;', ...
    'q = @(lat) sind(lat)./(1 - e2*sind(lat).^2) + log((1 + e*sind(lat))./(1 - e*sind(lat)))/(2*e);', ...
    'row = b2/2*deg2rad(cs)*abs(q(y + cs/2) - q(y - cs/2));', ...
    'A = repmat(row, 1, numel(x));', 'end'})
helper('AreaMean', { ...
    'function m = AreaMean(Z, A)', ...
    '% Promedio de Z ponderado por el área A de cada píxel, sin los NaN', ...
    'Z = double(Z(:)); A = double(A(:)); ok = ~isnan(Z);', ...
    'm = sum(Z(ok).*A(ok))/sum(A(ok));', 'end'})
patch('CN_Without_AgriPrac', {'= double(mean(CN.Z(:),''omitnan''));', '= AreaMean(CN.Z, RealPixelArea(CN));', 1})
patch('CN_With_CR', {'= double(mean(CN.Z(:),''omitnan''));', '= AreaMean(CN.Z, RealPixelArea(CN));', 1})
patch('Ks_Avg', {'mean(Ks.Z(:),''omitnan'')', 'AreaMean(Ks.Z, RealPixelArea(Ks))', 1})
patch('BD_Without_AgriPrac', {'mean(BD.Z(:),''omitnan'')', 'AreaMean(BD.Z, RealPixelArea(BD))', 1})
patch('CC_Avg', {'PixelArea   = ((SD.cellsize*110567)^2);', 'PixelArea   = RealPixelArea(SD);', 1})
patch('PWP_Avg', {'PixelArea   = ((SD.cellsize*110567)^2);', 'PixelArea   = RealPixelArea(SD);', 1})
patch('Smax_Avg', {'PixelArea   = ((Smax.cellsize*110567)^2);', 'PixelArea   = RealPixelArea(Smax);', 1})
addpath(folder, '-begin')
rehash
for name = {'Index_SPI','Plot_TS_SWY','Porfolio_CR','Porfolio_CR_V2','CN_With_AgriPrac', ...
            'CN_Without_AgriPrac','CN_With_CR','Ks_Avg','BD_Without_AgriPrac','CC_Avg','PWP_Avg', ...
            'Smax_Avg','Porfolio_AgriPrac','RealPixelArea','AreaMean'}
    assert(startsWith(which(name{1}), folder), ['No se usa la copia corregida de ', name{1}])
end

    function helper(name, lines)
        fid = fopen(fullfile(folder,[name,'.m']),'w');
        fwrite(fid, strjoin(lines, newline), 'char'); fclose(fid);
    end

    function patch(name, varargin)
        code = fileread(fullfile(matlab_folder,'FUNCTIONS',[name,'.m']));
        for k = 1:numel(varargin)
            [wrong, right, times] = varargin{k}{:};
            assert(count(code, wrong) == times, [name, '.m cambió: revisar la corrección'])
            code = strrep(code, wrong, right);
        end
        fid = fopen(fullfile(folder,[name,'.m']),'w');
        fwrite(fid, code, 'char'); fclose(fid);
    end
end
