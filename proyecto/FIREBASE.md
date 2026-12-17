# Correlativo compartido (Firebase)

La app asigna el N° de informe (`BCH-<año>-<n>`) desde un contador común a todos los teléfonos.
Mientras `FIREBASE` sea `null` en `app/src.html`, cada teléfono lleva su propio correlativo.

## Cómo funciona
- Documento Firestore `correlativos/<año>` = `{ n: último número entregado, libres: [números liberados] }`.
- Nuevo informe: toma el menor número de `libres`; si no hay, `n + 1`. Se lee el contador y se escribe con precondición `updateTime` (como las transacciones del SDK web; `beginTransaction` por REST lo rechaza Firestore con reglas). Si dos teléfonos piden a la vez, uno reintenta.
- Inicio 2026: 56 (`INICIO_NUM` en `app/src.html`). El documento del año se crea solo con el primer informe.
- Sin señal: el informe queda "Provisorio" y recibe su número al abrir la app con señal, al volver la señal o al enviar. No se puede enviar el paquete sin número.
- Borrar un informe no enviado libera su número (si es el último, baja `n`; si no, va a `libres`). Si no hay señal, queda en cola (`bch_liberar`).
- Un informe enviado (.zip descargado o compartido) ya no se puede borrar.
- Se usa la API REST de Firestore, sin librerías ni CDN.

## Estado
Configurado el 16-12-2026: proyecto `bombaschile-terreno` (cuenta de Bombas Chile), Firestore en `southamerica-west1`, clave restringida a `https://bombaschilespa.github.io/*` y a Cloud Firestore API.

## Usuarios (acceso a la app y al generador)
Cada persona entra con su correo y contraseña (Firebase Authentication, API REST, código en `app/acceso.js`, lo insertan `app/build.py` e `informe/web/build.py`).
- El ingreso se recuerda en el dispositivo (`localStorage` `bch_sesion`, compartido entre la app y el generador): se pide una vez. Sin señal se entra con la sesión guardada.
- Con señal se renueva el token; si el usuario fue **desactivado o borrado**, la sesión se cierra en ese dispositivo.
- Crear usuario: consola de Firebase → Authentication → Users → Add user (correo + contraseña inicial). Desactivar: menú ⋮ del usuario → Disable account.
- "¿Olvidaste tu contraseña?" envía el correo estándar de Firebase para crear una nueva.
- Configuración necesaria: Authentication → Sign-in method → **Email/Password** activado; en la clave del navegador (Google Cloud → Credenciales) permitir además **Identity Toolkit API** y **Token Service API**.
- **Perfiles** (17-12-2026): Firestore `usuarios/<correo en minúsculas>` = `{rol, nombre}`. `tecnico` → app de terreno; `ingeniero` → app + generador (su `nombre` se propone como ingeniero a cargo); `admin` → todo + página de administración (`admin/`, publicada en `docs/admin/`: asignar perfiles y corregir el correlativo). Sin perfil no se entra. La cuenta (correo + contraseña) se sigue creando en la consola; el perfil se asigna en la página de administración. El primer admin se crea a mano en la consola (Firestore → colección `usuarios` → documento con el correo → campos `rol` = `admin`, `nombre`).
- **Reglas de Firestore vigentes: `proyecto/firestore.rules`** (se pegan en la consola). Probadas con el emulador (20 casos: sin perfil no lee el contador, técnico solo ±1, admin corrige libremente, solo admin lista/edita perfiles, admin no se quita su propio perfil).

## Puesta en marcha (una vez, con la cuenta de Bombas Chile)
1. console.firebase.google.com → Crear proyecto (plan Spark, gratis). Sin Google Analytics.
2. Compilación → Firestore Database → Crear base de datos → modo producción → región `southamerica-west1` (Santiago).
3. Pestaña Reglas → pegar y publicar:
```
rules_version = '2';
service cloud.firestore {
  match /databases/{db}/documents {
    match /correlativos/{anio} {
      allow read: if true;
      allow create, update: if request.resource.data.keys().hasOnly(['n', 'libres'])
        && request.resource.data.n is int && request.resource.data.libres is list
        && (resource == null || (request.resource.data.n >= resource.data.n - 1
                                 && request.resource.data.n <= resource.data.n + 1));
    }
    match /{document=**} { allow read, write: if false; }
  }
}
```
4. Configuración del proyecto → Tus apps → Web (`</>`) → registrar. Copiar `apiKey` y `projectId`.
5. En `app/src.html`: `const FIREBASE = {apiKey:"...", projectId:"..."};` y luego `python3 app/build.py`.
6. Google Cloud Console → APIs y servicios → Credenciales → la clave del navegador → Restricciones de aplicación: sitios web, solo el dominio de GitHub Pages de la app. Restricciones de API: solo "Cloud Firestore API".

La `apiKey` de Firebase web es pública por diseño (va en el código); la protección son las reglas y la restricción de dominio.
