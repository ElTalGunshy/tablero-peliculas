# Tablero de películas populares — Herramientas de Visualización (UPQ, Unidad III)
# Fuente de datos: API de TMDB (The Movie Database), https://api.themoviedb.org/3
# El token se lee SOLO de st.secrets["mi_token"] y nunca se imprime ni se guarda.

import requests
import pandas as pd
import plotly.express as px
import streamlit as st

# Paleta del curso (rúbrica): gris para contexto, azul para destacar,
# y E69F00, 56B4E9, 009E73, 0072B2 para varios colores. Nada de arcoíris.
GRIS = "#B9C3D1"
AZUL = "#1C4C9A"
NARANJA = "#E69F00"
CELESTE = "#56B4E9"
VERDE = "#009E73"
AZUL_OSCURO = "#0072B2"
# Variantes más oscuras de los mismos tonos, para completar los 8 géneros.
# "Otros" va en gris, porque es contexto, no un género.
COLORES_GENERO = [NARANJA, CELESTE, VERDE, AZUL_OSCURO, AZUL,
                  "#B07A00", "#2E7FA8", "#007A5C", GRIS]

URL_BASE = "https://api.themoviedb.org/3"
PAGINAS = 12  # 12 páginas x 20 películas = 240 películas
TOKEN_EJEMPLO = "AQUI_VA_TU_TOKEN"


def obtener_token():
    """Lee el token de TMDB desde los secretos. Si falta o es el ejemplo,
    muestra un error claro y detiene la app (nunca truena en rojo)."""
    try:
        token = st.secrets["mi_token"]
    except Exception:
        st.error("Falta el token de la API de TMDB. Crea el archivo "
                 ".streamlit/secrets.toml con tu llave "
                 "(mi_token = \"tu-llave\") o pégala en la sección Secrets "
                 "de Streamlit Cloud. Sin la llave el tablero no puede "
                 "consultar la API.")
        st.stop()
    if not token or str(token).strip() == "" or str(token).strip() == TOKEN_EJEMPLO:
        st.error("El token de la API de TMDB está vacío o sigue siendo el "
                 "del ejemplo. Pega tu llave real en "
                 ".streamlit/secrets.toml (en tu equipo) o en la sección "
                 "Secrets de Streamlit Cloud (al publicar).")
        st.stop()
    return str(token).strip()


@st.cache_data
def obtener_generos(token):
    """Pide a TMDB la lista de géneros y devuelve un diccionario
    id -> nombre. La respuesta queda en caché."""
    try:
        respuesta = requests.get(
            f"{URL_BASE}/genre/movie/list",
            params={"api_key": token, "language": "es-MX"},
            timeout=20,
        )
    except requests.RequestException:
        st.error("No se pudo conectar con la API de TMDB. Revisa tu "
                 "conexión a internet e inténtalo de nuevo.")
        st.stop()
    if respuesta.status_code != 200:
        st.error(f"La API de TMDB respondió con un error "
                 f"(código {respuesta.status_code}). Revisa que tu llave "
                 "sea válida.")
        st.stop()
    generos = respuesta.json().get("genres", [])
    return {g["id"]: g["name"] for g in generos}


@st.cache_data
def obtener_datos(token):
    """Pide a TMDB las películas más populares (páginas 1 a 12) y devuelve
    la lista tal como viene de la API. La consulta queda en caché, así los
    controles no disparan una petición nueva cada vez que se mueven."""
    peliculas = []
    for pagina in range(1, PAGINAS + 1):
        try:
            respuesta = requests.get(
                f"{URL_BASE}/discover/movie",
                params={
                    "api_key": token,
                    "language": "es-MX",
                    "sort_by": "popularity.desc",
                    "page": pagina,
                },
                timeout=20,
            )
        except requests.RequestException:
            st.error("No se pudo conectar con la API de TMDB. Revisa tu "
                     "conexión a internet e inténtalo de nuevo.")
            st.stop()
        if respuesta.status_code != 200:
            st.error(f"La API de TMDB respondió con un error "
                     f"(código {respuesta.status_code}). Revisa que tu "
                     "llave sea válida.")
            st.stop()
        peliculas.extend(respuesta.json().get("results", []))
    return peliculas


