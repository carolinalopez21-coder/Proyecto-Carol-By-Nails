select tabla, accion, count(*) as total
from auditoria
group by tabla, accion
order by tabla, accion;

select 'productos' as tabla, count(*) as registros from productos
union all
select 'servicios' as tabla, count(*) as registros from servicios
union all
select 'citas' as tabla, count(*) as registros from citas
union all
select 'perfiles' as tabla, count(*) as registros from perfiles
union all
select 'auditoria' as tabla, count(*) as registros from auditoria;