# Configurar un acceso separado para el profesor

La API admite una cuenta principal (`LOGIN_EMAIL` y `LOGIN_PASSWORD`) y,
opcionalmente, una cuenta del profesor (`TEACHER_EMAIL` y
`TEACHER_PASSWORD`). Ambas pueden iniciar sesión y usar las rutas protegidas.

En Render, abre el servicio **FastApi**, entra en **Environment**, y agrega:

- `TEACHER_EMAIL`: un correo distinto al de la cuenta principal.
- `TEACHER_PASSWORD`: una contraseña nueva y exclusiva para la cuenta del
  profesor.

Guarda los cambios y espera a que Render termine el redeploy. No pongas los
valores en el código, en GitHub ni en capturas. Entrega al profesor únicamente
el acceso secundario por un canal privado. Para revocarlo, elimina ambas
variables de entorno y vuelve a desplegar.