def limpiar_datos(peliculas, mapa_generos):
    """Limpia la lista de películas y la convierte en un DataFrame.
    - Descarta filas sin fecha de estreno o sin calificación.
    - Saca el año (entero) de la fecha de estreno.
    - Género principal = primer género de la lista, con su nombre.
    - Agrupa: los 8 géneros más frecuentes quedan como están y el resto
      pasa a "Otros". Así la columna categórica tiene 9 grupos como
      máximo (la rúbrica pide entre 3 y 12) sin descartar películas."""
    df = pd.DataFrame(peliculas)
    for columna in ["title", "release_date", "vote_average", "vote_count",
                    "popularity", "genre_ids"]:
        if columna not in df.columns:
            df[columna] = None
    df = df.dropna(subset=["release_date", "vote_average"])
    df = df[df["release_date"].astype(str).str.strip() != ""]
    df["anio"] = pd.to_datetime(df["release_date"], errors="coerce").dt.year
    df = df.dropna(subset=["anio"])
    df["anio"] = df["anio"].astype(int)

    def primer_genero(ids):
        if isinstance(ids, list) and len(ids) > 0:
            return mapa_generos.get(ids[0], "Sin género")
        return "Sin género"

    df["genero"] = df["genre_ids"].apply(primer_genero)
    mas_frecuentes = df["genero"].value_counts().nlargest(8).index.tolist()
    df["genero_grupo"] = df["genero"].where(
        df["genero"].isin(mas_frecuentes), "Otros")
    return df


def filtrar_datos(df, anio_min, anio_max, generos, calif_min):
    """Aplica los tres controles de la barra lateral y devuelve solo las
    películas que cumplen todo: rango de años, géneros elegidos y
    calificación mínima."""
    filtrado = df[(df["anio"] >= anio_min) & (df["anio"] <= anio_max)]
    if generos:
        filtrado = filtrado[filtrado["genero_grupo"].isin(generos)]
    filtrado = filtrado[filtrado["vote_average"] >= calif_min]
    return filtrado


def grafica_distribucion(df):
    """Distribución: ¿cómo se reparten las calificaciones? ¿Hay extremos?"""
    entre_6_y_8 = ((df["vote_average"] >= 6) & (df["vote_average"] < 8)).mean() * 100
    promedio = df["vote_average"].mean()
    if entre_6_y_8 >= 40:
        titulo = (f"La mayoría ({entre_6_y_8:.0f}%) tiene entre 6 y 8 "
                  "de calificación")
    else:
        titulo = (f"Las calificaciones se reparten de "
                  f"{df['vote_average'].min():.1f} a "
                  f"{df['vote_average'].max():.1f}, con promedio {promedio:.1f}")
    fig = px.histogram(df, x="vote_average", nbins=20,
                       color_discrete_sequence=[AZUL])
    fig.update_layout(
        title=titulo,
        xaxis_title="Calificación (0 a 10)",
        yaxis_title="Número de películas",
    )
    return fig


def grafica_comparacion(df):
    """Comparación: ¿qué género tiene mejor calificación promedio?"""
    por_genero = (df.groupby("genero_grupo")["vote_average"].mean()
                  .sort_values(ascending=False).reset_index())
    mejor = por_genero.iloc[0]
    titulo = (f"{mejor['genero_grupo']} es el género mejor calificado "
              f"({mejor['vote_average']:.1f} en promedio)")
    fig = px.bar(por_genero, x="genero_grupo", y="vote_average",
                 color_discrete_sequence=[AZUL])
    fig.update_layout(
        title=titulo,
        xaxis_title="Género",
        yaxis_title="Calificación promedio (0 a 10)",
    )
    return fig


def grafica_relacion(df):
    """Relación: ¿la popularidad y la calificación se mueven juntas?
    El color es el género, por eso la leyenda sí tiene sentido aquí."""
    orden = (df["genero_grupo"].value_counts().index.tolist())
    if len(df) >= 3 and df["popularity"].std() > 0 and df["vote_average"].std() > 0:
        r = df[["popularity", "vote_average"]].corr().iloc[0, 1]
    else:
        r = float("nan")
    if pd.isna(r):
        titulo = "Popularidad y calificación: no hay suficientes datos para comparar"
    elif r >= 0.3:
        titulo = f"Popularidad y calificación sí se mueven juntas (r = {r:.2f})"
    elif r <= -0.3:
        titulo = f"Cuando sube la popularidad, la calificación baja (r = {r:.2f})"
    else:
        titulo = (f"Popularidad y calificación casi no se mueven juntas "
                  f"(r = {r:.2f})")
    fig = px.scatter(df, x="popularity", y="vote_average",
                     color="genero_grupo",
                     color_discrete_sequence=COLORES_GENERO,
                     category_orders={"genero_grupo": orden},
                     hover_data=["title", "anio"])
    fig.update_layout(
        title=titulo,
        xaxis_title="Popularidad (puntos TMDB)",
        yaxis_title="Calificación (0 a 10)",
        legend_title_text="Género",
    )
    return fig


