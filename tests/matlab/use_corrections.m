% La app corrige algunos errores de las funciones de MATLAB (docs/estado.md).
% Esta función crea copias temporales con SOLO esas líneas corregidas y las
% antepone en la ruta, para que las referencias usen las correcciones.
% Los archivos originales de 01-Matlab no se modifican.
function use_corrections(matlab_folder)
folder = tempname; mkdir(folder)
% SPI: la suma mensual toma el año del bloque i, no el del registro i
patch('Index_SPI', {'(y == y(i))', '(y == y(1) + i - 1)', 1})
% Indicadores estacionales: promedio anual según los años de la serie
patch('Plot_TS_SWY', {'''omitnan'')/10;', '''omitnan'')/numel(unique(year(Date)));', 2})
% Portafolio de conservación: recalcular los píxeles en la tercera etapa y
% limitar el área a la de la cuenca con unidades correctas
third = 'Def         = find((LULC.Z == 7)&(Porfolio.Z==0));';
% Conservación: solo bosque actual que se pierde en BaU (no el que aparece en BaU)
forest = {'(LULC.Z == 2)~=(LULC_BaU.Z == 2)', '(LULC.Z == 2)&(LULC_BaU.Z ~= 2)', 1};
patch('Porfolio_CR', {third, [third, newline, 'np = floor(Ap./PixelArea);'], 1}, ...
      {'TotalArea = floor(app.BasinArea*1E4);', 'TotalArea = floor(app.BasinArea/PixelArea);', 1}, forest)
patch('Porfolio_CR_V2', forest)
addpath(folder, '-begin')
rehash
for name = {'Index_SPI','Plot_TS_SWY','Porfolio_CR','Porfolio_CR_V2'}
    assert(startsWith(which(name{1}), folder), ['No se usa la copia corregida de ', name{1}])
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
