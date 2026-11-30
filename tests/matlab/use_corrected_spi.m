% La app corrige un error de Index_SPI.m: la suma mensual toma el año del
% registro i (y(i)) en lugar del año i. Esta función crea una copia temporal con
% SOLO esa línea corregida y la antepone en la ruta, para que las referencias de
% MATLAB usen la corrección. El archivo original de 01-Matlab no se modifica.
function use_corrected_spi(matlab_folder)
code  = fileread(fullfile(matlab_folder,'FUNCTIONS','Index_SPI.m'));
wrong = '(y == y(i))';
assert(count(code, wrong) == 1, 'Index_SPI.m cambió: revisar la corrección')
folder = tempname; mkdir(folder)
fid = fopen(fullfile(folder,'Index_SPI.m'),'w');
fwrite(fid, strrep(code, wrong, '(y == y(1) + i - 1)'), 'char'); fclose(fid);
addpath(folder, '-begin')
rehash
assert(startsWith(which('Index_SPI'), folder), 'No se está usando la copia corregida')
end
