# Línea Quetzal

Simulador 3D de autobuses foráneos en México con una línea ficticia. Se juega en el navegador o en la app Android.

- **Jugar en el navegador:** https://lalupadiariaoficial-debug.github.io/linea-quetzal/
- **Descargar la app:** https://github.com/lalupadiariaoficial-debug/linea-quetzal/releases/latest/download/linea-quetzal.apk

## Cómo llegan las actualizaciones

| Qué cambia | Qué hacer | Cómo le llega al jugador |
|---|---|---|
| El juego (`docs/index.html`) | Subir el cambio a `main` | GitHub Pages se actualiza en 1–2 minutos y la app carga la versión nueva al abrirse |
| La app Android (`android/`) | Subir `apkVersionCode` y `apkVersionName` en `docs/version.json` y subir el cambio a `main` | GitHub Actions compila y firma el APK y lo publica en Releases; la app avisa y ofrece descargarlo |

La app también trae una copia del juego para jugar sin conexión.

## Estructura

- `docs/`: el juego (GitHub Pages sirve esta carpeta): `index.html`, `three.min.js` y `version.json`.
- `android/`: la app (WebView a pantalla completa, en horizontal).
- `.github/workflows/android.yml`: compila y firma el APK cuando cambia la versión en `docs/version.json` y lo publica en Releases.

## Secretos del repositorio (para firmar el APK)

- `LQ_KEYSTORE_B64`: el archivo `release.jks` en base64.
- `LQ_STORE_PASSWORD`: la contraseña de ese archivo.

Todas las versiones deben firmarse con la misma clave. Si se pierde, Android no dejará instalar encima y habrá que desinstalar la app, lo que borra las partidas guardadas.

## Compilar en local

```bash
cd android
export ANDROID_HOME=/ruta/al/sdk
export LQ_KEYSTORE=/ruta/release.jks LQ_STORE_PASSWORD=... LQ_KEY_PASSWORD=...
./gradlew assembleRelease
```
