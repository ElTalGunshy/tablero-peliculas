# Tablero de películas populares — TMDB

Tablero en Streamlit para la evaluación de la Unidad III de Herramientas de
Visualización (UPQ). Consulta las 240 películas más populares de The Movie
Database (TMDB) y las muestra con 3 filtros, 4 indicadores y 4 gráficas.

## Cómo sacar la llave de TMDB (gratis, al momento)

1. Entra a https://www.themoviedb.org y crea una cuenta (o inicia sesión).
2. Ve a tu foto de perfil → **Settings** → **API**.
3. En **Create** elige "Developer" y llena el formulario (nombre de la app,
   uso personal/educativo). Te dan la **API Key (v3 auth)** al momento.
4. Esa llave es solo tuya: no la compartas en el chat ni en capturas.

## Dónde va el token

- En tu equipo: copia `.streamlit/secrets.toml.ejemplo` como
  `.streamlit/secrets.toml` y pega tu llave donde dice
  `mi_token = "AQUI_VA_TU_TOKEN"`.
- Al publicar: la misma línea se pega en la sección **Secrets** de la app
  en Streamlit Cloud. El código no cambia entre un lado y el otro.
- El archivo `.streamlit/secrets.toml` **NO se sube** al repositorio
  (ya está en `.gitignore`). Si alguna vez subes una llave por accidente,
  revócala en TMDB y pide una nueva antes de entregar.

## Correrlo en local

```bash
cd tablero-tmdb
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
streamlit run tablero_peliculas.py
```

Se abre en http://localhost:8501. Si el token falta o sigue siendo el del
ejemplo, el tablero muestra un mensaje de error claro y no truena.

## Publicarlo en Streamlit Cloud

1. Sube esta carpeta a un repositorio **público** en GitHub
   (`tablero_peliculas.py`, `requirements.txt`, `.gitignore`,
   `.streamlit/secrets.toml.ejemplo`). Sin el `secrets.toml`.
2. Entra a https://share.streamlit.io y crea una app nueva señalando el
   repositorio, la rama y el archivo `tablero_peliculas.py`.
3. Antes de desplegar, abre **Advanced settings → Secrets** y pega:
   `mi_token = "tu-llave-de-TMDB"`.
4. Despliega y abre la liga desde el celular **con datos móviles**,
   no con wifi. Es la única prueba de que está en internet.

## Qué se entrega en Classroom (EC.03.01)

- Liga de la app `.streamlit.app` funcionando.
- Liga del repositorio público, sin el token.
- `reporte.pdf` de máximo 3 páginas (el borrador está en `reporte.md`;
  el PDF final se arma cuando el tablero esté publicado, con la captura
  real y los números reales).
