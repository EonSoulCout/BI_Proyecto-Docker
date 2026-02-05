\# 📊 CaravanaBI - Sistema de Análisis de Ventas



Sistema de Business Intelligence para \*\*Caravana Fast Food\*\*, cadena ecuatoriana de comida rápida en Quito, Ecuador.



\## 🎯 Características Principales



\- 📊 \*\*Análisis de Ventas vs Promedio\*\*: Comparación de rendimiento de 10 locales

\- 🥧 \*\*Aporte Porcentual por Local\*\*: Visualización de contribución de cada sucursal

\- 🔮 \*\*Predicciones con IA\*\*: 

&nbsp; - Regresión Lineal

&nbsp; - Regresión Polinomial

&nbsp; - Promedio Móvil

&nbsp; - Tendencia Exponencial

&nbsp; - Modelo Ensemble (combinado)

\- 📄 \*\*Reportes PDF Profesionales\*\*: Generación automática con gráficos

\- 🗄️ \*\*Base de Datos SQLite\*\*: Almacenamiento histórico mensual

\- 📈 \*\*Análisis de Tendencias\*\*: Patrones y estacionalidad



\## 🛠️ Tecnologías Utilizadas



\- \*\*Framework\*\*: Streamlit 1.31.0

\- \*\*Lenguaje\*\*: Python 3.11

\- \*\*Base de Datos\*\*: SQLite / Azure SQL

\- \*\*Visualización\*\*: Plotly, Matplotlib, Seaborn

\- \*\*Machine Learning\*\*: Scikit-learn

\- \*\*Generación PDF\*\*: ReportLab

\- \*\*Procesamiento Datos\*\*: Pandas, NumPy

\- \*\*Contenedores\*\*: Docker



\## 🚀 Instalación y Uso



\### Opción 1: Docker (Recomendado)

```bash

docker-compose up -d

```

Acceder en: http://localhost:8501



\### Opción 2: Instalación Local

```bash

pip install -r requirements.txt

streamlit run app/main.py

```



\## 📁 Estructura del Proyecto

```

C\_BI/

├── app/

│   ├── main.py                 # Aplicación Streamlit principal

│   ├── data\_processor.py       # Procesamiento y limpieza de datos

│   ├── database.py             # Gestión de base de datos SQLite

│   ├── predictor.py            # Modelos predictivos (ML)

│   ├── graph\_generator.py      # Generación de gráficos Plotly

│   ├── pdf\_generator.py        # Creación de reportes PDF

│   └── utils.py                # Utilidades y funciones auxiliares

├── data/                       # Base de datos SQLite

├── output/                     # Reportes PDF generados

├── temp/                       # Archivos temporales

├── docker-compose.yml          # Configuración Docker Compose

├── Dockerfile                  # Imagen Docker

├── requirements.txt            # Dependencias Python

└── README.md

```



\## 📊 Funcionalidades del Sistema



\### 1. Análisis de Ventas vs Promedio

\- Carga de archivo Excel con ventas diarias

\- Cálculo automático de promedio entre 10 locales

\- Gráfico de barras comparativo

\- Tabla detallada con diferencias y porcentajes

\- Indicadores visuales (verde: sobre promedio, rojo: bajo promedio)



\### 2. Aporte Porcentual por Local

\- Gráfico de pastel interactivo

\- Ranking de locales por ventas

\- Tabla con porcentajes y acumulados

\- Identificación de locales más rentables



\### 3. Predicción de Ventas

\- Selección de modelo predictivo

\- Predicción de 1-6 meses adelante

\- Intervalo de confianza (mínimo-máximo)

\- Gráfico de tendencia histórica + proyección

\- Métricas de precisión (R²)



\### 4. Gestión de Base de Datos

\- Almacenamiento de meses históricos

\- Estadísticas generales

\- Eliminación de meses

\- Exportación de datos combinados



\### 5. Generación de Reportes PDF

\- Diseño profesional

\- Gráficos de alta resolución

\- Tablas formateadas

\- Información de predicciones

\- Descarga inmediata



\## 🏗️ Arquitectura



\- \*\*Patrón\*\*: MVC (Model-View-Controller)

\- \*\*Clases principales\*\*: DataProcessor, VentasDatabase, PredictorVentas, GraphGenerator, PDFGenerator

\- \*\*Base de Datos\*\*: 3 tablas (meses, ventas\_diarias, resumen\_mensual)



\## 📈 Casos de Uso Implementados



1\. Análisis de ventas por sucursal vs promedio

2\. Visualización de aporte porcentual por local

3\. Predicción de ventas del siguiente mes

4\. Gestión de datos históricos mensuales

5\. Generación de reportes ejecutivos en PDF



\## 👨‍💻 Desarrollo



\*\*Proyecto académico\*\* - Sistema de Información Gerencial



\*\*Empresa\*\*: Caravana Fast Food  

\*\*Ubicación\*\*: Centro Histórico, Quito, Ecuador  

\*\*Año\*\*: 2024-2025



\## 📄 Licencia



MIT License

