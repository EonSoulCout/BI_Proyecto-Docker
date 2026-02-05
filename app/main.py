"""
CaravanaBI - Sistema de Análisis de Ventas
Aplicación principal con Streamlit
"""

import streamlit as st
import pandas as pd
import plotly.graph_objects as go
from datetime import datetime
import os

# Importar módulos propios (están en el mismo directorio)
from data_processor import DataProcessor, validar_formato_excel, limpiar_datos
from database import VentasDatabase, exportar_datos_combinados
from predictor import PredictorVentas, seleccionar_mejor_modelo
from graph_generator import GraphGenerator
from pdf_generator import generar_reporte_pdf
from utils import formatear_moneda, calcular_crecimiento, Logger

# Configuración de la página
st.set_page_config(
    page_title="CaravanaBI - Sistema de Análisis de Ventas",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Estilos CSS mejorados
st.markdown("""
    <style>
    .main-header {
        font-size: 2.5rem;
        font-weight: bold;
        color: #e74c3c;
        text-align: center;
        padding: 1rem 0;
    }
    .sub-header {
        font-size: 1.5rem;
        font-weight: bold;
        color: #34495e;
        margin-top: 2rem;
    }
    .metric-card {
        background-color: #f8f9fa;
        padding: 1.2rem;
        border-radius: 0.5rem;
        border-left: 4px solid #e74c3c;
        margin: 0.5rem 0;
        box-shadow: 0 2px 4px rgba(0,0,0,0.1);
    }
    .stDataFrame {
        background-color: white;
    }
    </style>
""", unsafe_allow_html=True)

# Inicializar sesión
if 'db' not in st.session_state:
    try:
        st.session_state.db = VentasDatabase()
        st.session_state.db_disponible = True
        Logger.info("Base de datos inicializada correctamente")
    except Exception as e:
        st.session_state.db_disponible = False
        Logger.error(f"Error al inicializar BD: {str(e)}")

if 'processor' not in st.session_state:
    st.session_state.processor = DataProcessor()

if 'graph_gen' not in st.session_state:
    st.session_state.graph_gen = GraphGenerator()


def cargar_excel(uploaded_file):
    """Carga y valida el archivo Excel usando DataProcessor"""
    try:
        # Leer Excel
        df = pd.read_excel(uploaded_file)
        
        # Intentar diferentes estrategias de lectura si falla
        if 'FECHA' not in df.columns:
            df = pd.read_excel(uploaded_file, header=1)
        
        if 'FECHA' not in df.columns:
            df_temp = pd.read_excel(uploaded_file, header=None)
            for i in range(min(5, len(df_temp))):
                if 'FECHA' in str(df_temp.iloc[i].values):
                    df = pd.read_excel(uploaded_file, header=i)
                    break
        
        # Validar formato
        es_valido, errores = validar_formato_excel(df)
        if not es_valido:
            for error in errores:
                st.error(f"❌ {error}")
            return None
        
        # Limpiar datos
        df = limpiar_datos(df)
        
        # Cargar en el procesador
        exito, mensaje = st.session_state.processor.cargar_datos(df)
        if not exito:
            st.error(f"❌ {mensaje}")
            return None
        
        return df
        
    except Exception as e:
        st.error(f"❌ Error al cargar el archivo: {str(e)}")
        Logger.error(f"Error en cargar_excel: {str(e)}")
        return None


def analisis_ventas_vs_promedio(df):
    """Analiza ventas por local vs promedio usando DataProcessor"""
    processor = st.session_state.processor
    
    # Obtener ventas por local
    df_ventas = processor.ventas_por_local()
    
    if df_ventas.empty:
        return pd.DataFrame(), 0
    
    promedio_ventas = df_ventas['Ventas'].mean()
    
    # Calcular diferencias
    df_ventas['Promedio'] = promedio_ventas
    df_ventas['Diferencia'] = df_ventas['Ventas'] - promedio_ventas
    df_ventas['% Diferencia'] = (df_ventas['Diferencia'] / promedio_ventas * 100)
    df_ventas['Estado'] = df_ventas['Diferencia'].apply(
        lambda x: "Sobre promedio" if x > 0 else "Bajo promedio"
    )
    
    return df_ventas, promedio_ventas


def analisis_aporte_porcentual(df):
    """Calcula aporte porcentual de cada local"""
    processor = st.session_state.processor
    
    # Obtener ventas por local
    df_ventas = processor.ventas_por_local()
    
    if df_ventas.empty:
        return pd.DataFrame(), 0
    
    total_ventas = df_ventas['Ventas'].sum()
    
    # Calcular porcentajes
    df_ventas['Porcentaje'] = (df_ventas['Ventas'] / total_ventas * 100)
    df_ventas = df_ventas.sort_values('Ventas', ascending=False).reset_index(drop=True)
    
    return df_ventas, total_ventas


def main():
    """Función principal de la aplicación"""
    
    st.markdown('<p class="main-header">📊 CaravanaBI - Sistema de Análisis de Ventas</p>', unsafe_allow_html=True)
    st.markdown("---")
    
    # ==================== SIDEBAR ====================
    with st.sidebar:
        st.title("📁 Carga de Datos")
        
        if st.session_state.db_disponible:
            st.markdown("### 🗄️ Modo: Base de Datos")
            st.info("ℹ️ Los datos se guardarán en la BD para predicciones mejoradas")
        else:
            st.markdown("### 📊 Modo: Análisis Simple")
            st.warning("⚠️ BD no disponible. Funcionando en modo simple.")
        
        uploaded_file = st.file_uploader(
            "Archivo Excel de Ventas",
            type=['xlsx', 'xls'],
            help="Excel con FECHA, LOCAL 1-10, TOTAL"
        )
        
        # Guardar en BD
        if st.session_state.db_disponible and uploaded_file:
            st.markdown("---")
            st.markdown("### 💾 Guardar en Base de Datos")
            
            col1, col2 = st.columns(2)
            with col1:
                mes_nombre = st.selectbox(
                    "Mes",
                    ["enero", "febrero", "marzo", "abril", "mayo", "junio",
                     "julio", "agosto", "septiembre", "octubre", "noviembre", "diciembre"]
                )
            with col2:
                ano = st.number_input("Año", min_value=2020, max_value=2030, value=datetime.now().year)
            
            if st.button("💾 Guardar en BD", type="primary"):
                df_temp = cargar_excel(uploaded_file)
                if df_temp is not None:
                    exito, mensaje = st.session_state.db.agregar_mes(df_temp, mes_nombre, ano)
                    if exito:
                        st.success(mensaje)
                        st.rerun()
                    else:
                        st.error(mensaje)
        
        st.markdown("---")
        st.markdown("### ℹ️ Información")
        st.markdown("""
        **Formato requerido:**
        - FECHA (dd/mm/yyyy)
        - LOCAL 1, LOCAL 2, ...
        - TOTAL
        
        **Funcionalidades:**
        - 📊 Análisis de ventas
        - 🔮 Predicciones
        - 📄 Reportes PDF
        - 🗄️ Gestión de datos históricos
        """)
    
    # ==================== CONTENIDO PRINCIPAL ====================
    if uploaded_file is not None:
        with st.spinner('📊 Procesando datos...'):
            df = cargar_excel(uploaded_file)
        
        if df is not None:
            st.success("✅ Archivo cargado correctamente")
            
            # Obtener resumen
            resumen = st.session_state.processor.obtener_resumen()
            
            # Métricas generales
            col1, col2, col3, col4 = st.columns(4)
            
            with col1:
                st.metric("📅 Total de Días", resumen['total_registros'])
            
            with col2:
                st.metric("🏪 Locales", resumen['total_locales'])
            
            with col3:
                st.metric("💰 Ventas Totales", formatear_moneda(resumen['ventas_totales']))
            
            with col4:
                st.metric("📊 Promedio Diario", formatear_moneda(resumen['promedio_diario']))
            
            st.markdown("---")
            
            # Tabs principales
            if st.session_state.db_disponible:
                tab1, tab2, tab3, tab4, tab5 = st.tabs([
                    "📊 Ventas vs Promedio",
                    "🥧 Aporte por Local",
                    "🔮 Predicción",
                    "🗄️ Gestión BD",
                    "📄 Reporte PDF"
                ])
            else:
                tab1, tab2, tab3, tab4 = st.tabs([
                    "📊 Ventas vs Promedio",
                    "🥧 Aporte por Local",
                    "🔮 Predicción Simple",
                    "📄 Reporte PDF"
                ])
            
            # ==================== TAB 1: VENTAS VS PROMEDIO ====================
            with tab1:
                st.markdown('<p class="sub-header">Análisis de Ventas vs Promedio</p>', unsafe_allow_html=True)
                
                df_promedio, promedio = analisis_ventas_vs_promedio(df)
                
                if not df_promedio.empty:
                    # Generar gráfico usando GraphGenerator
                    graph_gen = st.session_state.graph_gen
                    fig_barras = graph_gen.grafico_barras_comparativo(
                        df=df_promedio,
                        x_col='Local',
                        y_col='Ventas',
                        promedio=promedio,
                        titulo="Ventas por Local vs Promedio"
                    )
                    
                    st.plotly_chart(fig_barras, use_container_width=True)
                    
                    st.markdown("### 📋 Tabla Detallada")
                    st.dataframe(
                        df_promedio.style.format({
                            'Ventas': '${:,.2f}',
                            'Promedio': '${:,.2f}',
                            'Diferencia': '${:,.2f}',
                            '% Diferencia': '{:.2f}%'
                        }),
                        use_container_width=True
                    )
                else:
                    st.warning("⚠️ No hay datos para mostrar")
            
            # ==================== TAB 2: APORTE PORCENTUAL ====================
            with tab2:
                st.markdown('<p class="sub-header">Aporte Porcentual por Local</p>', unsafe_allow_html=True)
                
                df_aporte, total = analisis_aporte_porcentual(df)
                
                if not df_aporte.empty:
                    col1, col2 = st.columns([1.5, 1])
                    
                    with col1:
                        # Gráfico de pastel usando GraphGenerator - MÁS GRANDE
                        graph_gen = st.session_state.graph_gen
                        fig_pastel = graph_gen.grafico_pastel(
                            df=df_aporte,
                            values_col='Ventas',
                            names_col='Local',
                            titulo='Distribución de Ventas por Local'
                        )
                        # Aumentar tamaño del gráfico
                        fig_pastel.update_layout(height=600)
                        st.plotly_chart(fig_pastel, use_container_width=True)
                    
                    with col2:
                        st.markdown("### 🏆 Ranking")
                        
                        # Ranking más compacto
                        for idx in range(min(5, len(df_aporte))):  # Solo top 5
                            row = df_aporte.iloc[idx]
                            if idx == 0:
                                emoji = "🥇"
                                color = "#FFD700"
                            elif idx == 1:
                                emoji = "🥈"
                                color = "#C0C0C0"
                            elif idx == 2:
                                emoji = "🥉"
                                color = "#CD7F32"
                            else:
                                emoji = f"{idx + 1}."
                                color = "#95a5a6"
                            
                            st.markdown(f"""
                            <div style="background-color: white; padding: 0.8rem; border-radius: 0.4rem; 
                                        border-left: 3px solid {color}; margin: 0.4rem 0; 
                                        box-shadow: 0 1px 3px rgba(0,0,0,0.1);">
                            <span style="font-size: 1.3rem;">{emoji}</span> 
                            <b style="font-size: 1rem; color: #2c3e50;">{row['Local']}</b><br/>
                            <span style="color: #34495e; font-size: 0.9rem;">
                                <b>{formatear_moneda(row['Ventas'])}</b> ({row['Porcentaje']:.1f}%)
                            </span>
                            </div>
                            """, unsafe_allow_html=True)
                    
                    st.markdown("### 📋 Tabla Completa")
                    st.dataframe(
                        df_aporte.style.format({
                            'Ventas': '${:,.2f}',
                            'Porcentaje': '{:.2f}%'
                        }),
                        use_container_width=True
                    )
                else:
                    st.warning("⚠️ No hay datos para mostrar")
            
            # ==================== TAB 3: PREDICCIÓN ====================
            with tab3:
                st.markdown('<p class="sub-header">Predicción de Ventas</p>', unsafe_allow_html=True)
                
                if st.session_state.db_disponible:
                    # Predicción con BD
                    df_ventas_mensuales = st.session_state.db.obtener_ventas_mensuales_totales()
                    
                    if len(df_ventas_mensuales) > 0:
                        st.info(f"ℹ️ Usando {len(df_ventas_mensuales)} meses de datos históricos de la BD")
                        
                        predictor = PredictorVentas()
                        X, y = predictor.preparar_datos_mensuales(df_ventas_mensuales)
                        
                        col1, col2 = st.columns(2)
                        with col1:
                            modelo_seleccionado = st.selectbox(
                                "Modelo de Predicción",
                                ["Automático (Ensemble)", "Regresión Lineal", "Regresión Polinomial", 
                                 "Promedio Móvil", "Tendencia Exponencial"]
                            )
                        with col2:
                            meses_pred = st.number_input("Meses a predecir", min_value=1, max_value=6, value=1)
                        
                        if modelo_seleccionado == "Automático (Ensemble)":
                            resultado = seleccionar_mejor_modelo(X, y, meses_pred)
                        elif modelo_seleccionado == "Regresión Lineal":
                            resultado = predictor.predecir_regresion_lineal(X, y, meses_pred)
                        elif modelo_seleccionado == "Regresión Polinomial":
                            resultado = predictor.predecir_regresion_polinomial(X, y, grado=2, meses_adelante=meses_pred)
                        elif modelo_seleccionado == "Promedio Móvil":
                            resultado = predictor.predecir_promedio_movil(y, ventana=min(3, len(y)), meses_adelante=meses_pred)
                        else:
                            resultado = predictor.predecir_tendencia_exponencial(X, y, meses_pred)
                        
                        # Mostrar predicciones
                        st.markdown("### 📈 Resultados de la Predicción")
                        
                        for i, pred in enumerate(resultado['predicciones'], start=1):
                            col1, col2, col3 = st.columns(3)
                            with col1:
                                st.metric(f"🔮 Mes +{i}", formatear_moneda(pred))
                            with col2:
                                st.metric("📉 Mínimo", formatear_moneda(resultado['intervalo_inferior'][i-1]))
                            with col3:
                                st.metric("📈 Máximo", formatear_moneda(resultado['intervalo_superior'][i-1]))
                        
                        # Gráfico de predicción
                        graph_gen = st.session_state.graph_gen
                        
                        # Crear DataFrame para histórico
                        df_historico = pd.DataFrame({
                            'Mes': list(range(1, len(y)+1)),
                            'Ventas': y
                        })
                        
                        # Crear DataFrame para predicción
                        df_prediccion = pd.DataFrame({
                            'Mes': list(range(len(y)+1, len(y)+meses_pred+1)),
                            'Ventas': resultado['predicciones']
                        })
                        
                        fig_pred = graph_gen.grafico_lineas_tendencia(
                            df=df_historico,
                            x_col='Mes',
                            y_col='Ventas',
                            titulo=f'Predicción con {resultado["modelo"]}',
                            mostrar_prediccion=True,
                            prediccion_data=df_prediccion
                        )
                        
                        st.plotly_chart(fig_pred, use_container_width=True)
                        
                        # Guardar info de predicción para PDF
                        st.session_state.info_prediccion = {
                            'modelo': resultado['modelo'],
                            'prediccion': resultado['predicciones'][0],
                            'min': resultado['intervalo_inferior'][0],
                            'max': resultado['intervalo_superior'][0],
                            'meses_historicos': len(df_ventas_mensuales),
                            'r2': resultado.get('r2', 'N/A'),
                            'predicciones_detalle': [
                                {
                                    'mes': i,
                                    'valor': resultado['predicciones'][i-1],
                                    'min': resultado['intervalo_inferior'][i-1],
                                    'max': resultado['intervalo_superior'][i-1]
                                }
                                for i in range(1, meses_pred + 1)
                            ],
                            'fig_prediccion': fig_pred
                        }
                        
                        # Información del modelo
                        r2_score = resultado.get('r2', None)
                        if r2_score is not None:
                            st.info(f"""
                            📊 **Modelo:** {resultado['modelo']}  
                            📈 **R² (bondad de ajuste):** {r2_score:.4f}  
                            ℹ️ Basado en {len(df_ventas_mensuales)} meses de datos históricos
                            """)
                        else:
                            st.info(f"""
                            📊 **Modelo:** {resultado['modelo']}  
                            ℹ️ Basado en {len(df_ventas_mensuales)} meses de datos históricos
                            """)
                    else:
                        st.warning("⚠️ No hay datos históricos en la BD. Agrega meses primero desde la barra lateral.")
                        st.session_state.info_prediccion = None
                else:
                    st.info("ℹ️ Base de datos no disponible. Predicción avanzada deshabilitada.")
                    st.markdown("""
                    Para usar predicciones avanzadas:
                    1. Asegúrate de que la base de datos esté disponible
                    2. Carga varios meses de datos históricos
                    3. El sistema usará múltiples modelos para predicciones precisas
                    """)
                    st.session_state.info_prediccion = None
            
            # ==================== TAB 4: GESTIÓN BD ====================
            if st.session_state.db_disponible:
                with tab4:
                    st.markdown('<p class="sub-header">Gestión de Base de Datos</p>', unsafe_allow_html=True)
                    
                    # Estadísticas generales
                    stats = st.session_state.db.obtener_estadisticas_generales()
                    
                    col1, col2, col3, col4 = st.columns(4)
                    with col1:
                        st.metric("📅 Meses Registrados", stats['total_meses'])
                    with col2:
                        st.metric("💰 Ventas Acumuladas", formatear_moneda(stats['ventas_totales']))
                    with col3:
                        st.metric("📊 Promedio Mensual", formatear_moneda(stats['promedio_mensual']))
                    with col4:
                        st.metric("📈 Total Días", stats['total_dias'])
                    
                    if stats['mejor_mes']:
                        st.success(f"🏆 Mejor mes: {stats['mejor_mes'][0].title()} {stats['mejor_mes'][1]} con {formatear_moneda(stats['mejor_mes'][2])}")
                    
                    st.markdown("---")
                    
                    # Meses disponibles
                    meses_df = st.session_state.db.obtener_meses_disponibles()
                    
                    if len(meses_df) > 0:
                        st.markdown("### 📋 Meses en la Base de Datos")
                        
                        # Formatear DataFrame
                        meses_display = meses_df.copy()
                        meses_display['ventas_totales'] = meses_display['ventas_totales'].apply(
                            lambda x: formatear_moneda(x) if pd.notna(x) else "N/A"
                        )
                        meses_display['promedio_diario'] = meses_display['promedio_diario'].apply(
                            lambda x: formatear_moneda(x) if pd.notna(x) else "N/A"
                        )
                        
                        st.dataframe(meses_display, use_container_width=True)
                        
                        # Eliminar mes
                        st.markdown("### 🗑️ Eliminar Mes")
                        col1, col2 = st.columns([2, 1])
                        
                        with col1:
                            mes_eliminar = st.selectbox(
                                "Selecciona mes a eliminar",
                                options=meses_df['id'].tolist(),
                                format_func=lambda x: f"{meses_df[meses_df['id']==x]['mes'].values[0].title()} {meses_df[meses_df['id']==x]['ano'].values[0]}"
                            )
                        
                        with col2:
                            st.write("")
                            st.write("")
                            if st.button("🗑️ Eliminar", type="secondary", use_container_width=True):
                                exito, mensaje = st.session_state.db.eliminar_mes(mes_eliminar)
                                if exito:
                                    st.success(mensaje)
                                    st.rerun()
                                else:
                                    st.error(mensaje)
                    else:
                        st.info("ℹ️ No hay meses registrados. Carga datos desde la barra lateral.")
            
            # ==================== TAB PDF ====================
            tab_pdf = tab5 if st.session_state.db_disponible else tab4
            with tab_pdf:
                st.markdown('<p class="sub-header">Generar Reporte PDF</p>', unsafe_allow_html=True)
                
                st.markdown("""
                El reporte incluirá:
                - ✅ Gráfico de barras (ventas vs promedio)
                - ✅ Tabla detallada de ventas vs promedio
                - ✅ Gráfico de pastel (aporte porcentual) - MÁS GRANDE
                - ✅ Ranking compacto de locales
                - ✅ Tabla completa de aportes
                - ✅ Predicción con gráfico (si hay datos en BD)
                - ✅ Diseño profesional con mejor legibilidad
                """)
                
                if st.button("📄 Generar Reporte PDF", type="primary", use_container_width=True):
                    with st.spinner('🔄 Generando reporte PDF... Esto puede tomar unos segundos.'):
                        try:
                            # Preparar datos
                            df_promedio, promedio = analisis_ventas_vs_promedio(df)
                            df_aporte, _ = analisis_aporte_porcentual(df)
                            
                            graph_gen = st.session_state.graph_gen
                            
                            # Generar gráficos
                            fig_barras = graph_gen.grafico_barras_comparativo(
                                df=df_promedio,
                                x_col='Local',
                                y_col='Ventas',
                                promedio=promedio,
                                titulo="Ventas por Local vs Promedio"
                            )
                            
                            fig_pastel = graph_gen.grafico_pastel(
                                df=df_aporte,
                                values_col='Ventas',
                                names_col='Local',
                                titulo='Distribución de Ventas por Local'
                            )
                            
                            # Lista de figuras
                            figuras = [fig_barras, fig_pastel]
                            
                            # Agregar figura de predicción si existe
                            info_pred = st.session_state.get('info_prediccion', None)
                            if info_pred and 'fig_prediccion' in info_pred:
                                figuras.append(info_pred['fig_prediccion'])
                            
                            # Generar PDF usando el módulo pdf_generator
                            output_path = generar_reporte_pdf(
                                titulo="CaravanaBI - Reporte de Análisis de Ventas",
                                figuras=figuras,
                                df_ventas_promedio=df_promedio,
                                df_aporte=df_aporte,
                                info_prediccion=info_pred
                            )
                            
                            # Leer el archivo generado
                            with open(output_path, 'rb') as f:
                                pdf_bytes = f.read()
                            
                            st.success("✅ Reporte generado exitosamente")
                            
                            # Botón de descarga
                            st.download_button(
                                label="⬇️ Descargar Reporte PDF",
                                data=pdf_bytes,
                                file_name=f"Reporte_CaravanaBI_{datetime.now().strftime('%Y%m%d_%H%M')}.pdf",
                                mime="application/pdf",
                                use_container_width=True
                            )
                            
                            Logger.info(f"PDF generado: {output_path}")
                            
                        except Exception as e:
                            st.error(f"❌ Error al generar PDF: {str(e)}")
                            Logger.error(f"Error generando PDF: {str(e)}")
                            st.info("💡 Asegúrate de que kaleido esté instalado correctamente")
    
    else:
        # Sin archivo cargado
        st.info("👈 Carga un archivo Excel desde la barra lateral para comenzar")
        
        col1, col2 = st.columns(2)
        
        with col1:
            st.markdown("### 📖 Instrucciones")
            st.markdown("""
            1. **Carga tu Excel** con ventas mensuales
            2. **Guarda en BD** (opcional) para predicciones mejoradas
            3. **Explora análisis** en las pestañas
            4. **Genera PDF** con los resultados
            
            **Funcionalidades principales:**
            - 📊 Análisis de ventas por local
            - 🔮 Predicciones con IA
            - 📈 Análisis de tendencias
            - 📄 Reportes profesionales en PDF
            """)
        
        with col2:
            st.markdown("### 🎯 Ventajas con Base de Datos")
            st.markdown("""
            **Con la BD activada:**
            - ✅ Predicciones con múltiples modelos
            - ✅ Análisis de estacionalidad
            - ✅ Mejor precisión con más datos
            - ✅ Comparativas entre meses
            - ✅ Tendencias a largo plazo
            
            **Sin BD:**
            - ℹ️ Análisis del archivo actual
            - ℹ️ Gráficos y métricas básicas
            - ℹ️ Generación de reportes
            """)


if __name__ == "__main__":
    main()