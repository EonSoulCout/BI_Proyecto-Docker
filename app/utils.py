"""
Módulo de utilidades para CaravanaBI
Contiene funciones auxiliares y de ayuda general
"""

import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from typing import Dict, List, Tuple, Optional

def formatear_moneda(valor: float) -> str:
    """
    Formatea un valor numérico como moneda
    
    Args:
        valor: Valor numérico
        
    Returns:
        String formateado como moneda
    """
    return f"${valor:,.2f}"

def formatear_porcentaje(valor: float, decimales: int = 2) -> str:
    """
    Formatea un valor numérico como porcentaje
    
    Args:
        valor: Valor numérico
        decimales: Número de decimales
        
    Returns:
        String formateado como porcentaje
    """
    return f"{valor:.{decimales}f}%"

def calcular_crecimiento(valor_actual: float, valor_anterior: float) -> Tuple[float, float]:
    """
    Calcula el crecimiento absoluto y porcentual
    
    Args:
        valor_actual: Valor actual
        valor_anterior: Valor anterior
        
    Returns:
        Tuple con (crecimiento_absoluto, crecimiento_porcentual)
    """
    crecimiento_absoluto = valor_actual - valor_anterior
    
    if valor_anterior != 0:
        crecimiento_porcentual = (crecimiento_absoluto / valor_anterior) * 100
    else:
        crecimiento_porcentual = 0
    
    return crecimiento_absoluto, crecimiento_porcentual

def validar_rango_fechas(fecha_inicio: datetime, fecha_fin: datetime) -> bool:
    """
    Valida que un rango de fechas sea válido
    
    Args:
        fecha_inicio: Fecha de inicio
        fecha_fin: Fecha de fin
        
    Returns:
        True si el rango es válido, False en caso contrario
    """
    return fecha_inicio <= fecha_fin

def generar_rango_fechas(fecha_inicio: datetime, fecha_fin: datetime) -> List[datetime]:
    """
    Genera una lista de fechas entre dos fechas
    
    Args:
        fecha_inicio: Fecha de inicio
        fecha_fin: Fecha de fin
        
    Returns:
        Lista de fechas
    """
    fechas = []
    fecha_actual = fecha_inicio
    
    while fecha_actual <= fecha_fin:
        fechas.append(fecha_actual)
        fecha_actual += timedelta(days=1)
    
    return fechas

def detectar_outliers(serie: pd.Series, metodo: str = 'iqr', umbral: float = 1.5) -> pd.Series:
    """
    Detecta outliers en una serie de datos
    
    Args:
        serie: Serie de pandas
        metodo: 'iqr' (rango intercuartílico) o 'zscore'
        umbral: Umbral para detección
        
    Returns:
        Serie booleana indicando outliers
    """
    if metodo == 'iqr':
        Q1 = serie.quantile(0.25)
        Q3 = serie.quantile(0.75)
        IQR = Q3 - Q1
        limite_inferior = Q1 - umbral * IQR
        limite_superior = Q3 + umbral * IQR
        return (serie < limite_inferior) | (serie > limite_superior)
    
    elif metodo == 'zscore':
        z_scores = np.abs((serie - serie.mean()) / serie.std())
        return z_scores > umbral
    
    else:
        raise ValueError(f"Método '{metodo}' no soportado")

def calcular_estadisticas_basicas(serie: pd.Series) -> Dict:
    """
    Calcula estadísticas básicas de una serie
    
    Args:
        serie: Serie de pandas
        
    Returns:
        Diccionario con estadísticas
    """
    return {
        'media': serie.mean(),
        'mediana': serie.median(),
        'desviacion_std': serie.std(),
        'minimo': serie.min(),
        'maximo': serie.max(),
        'q1': serie.quantile(0.25),
        'q3': serie.quantile(0.75),
        'suma': serie.sum(),
        'conteo': len(serie)
    }

