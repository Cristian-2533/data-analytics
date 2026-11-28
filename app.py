"""Dashboard para comparar el clima de Medellín y Kampala durante 2025."""

from html import escape
from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st


st.set_page_config(
    page_title="Clima: Medellín y Kampala",
    page_icon="🌦️",
    layout="wide",
)

CIUDADES = ("Medellín", "Kampala")
COLORES = {
    "Medellín": "#0072B2",
    "Kampala": "#D55E00",
}
MESES = (
    "Enero",
    "Febrero",
    "Marzo",
    "Abril",
    "Mayo",
    "Junio",
    "Julio",
    "Agosto",
    "Septiembre",
    "Octubre",
    "Noviembre",
    "Diciembre",
)


def aplicar_estilos() -> None:
    """Aplica estilos propios únicamente a las tarjetas de indicadores."""
    st.markdown(
        """
        <style>
        .tarjeta {
            background: #FFFFFF;
            border: 1px solid #D7DEE7;
            border-top: 4px solid var(--color-ciudad);
            border-radius: 12px;
            box-shadow: 0 2px 8px rgba(24, 50, 75, 0.08);
            min-height: 112px;
            padding: 14px 12px;
        }
        .tarjeta-titulo {
            color: #526579;
            font-size: 0.78rem;
            line-height: 1.25;
            min-height: 2.1em;
        }
        .tarjeta-valor {
            color: #18324B;
            font-size: 1.55rem;
            font-weight: 700;
            line-height: 1.25;
            margin-top: 5px;
        }
        .tarjeta-sub {
            color: #526579;
            font-size: 0.72rem;
            margin-top: 4px;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


@st.cache_data(show_spinner="Cargando los datos meteorológicos...")
def cargar_datos() -> pd.DataFrame:
    """Lee los CSV originales, conserva sus observaciones y une las ciudades."""
    carpeta_datos = Path(__file__).parent / "EA3_comparacion_climatica" / "datos"
    columnas = {
        "time": "fecha",
        "temperature_2m_max (°C)": "tmax",
        "temperature_2m_min (°C)": "tmin",
        "precipitation_sum (mm)": "lluvia",
    }
    archivos = {
        "Medellín": carpeta_datos / "medellin.csv",
        "Kampala": carpeta_datos / "kampala.csv",
    }
    tablas = []

    for ciudad, ruta in archivos.items():
        # Se omiten las tres líneas de metadatos y se decodifican las unidades.
        diario = pd.read_csv(
            ruta,
            skiprows=3,
            encoding="utf-8",
            parse_dates=["time"],
        )
        faltantes = set(columnas).difference(diario.columns)
        if faltantes:
            raise ValueError(
                f"Faltan columnas esperadas en {ruta.name}: {sorted(faltantes)}"
            )

        diario = diario.rename(columns=columnas)
        diario["ciudad"] = ciudad
        tablas.append(diario[["fecha", "tmax", "tmin", "lluvia", "ciudad"]])

    return pd.concat(tablas, ignore_index=True)


def mostrar_tarjeta(
    columna,
    color: str,
    titulo: str,
    valor: str,
    detalle: str,
) -> None:
    """Muestra un indicador con título, valor y contexto."""
    with columna:
        st.markdown(
            (
                f'<div class="tarjeta" style="--color-ciudad: {color};">'
                f'<div class="tarjeta-titulo">{escape(titulo)}</div>'
                f'<div class="tarjeta-valor">{escape(valor)}</div>'
                f'<div class="tarjeta-sub">{escape(detalle)}</div>'
                "</div>"
            ),
            unsafe_allow_html=True,
        )


def formatear_promedio(serie: pd.Series, unidad: str) -> str:
    """Evita mostrar promedios engañosos si no hay observaciones."""
    if serie.empty:
        return "—"
    return f"{serie.mean():,.1f} {unidad}"


aplicar_estilos()
datos = cargar_datos()

# Los controles de la barra lateral delimitan las observaciones del análisis.
with st.sidebar:
    st.header("Filtros")
    ciudades_seleccionadas = st.multiselect(
        "Ciudades",
        options=list(CIUDADES),
        default=list(CIUDADES),
    )

    fecha_minima = datos["fecha"].min().date()
    fecha_maxima = datos["fecha"].max().date()
    rango_fechas = st.date_input(
        "Rango de fechas",
        value=(fecha_minima, fecha_maxima),
        min_value=fecha_minima,
        max_value=fecha_maxima,
    )
    umbral_lluvia = st.slider(
        "Umbral de día lluvioso (mm)",
        min_value=0.0,
        max_value=20.0,
        value=1.0,
        step=0.5,
    )
    umbral_calor = st.slider(
        "Umbral de día caluroso (°C)",
        min_value=20,
        max_value=40,
        value=30,
        step=1,
    )

st.title("Comparación climática: Medellín y Kampala")
st.markdown(
    "### ¿Cómo cambian las diferencias de temperatura y lluvia entre Medellín "
    "y Kampala durante 2025 según el mes y los umbrales que elija el usuario?"
)

# Se usan solo las fechas y ciudades elegidas; las series diarias originales no se alteran.
if len(rango_fechas) != 2:
    st.warning("Selecciona una fecha inicial y una fecha final para continuar.")
    st.stop()

fecha_inicio, fecha_fin = rango_fechas
datos_filtrados = datos.loc[
    datos["ciudad"].isin(ciudades_seleccionadas)
    & datos["fecha"].between(
        pd.Timestamp(fecha_inicio),
        pd.Timestamp(fecha_fin) + pd.Timedelta(days=1) - pd.Timedelta(nanoseconds=1),
    )
].copy()

tab_dashboard, tab_verificacion = st.tabs(["Dashboard", "Verificación"])

with tab_dashboard:
    st.header("Indicadores por ciudad")
    st.caption(
        f"Periodo seleccionado: {fecha_inicio:%d/%m/%Y} – {fecha_fin:%d/%m/%Y}. "
        f"Día lluvioso: lluvia > 0 y ≥ {umbral_lluvia:.1f} mm; "
        f"día caluroso: temperatura máxima ≥ {umbral_calor} °C."
    )

    for ciudad in ciudades_seleccionadas:
        observaciones = datos_filtrados.loc[datos_filtrados["ciudad"] == ciudad]
        dias_lluviosos = int(
            (
                (observaciones["lluvia"] > 0)
                & (observaciones["lluvia"] >= umbral_lluvia)
            ).sum()
        )
        dias_caluroso = int((observaciones["tmax"] >= umbral_calor).sum())
        dias_incluidos = len(observaciones)

        st.subheader(ciudad)
        tarjetas = st.columns(6, gap="small")
        mostrar_tarjeta(
            tarjetas[0],
            COLORES[ciudad],
            "Temperatura máxima promedio",
            formatear_promedio(observaciones["tmax"], "°C"),
            "Promedio diario",
        )
        mostrar_tarjeta(
            tarjetas[1],
            COLORES[ciudad],
            "Temperatura mínima promedio",
            formatear_promedio(observaciones["tmin"], "°C"),
            "Promedio diario",
        )
        mostrar_tarjeta(
            tarjetas[2],
            COLORES[ciudad],
            "Lluvia total",
            f"{observaciones['lluvia'].sum():,.1f} mm",
            "Acumulado del periodo",
        )
        mostrar_tarjeta(
            tarjetas[3],
            COLORES[ciudad],
            "Días lluviosos",
            f"{dias_lluviosos:,}",
            f"Umbral: {umbral_lluvia:.1f} mm",
        )
        mostrar_tarjeta(
            tarjetas[4],
            COLORES[ciudad],
            "Días calurosos",
            f"{dias_caluroso:,}",
            f"Umbral: {umbral_calor} °C",
        )
        mostrar_tarjeta(
            tarjetas[5],
            COLORES[ciudad],
            "Días incluidos",
            f"{dias_incluidos:,}",
            "Observaciones diarias",
        )

    st.header("Gráficas del periodo")
    st.caption(
        "Las gráficas resumen todas las observaciones de las ciudades y fechas "
        "seleccionadas. Los umbrales cambian los conteos de días lluviosos y calurosos."
    )
    variable_temperatura = st.radio(
        "Temperatura para la línea mensual",
        options=["Máxima diaria (tmax)", "Mínima diaria (tmin)"],
        horizontal=True,
    )
    columna_temperatura = (
        "tmax" if variable_temperatura.startswith("Máxima") else "tmin"
    )
    etiqueta_temperatura = (
        "Temperatura máxima" if columna_temperatura == "tmax" else "Temperatura mínima"
    )

    if datos_filtrados.empty:
        st.info("No hay observaciones con los filtros seleccionados.")
    else:
        # La agregación mensual se calcula solo con las filas filtradas.
        mensual = (
            datos_filtrados.assign(mes_num=datos_filtrados["fecha"].dt.month)
            .groupby(["ciudad", "mes_num"], as_index=False)
            .agg(
                tmax=("tmax", "mean"),
                tmin=("tmin", "mean"),
                lluvia=("lluvia", "sum"),
            )
        )
        mensual["mes"] = mensual["mes_num"].map(
            lambda numero: MESES[numero - 1]
        )

        with st.container(border=True):
            st.subheader(f"Temperatura promedio mensual — {etiqueta_temperatura}")
            figura_temperatura = px.line(
                mensual,
                x="mes",
                y=columna_temperatura,
                color="ciudad",
                markers=True,
                category_orders={"mes": list(MESES), "ciudad": list(CIUDADES)},
                color_discrete_map=COLORES,
                labels={
                    "mes": "Mes",
                    columna_temperatura: f"{etiqueta_temperatura} (°C)",
                    "ciudad": "Ciudad",
                },
                title="Promedio mensual de temperatura",
            )
            figura_temperatura.update_layout(
                xaxis_title="Mes",
                yaxis_title=f"{etiqueta_temperatura} promedio (°C)",
                legend_title="Ciudad",
                margin=dict(t=65, b=20, l=20, r=20),
            )
            st.plotly_chart(
                figura_temperatura,
                width="stretch",
                alt="Temperatura promedio mensual por ciudad para las fechas seleccionadas",
            )

        with st.container(border=True):
            st.subheader("Lluvia acumulada por mes y ciudad")
            figura_lluvia = px.bar(
                mensual,
                x="mes",
                y="lluvia",
                color="ciudad",
                barmode="group",
                category_orders={"mes": list(MESES), "ciudad": list(CIUDADES)},
                color_discrete_map=COLORES,
                labels={
                    "mes": "Mes",
                    "lluvia": "Lluvia acumulada (mm)",
                    "ciudad": "Ciudad",
                },
                title="Precipitación acumulada mensual",
            )
            figura_lluvia.update_layout(
                xaxis_title="Mes",
                yaxis_title="Lluvia acumulada (mm)",
                legend_title="Ciudad",
                margin=dict(t=65, b=20, l=20, r=20),
            )
            st.plotly_chart(
                figura_lluvia,
                width="stretch",
                alt="Lluvia acumulada mensual por ciudad para las fechas seleccionadas",
            )

        with st.container(border=True):
            st.subheader("Distribución de temperaturas mínimas diarias")
            figura_histograma = px.histogram(
                datos_filtrados,
                x="tmin",
                color="ciudad",
                nbins=20,
                barmode="group",
                category_orders={"ciudad": list(CIUDADES)},
                color_discrete_map=COLORES,
                labels={
                    "tmin": "Temperatura mínima diaria (°C)",
                    "count": "Número de días",
                    "ciudad": "Ciudad",
                },
                title="Frecuencia de temperaturas mínimas",
            )
            figura_histograma.update_layout(
                xaxis_title="Temperatura mínima diaria (°C)",
                yaxis_title="Número de días",
                legend_title="Ciudad",
                margin=dict(t=65, b=20, l=20, r=20),
            )
            st.plotly_chart(
                figura_histograma,
                width="stretch",
                alt="Frecuencia de temperaturas mínimas diarias por ciudad",
            )

with tab_verificacion:
    st.header("Cómo se calculan los indicadores")
    st.markdown(
        f"""
        - **Temperaturas promedio:** suma de las temperaturas diarias de la ciudad
          dividida entre sus días incluidos.
        - **Lluvia total:** suma de `lluvia` en el periodo filtrado, en milímetros.
        - **Día lluvioso:** `lluvia > 0` y `lluvia >= {umbral_lluvia:.1f} mm`.
          El filtro adicional `lluvia > 0` evita contar días secos si el umbral es 0.
        - **Día caluroso:** `tmax >= {umbral_calor} °C`.
        - **Días incluidos:** número de filas diarias de la ciudad en el periodo.
        - **Promedio mensual:** promedio diario de `tmax` o `tmin` por ciudad y mes;
          la lluvia mensual es la suma diaria de `lluvia`.

        Los umbrales afectan los conteos de días lluviosos y calurosos; no eliminan
        observaciones de las gráficas ni de la tabla.
        """
    )
    st.subheader("Datos diarios filtrados")
    st.caption(
        "Tabla con las columnas originales renombradas; puedes ordenarla o descargarla "
        "desde el menú de la tabla para revisarla en una hoja de cálculo."
    )
    st.dataframe(
        datos_filtrados,
        hide_index=True,
        width="stretch",
        alt="Observaciones meteorológicas diarias filtradas de Medellín y Kampala",
    )

st.header("Limitaciones")
st.caption(
    "El análisis cubre un solo año (2025), usa datos de modelo/reanálisis de "
    "Open-Meteo y describe asociaciones observadas; no permite establecer causalidad."
)
