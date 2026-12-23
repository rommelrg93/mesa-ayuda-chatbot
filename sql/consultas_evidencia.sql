-- Consultas para capturar evidencias

-- 1. Solicitudes guardadas
select * from public.solicitudes order by fecha_registro desc;

-- 2. Rutas ejecutadas
select fecha, sesion, intencion, motor, condicion, operacion, resultado, accion_posterior
from public.log_ruteo order by id desc;

-- 3. Cantidad de decisiones por intención y operación
select intencion, operacion, count(*) from public.log_ruteo group by 1, 2 order by 1, 2;

-- 4. Seguridad: RLS debe aparecer en true en ambas tablas
select relname, relrowsecurity from pg_class where relname in ('solicitudes', 'log_ruteo');

-- 5. Seguridad: solo service_role debe aparecer entre los roles de la API, con INSERT y SELECT
select table_name, grantee, privilege_type from information_schema.role_table_grants
where table_name in ('solicitudes', 'log_ruteo') and grantee in ('anon', 'authenticated', 'service_role');
