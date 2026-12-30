# Grupo Académico S.A.C. — Academia Instituto

1. **Neon:** crea un proyecto y copia la cadena de conexión (`postgresql://...?sslmode=require`).
2. **GitHub:** sube el contenido de esta carpeta a un repositorio.
3. **Render:** New > Blueprint, elige el repositorio y completa:
   - `DATABASE_URL`: la cadena de Neon
   - `ADMIN_PASSWORD`: una clave larga que tú inventes
   - `WHATSAPP`: número con código de país, sin `+` (ej. 51987654321)

Mensajes recibidos: `/admin/mensajes` (usuario `admin`). La tabla se crea sola.

## Accesos
Variables en Render: DATABASE_URL, ADMIN_EMAIL, ADMIN_PASSWORD, WHATSAPP, SECRET_KEY.
Rutas: /login, /registro, /panel.