def grafica_evolucion(df):
    """Evolución: ¿cómo cambió la calificación promedio con los años?"""
    por_anio = (df.groupby("anio")["vote_average"].mean()
                .reset_index().sort_values("anio"))
    if len(por_anio) >= 2:
        primera = por_anio.iloc[0]["vote_average"]
        ultima = por_anio.iloc[-1]["vote_average"]
        if ultima - primera >= 0.5:
            titulo = (f"La calificación promedio subió de {primera:.1f} a "
                      f"{ultima:.1f} con los años")
        elif primera - ultima >= 0.5:
            titulo = (f"La calificación promedio bajó de {primera:.1f} a "
                      f"{ultima:.1f} con los años")
        else:
            titulo = (f"La calificación promedio se mantuvo cerca de "
                      f"{por_anio['vote_average'].mean():.1f} con los años")
    else:
        titulo = "Calificación promedio por año"
    fig = px.line(por_anio, x="anio", y="vote_average",
                  color_discrete_sequence=[AZUL], markers=True)
    fig.update_layout(
        title=titulo,
        xaxis_title="Año de estreno",
        yaxis_title="Calificación promedio (0 a 10)",
    )
    return fig


def construir_graficas(df):
    """Construye las 4 gráficas del tablero y las devuelve en un
    diccionario, una por tipo de pregunta de la rúbrica."""
    return {
        "distribucion": grafica_distribucion(df),
        "comparacion": grafica_comparacion(df),
        "relacion": grafica_relacion(df),
        "evolucion": grafica_evolucion(df),
    }


def main():
    st.set_page_config(page_title="Películas populares — TMDB",
                       layout="wide")
    st.title("Películas populares según TMDB")
    st.write("Tablero con las 240 películas más populares de The Movie "
             "Database (TMDB). Usa los controles de la izquierda para "
             "cambiar lo que ves.")

    token = obtener_token()
    mapa_generos = obtener_generos(token)
    peliculas = obtener_datos(token)
    df = limpiar_datos(peliculas, mapa_generos)

    if df.empty:
        st.error("La API no devolvió películas con fecha y calificación. "
                 "Inténtalo de nuevo más tarde.")
        st.stop()

    # Controles en la barra lateral: los tres cambian de verdad lo mostrado.
    st.sidebar.header("Filtros")
    anio_minimo = int(df["anio"].min())
    anio_maximo = int(df["anio"].max())
    anio_inicio, anio_fin = st.sidebar.slider(
        "Años de estreno", anio_minimo, anio_maximo,
        (anio_minimo, anio_maximo))
    generos_disponibles = sorted(df["genero_grupo"].unique().tolist())
    generos_elegidos = st.sidebar.multiselect(
        "Géneros", generos_disponibles, default=generos_disponibles)
    calif_minima = st.sidebar.slider("Calificación mínima", 0.0, 10.0,
                                     0.0, 0.5)

    df_filtrado = filtrar_datos(df, anio_inicio, anio_fin,
                                generos_elegidos, calif_minima)

    if df_filtrado.empty:
        st.warning("Con esos filtros no quedó ninguna película. Amplía el "
                   "rango de años, elige más géneros o baja la "
                   "calificación mínima.")
        st.stop()

    # Indicadores arriba.
    mejor = df_filtrado.loc[df_filtrado["vote_average"].idxmax()]
    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Películas en la selección", len(df_filtrado))
    col2.metric("Calificación promedio",
                f"{df_filtrado['vote_average'].mean():.1f} / 10")
    col3.metric("Popularidad promedio",
                f"{df_filtrado['popularity'].mean():.1f}")
    col4.metric("Mejor calificada", mejor["title"],
                f"{mejor['vote_average']:.1f} / 10")

    # Las 4 gráficas.
    graficas = construir_graficas(df_filtrado)
    st.plotly_chart(graficas["distribucion"], use_container_width=True)
    st.plotly_chart(graficas["comparacion"], use_container_width=True)
    st.plotly_chart(graficas["relacion"], use_container_width=True)
    st.plotly_chart(graficas["evolucion"], use_container_width=True)

    with st.expander("Ver las películas de la selección"):
        st.dataframe(df_filtrado[["title", "anio", "genero_grupo",
                                  "vote_average", "popularity"]]
                     .sort_values("vote_average", ascending=False),
                     use_container_width=True)

    st.caption("Datos: TMDB (The Movie Database). El token se guarda en "
               "Secrets, nunca en el código.")


if __name__ == "__main__":
    main()
