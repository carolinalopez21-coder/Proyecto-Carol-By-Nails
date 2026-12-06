create table auditoria (
    id serial primary key,
    tabla varchar(50),
    accion varchar(15),
    id_registro int,
    fecha timestamp default now()
);

create or replace function guardar_auditoria()
returns trigger as $$
begin
    if tg_op = 'INSERT' then
        insert into auditoria (tabla, accion, id_registro)
        values (tg_table_name, 'INSERT', new.id);
        return new;
    elsif tg_op = 'UPDATE' then
        insert into auditoria (tabla, accion, id_registro)
        values (tg_table_name, 'UPDATE', new.id);
        return new;
    elsif tg_op = 'DELETE' then
        insert into auditoria (tabla, accion, id_registro)
        values (tg_table_name, 'DELETE', old.id);
        return old;
    end if;
    return null;
end;
$$ language plpgsql;

create trigger trg_productos
after insert or update or delete on productos
for each row execute function guardar_auditoria();

create trigger trg_servicios
after insert or update or delete on servicios
for each row execute function guardar_auditoria();

create trigger trg_citas
after insert or update or delete on citas
for each row execute function guardar_auditoria();