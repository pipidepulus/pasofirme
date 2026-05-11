# Comandos

## 1. Arrancar backend

```bash
cd /home/daniel/pasofirme/backend
/home/daniel/pasofirme/.venv/bin/python -m uvicorn src.main:app --host 127.0.0.1 --port 8000
```

Nota:
- `127.0.0.1` es la opción recomendada para pruebas locales en la misma máquina.
- Si necesitas abrir el backend desde otro equipo o desde un celular en la misma red, cambia `--host 127.0.0.1` por `--host 0.0.0.0`.
- El runtime lee únicamente `.env` en la raíz del repo. `textenv.txt` es solo referencia y no debe usarse como fuente activa de configuración.

## 2. Arrancar frontend

```bash
cd /home/daniel/pasofirme/frontend
npm run dev -- --hostname 127.0.0.1 --port 3000
```

Nota:
- `127.0.0.1` limita el frontend a la máquina local.
- Si quieres acceder desde otro dispositivo en la red, cambia `--hostname 127.0.0.1` por `--hostname 0.0.0.0`.
- En ese caso debes abrir la app usando la IP real de tu máquina, por ejemplo `http://192.168.1.20:3000`.

## URLs locales

- Backend: http://127.0.0.1:8000
- Frontend: http://127.0.0.1:3000

## 3. Arrancar en red LAN

Usa esta modalidad solo si vas a entrar desde otro computador o celular en la misma red local.

### Backend en LAN

```bash
cd /home/daniel/pasofirme/backend
/home/daniel/pasofirme/.venv/bin/python -m uvicorn src.main:app --host 0.0.0.0 --port 8000
```

### Frontend en LAN

```bash
cd /home/daniel/pasofirme/frontend
npm run dev -- --hostname 0.0.0.0 --port 3000
```

### CORS para frontend en LAN

En el archivo `.env` de la raíz agrega la URL LAN del frontend a `CORS_ALLOWED_ORIGINS`.

```env
CORS_ALLOWED_ORIGINS=["http://localhost:3000","http://127.0.0.1:3000","http://172.20.50.145:3000"]
```

### URLs LAN de esta máquina

- Backend: http://172.20.50.145:8000
- Frontend: http://172.20.50.145:3000

### Verificación rápida desde otro equipo

- Abre `http://172.20.50.145:8000/health` y confirma que responde `{"status":"ok"}`.
- Luego abre `http://172.20.50.145:3000`.

### Nota

- El frontend de este proyecto deriva automáticamente el backend usando el hostname del navegador cuando `NEXT_PUBLIC_API_BASE_URL` no está definido.
- Si abres la app por `http://172.20.50.145:3000`, el frontend intentará hablar con `http://172.20.50.145:8000`.
- Si no responde desde otro equipo, revisa firewall local y que ambos dispositivos estén en la misma subred.