def agrupar_por_periodo(df: pd.DataFrame, columna_fecha: str, periodo: str) -> pd.DataFrame:
    """
    Agrupa un DataFrame por período temporal
    
    Args:
        df: DataFrame
        columna_fecha: Nombre de la columna de fecha
        periodo: 'D' (día), 'W' (semana), 'M' (mes), 'Q' (trimestre), 'Y' (año)
        
    Returns:
        DataFrame agrupado
    """
    df = df.copy()
    df[columna_fecha] = pd.to_datetime(df[columna_fecha])
    df.set_index(columna_fecha, inplace=True)
    
    df_agrupado = df.resample(periodo).sum()
    df_agrupado.reset_index(inplace=True)
    
    return df_agrupado

def calcular_promedio_movil(serie: pd.Series, ventana: int) -> pd.Series:
    """
    Calcula el promedio móvil de una serie
    
    Args:
        serie: Serie de datos
        ventana: Tamaño de la ventana
        
    Returns:
        Serie con promedios móviles
    """
    return serie.rolling(window=ventana).mean()

def normalizar_datos(serie: pd.Series, metodo: str = 'minmax') -> pd.Series:
    """
    Normaliza una serie de datos
    
    Args:
        serie: Serie de datos
        metodo: 'minmax' o 'zscore'
        
    Returns:
        Serie normalizada
    """
    if metodo == 'minmax':
        return (serie - serie.min()) / (serie.max() - serie.min())
    elif metodo == 'zscore':
        return (serie - serie.mean()) / serie.std()
    else:
        raise ValueError(f"Método '{metodo}' no soportado")

def convertir_a_dict_json_safe(df: pd.DataFrame) -> Dict:
    """
    Convierte un DataFrame a diccionario JSON-safe
    
    Args:
        df: DataFrame de pandas
        
    Returns:
        Diccionario compatible con JSON
    """
    # Convertir fechas a string
    df = df.copy()
    for col in df.select_dtypes(include=['datetime64']).columns:
        df[col] = df[col].astype(str)
    
    # Convertir NaN a None
    df = df.where(pd.notna(df), None)
    
    return df.to_dict(orient='records')

def crear_tabla_resumen(datos: Dict[str, float], titulo: str = "Resumen") -> str:
    """
    Crea una tabla de resumen en formato texto
    
    Args:
        datos: Diccionario con los datos
        titulo: Título de la tabla
        
    Returns:
        String con la tabla formateada
    """
    lineas = [f"\n{'='*50}", f"{titulo:^50}", f"{'='*50}"]
    
    for clave, valor in datos.items():
        if isinstance(valor, (int, float)):
            lineas.append(f"{clave:<30} {valor:>15,.2f}")
        else:
            lineas.append(f"{clave:<30} {str(valor):>15}")
    
    lineas.append(f"{'='*50}\n")
    
    return "\n".join(lineas)

def validar_dataframe(df: pd.DataFrame, columnas_requeridas: List[str]) -> Tuple[bool, List[str]]:
    """
    Valida que un DataFrame tenga las columnas requeridas
    
    Args:
        df: DataFrame a validar
        columnas_requeridas: Lista de columnas que deben existir
        
    Returns:
        Tuple con (es_válido, columnas_faltantes)
    """
    columnas_faltantes = [col for col in columnas_requeridas if col not in df.columns]
    return len(columnas_faltantes) == 0, columnas_faltantes

