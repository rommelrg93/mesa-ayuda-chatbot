-- Ejecutar una vez en Supabase: SQL Editor > New query > Run

create table public.solicitudes (
  id_solicitud        text primary key check (id_solicitud ~ '^ST-[0-9A-F]{8}$'),
  nombre              text not null check (char_length(nombre) between 3 and 80),
  correo_electronico  text not null check (correo_electronico ~ '^[^@\s]+@[^@\s]+\.[A-Za-z]{2,}$'),
  tipo_consulta       text not null check (tipo_consulta in
                        ('Falla de equipo','Red o internet','Instalación de software','Reserva de laboratorio','Otro')),
  laboratorio         text not null check (char_length(laboratorio) between 1 and 60),
  descripcion         text not null check (char_length(descripcion) between 10 and 500),
  consentimiento      boolean not null check (consentimiento),
  origen              text not null,
  estado              text not null default 'Pendiente'
                        check (estado in ('Pendiente','En proceso','Resuelta','Cancelada')),
  fecha_registro      timestamptz not null default now()
);

create table public.log_ruteo (
  id                bigint generated always as identity primary key,
  fecha             timestamptz not null default now(),
  sesion            text not null,
  intencion         text not null,
  motor             text not null,
  condicion         text not null,
  operacion         text not null,
  resultado         text not null,
  accion_posterior  text not null
);

-- Seguridad: RLS activado y sin políticas, por lo que la clave pública no puede leer ni escribir.
alter table public.solicitudes enable row level security;
alter table public.log_ruteo   enable row level security;
revoke all on public.solicitudes, public.log_ruteo from anon, authenticated, service_role;

-- El servidor del chatbot (clave secreta) solo puede insertar y leer; no modifica ni borra.
grant select, insert on public.solicitudes, public.log_ruteo to service_role;