def calcular_metricas_rendimiento(ventas: pd.Series, meta: float) -> Dict:
    """
    Calcula métricas de rendimiento contra una meta
    
    Args:
        ventas: Serie con las ventas
        meta: Meta objetivo
        
    Returns:
        Diccionario con métricas
    """
    total_ventas = ventas.sum()
    promedio_ventas = ventas.mean()
    dias_sobre_meta = (ventas >= meta).sum()
    dias_totales = len(ventas)
    porcentaje_cumplimiento = (total_ventas / (meta * dias_totales)) * 100 if meta > 0 else 0
    
    return {
        'total_ventas': total_ventas,
        'promedio_ventas': promedio_ventas,
        'meta_diaria': meta,
        'dias_sobre_meta': dias_sobre_meta,
        'dias_totales': dias_totales,
        'porcentaje_dias_cumplidos': (dias_sobre_meta / dias_totales) * 100 if dias_totales > 0 else 0,
        'porcentaje_cumplimiento_total': porcentaje_cumplimiento
    }

def generar_nombre_archivo(prefijo: str, extension: str = 'pdf') -> str:
    """
    Genera un nombre de archivo único con timestamp
    
    Args:
        prefijo: Prefijo del nombre
        extension: Extensión del archivo
        
    Returns:
        Nombre de archivo único
    """
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    return f"{prefijo}_{timestamp}.{extension}"

def calcular_variacion_periodo(
    df: pd.DataFrame,
    columna_valor: str,
    columna_periodo: str,
    num_periodos: int = 1
) -> pd.DataFrame:
    """
    Calcula la variación entre períodos
    
    Args:
        df: DataFrame con los datos
        columna_valor: Columna con los valores
        columna_periodo: Columna con los períodos
        num_periodos: Número de períodos hacia atrás para comparar
        
    Returns:
        DataFrame con variaciones calculadas
    """
    df = df.copy()
    df = df.sort_values(columna_periodo)
    
    df['valor_anterior'] = df[columna_valor].shift(num_periodos)
    df['variacion_absoluta'] = df[columna_valor] - df['valor_anterior']
    df['variacion_porcentual'] = (df['variacion_absoluta'] / df['valor_anterior']) * 100
    
    return df

def clasificar_rendimiento(valor: float, promedio: float, desviacion: float) -> str:
    """
    Clasifica el rendimiento en categorías
    
    Args:
        valor: Valor a clasificar
        promedio: Promedio de referencia
        desviacion: Desviación estándar
        
    Returns:
        Categoría: 'Excelente', 'Bueno', 'Promedio', 'Bajo', 'Muy Bajo'
    """
    if valor >= promedio + desviacion:
        return 'Excelente'
    elif valor >= promedio + (desviacion / 2):
        return 'Bueno'
    elif valor >= promedio - (desviacion / 2):
        return 'Promedio'
    elif valor >= promedio - desviacion:
        return 'Bajo'
    else:
        return 'Muy Bajo'

def generar_color_gradiente(valor: float, min_val: float, max_val: float) -> str:
    """
    Genera un color en gradiente basado en un valor
    
    Args:
        valor: Valor actual
        min_val: Valor mínimo
        max_val: Valor máximo
        
    Returns:
        Color en formato hexadecimal
    """
    # Normalizar valor entre 0 y 1
    if max_val == min_val:
        norm = 0.5
    else:
        norm = (valor - min_val) / (max_val - min_val)
    
    # Rojo (bajo) a Verde (alto)
    if norm < 0.5:
        # Rojo a Amarillo
        r = 255
        g = int(255 * (norm * 2))
        b = 0
    else:
        # Amarillo a Verde
        r = int(255 * (1 - (norm - 0.5) * 2))
        g = 255
        b = 0
    
    return f'#{r:02x}{g:02x}{b:02x}'

class Logger:
    """Clase simple para logging"""
    
    @staticmethod
    def info(mensaje: str):
        print(f"[INFO] {datetime.now().strftime('%Y-%m-%d %H:%M:%S')} - {mensaje}")
    
    @staticmethod
    def error(mensaje: str):
        print(f"[ERROR] {datetime.now().strftime('%Y-%m-%d %H:%M:%S')} - {mensaje}")
    
    @staticmethod
    def warning(mensaje: str):
        print(f"[WARNING] {datetime.now().strftime('%Y-%m-%d %H:%M:%S')} - {mensaje}")