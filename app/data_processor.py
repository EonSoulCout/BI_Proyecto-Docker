"""
Módulo de procesamiento de datos para CaravanaBI
Contiene funciones para limpiar, validar y transformar datos de ventas
"""

import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from typing import Tuple, Dict, List, Optional

class DataProcessor:
    """Clase para procesar y validar datos de ventas"""
    
    def __init__(self):
        self.df = None
        self.locales_cols = []
        self.fecha_inicio = None
        self.fecha_fin = None
    
    def cargar_datos(self, df: pd.DataFrame) -> Tuple[bool, str]:
        """
        Carga y valida el DataFrame
        
        Args:
            df: DataFrame con los datos de ventas
            
        Returns:
            Tuple con (éxito: bool, mensaje: str)
        """
        try:
            # Validar columnas requeridas
            if 'FECHA' not in df.columns:
                return False, "Falta la columna 'FECHA'"
            
            if 'TOTAL' not in df.columns:
                return False, "Falta la columna 'TOTAL'"
            
            # Identificar columnas de locales
            self.locales_cols = [col for col in df.columns if col.startswith('LOCAL')]
            
            if len(self.locales_cols) == 0:
                return False, "No se encontraron columnas de locales (LOCAL 1, LOCAL 2, etc.)"
            
            # Convertir fechas
            df['FECHA'] = pd.to_datetime(df['FECHA'], errors='coerce')
            
            # Eliminar filas inválidas
            df = df[df['FECHA'].notna()]
            df = df[~df['FECHA'].astype(str).str.contains('TOTAL', case=False, na=False)]
            
            # Convertir columnas numéricas
            for col in self.locales_cols + ['TOTAL']:
                df[col] = pd.to_numeric(df[col], errors='coerce').fillna(0)
            
            # Eliminar filas con todas las ventas en 0
            mask = (df[self.locales_cols].sum(axis=1) > 0)
            df = df[mask]
            
            if len(df) == 0:
                return False, "No hay datos válidos después de la limpieza"
            
            self.df = df.copy()
            self.fecha_inicio = df['FECHA'].min()
            self.fecha_fin = df['FECHA'].max()
            
            return True, f"Datos cargados correctamente: {len(df)} registros, {len(self.locales_cols)} locales"
            
        except Exception as e:
            return False, f"Error al procesar datos: {str(e)}"
    
    def obtener_resumen(self) -> Dict:
        """Obtiene un resumen de los datos cargados"""
        if self.df is None:
            return {}
        
        return {
            'total_registros': len(self.df),
            'total_locales': len(self.locales_cols),
            'fecha_inicio': self.fecha_inicio,
            'fecha_fin': self.fecha_fin,
            'dias_totales': (self.fecha_fin - self.fecha_inicio).days + 1,
            'ventas_totales': self.df['TOTAL'].sum(),
            'promedio_diario': self.df['TOTAL'].mean(),
            'mejor_dia': self.df.loc[self.df['TOTAL'].idxmax(), 'FECHA'],
            'mejor_dia_ventas': self.df['TOTAL'].max()
        }
    
    def ventas_por_local(self) -> pd.DataFrame:
        """Calcula ventas totales por local"""
        if self.df is None:
            return pd.DataFrame()
        
        ventas = {}
        for col in self.locales_cols:
            ventas[col] = self.df[col].sum()
        
        df_ventas = pd.DataFrame(list(ventas.items()), columns=['Local', 'Ventas'])
        df_ventas = df_ventas.sort_values('Ventas', ascending=False)
        
        return df_ventas
    
    def ventas_por_periodo(self, periodo: str = 'D') -> pd.DataFrame:
        """
        Agrupa ventas por período
        
        Args:
            periodo: 'D' (diario), 'W' (semanal), 'M' (mensual)
        """
        if self.df is None:
            return pd.DataFrame()
        
        df_periodo = self.df.copy()
        df_periodo.set_index('FECHA', inplace=True)
        
        # Agrupar por período
        df_agrupado = df_periodo[self.locales_cols + ['TOTAL']].resample(periodo).sum()
        df_agrupado.reset_index(inplace=True)
        
        return df_agrupado
    
    def comparar_locales(self) -> pd.DataFrame:
        """Compara el rendimiento de todos los locales"""
        if self.df is None:
            return pd.DataFrame()
        
        comparacion = []
        
        for col in self.locales_cols:
            datos_local = {
                'Local': col,
                'Ventas_Totales': self.df[col].sum(),
                'Ventas_Promedio': self.df[col].mean(),
                'Ventas_Max': self.df[col].max(),
                'Ventas_Min': self.df[col].min(),
                'Dias_Activos': (self.df[col] > 0).sum(),
                'Desviacion_Std': self.df[col].std()
            }
            comparacion.append(datos_local)
        
        df_comparacion = pd.DataFrame(comparacion)
        df_comparacion = df_comparacion.sort_values('Ventas_Totales', ascending=False)
        
        return df_comparacion
    
    def analizar_tendencia(self) -> Dict:
        """Analiza la tendencia general de ventas"""
        if self.df is None:
            return {}
        
        # Dividir datos en dos mitades
        punto_medio = len(self.df) // 2
        primera_mitad = self.df.iloc[:punto_medio]['TOTAL'].mean()
        segunda_mitad = self.df.iloc[punto_medio:]['TOTAL'].mean()
        
        cambio = segunda_mitad - primera_mitad
        cambio_porcentual = (cambio / primera_mitad) * 100 if primera_mitad > 0 else 0
        
        tendencia = "crecimiento" if cambio > 0 else "decrecimiento" if cambio < 0 else "estable"
        
        return {
            'tendencia': tendencia,
            'cambio_absoluto': cambio,
            'cambio_porcentual': cambio_porcentual,
            'promedio_primera_mitad': primera_mitad,
            'promedio_segunda_mitad': segunda_mitad
        }
    
    def detectar_anomalias(self, umbral: float = 2.0) -> pd.DataFrame:
        """
        Detecta días con ventas anómalas (muy altas o muy bajas)
        
        Args:
            umbral: Número de desviaciones estándar para considerar anomalía
        """
        if self.df is None:
            return pd.DataFrame()
        
        media = self.df['TOTAL'].mean()
        std = self.df['TOTAL'].std()
        
        limite_superior = media + (umbral * std)
        limite_inferior = media - (umbral * std)
        
        anomalias = self.df[
            (self.df['TOTAL'] > limite_superior) | 
            (self.df['TOTAL'] < limite_inferior)
        ].copy()
        
        anomalias['Tipo'] = anomalias['TOTAL'].apply(
            lambda x: 'Ventas Altas' if x > limite_superior else 'Ventas Bajas'
        )
        
        return anomalias[['FECHA', 'TOTAL', 'Tipo']]
    
    def calcular_crecimiento_mensual(self) -> pd.DataFrame:
        """Calcula el crecimiento mes a mes"""
        if self.df is None:
            return pd.DataFrame()
        
        df_mensual = self.ventas_por_periodo('M')
        
        if len(df_mensual) < 2:
            return pd.DataFrame()
        
        df_mensual['Crecimiento'] = df_mensual['TOTAL'].diff()
        df_mensual['Crecimiento_Porcentual'] = df_mensual['TOTAL'].pct_change() * 100
        
        return df_mensual
    
    def top_bottom_dias(self, n: int = 5) -> Tuple[pd.DataFrame, pd.DataFrame]:
        """
        Obtiene los mejores y peores días de ventas
        
        Args:
            n: Número de días a retornar
        """
        if self.df is None:
            return pd.DataFrame(), pd.DataFrame()
        
        top_dias = self.df.nlargest(n, 'TOTAL')[['FECHA', 'TOTAL']].copy()
        bottom_dias = self.df.nsmallest(n, 'TOTAL')[['FECHA', 'TOTAL']].copy()
        
        return top_dias, bottom_dias
    
    def dias_sobre_meta(self, meta: float) -> Dict:
        """
        Analiza cuántos días se superó una meta específica
        
        Args:
            meta: Meta de ventas diarias
        """
        if self.df is None:
            return {}
        
        dias_sobre_meta = (self.df['TOTAL'] >= meta).sum()
        dias_bajo_meta = (self.df['TOTAL'] < meta).sum()
        porcentaje_cumplimiento = (dias_sobre_meta / len(self.df)) * 100
        
        return {
            'meta': meta,
            'dias_sobre_meta': dias_sobre_meta,
            'dias_bajo_meta': dias_bajo_meta,
            'total_dias': len(self.df),
            'porcentaje_cumplimiento': porcentaje_cumplimiento
        }


def validar_formato_excel(df: pd.DataFrame) -> Tuple[bool, List[str]]:
    """
    Valida que el Excel tenga el formato correcto
    
    Returns:
        Tuple con (es_válido: bool, errores: List[str])
    """
    errores = []
    
    # Validar columnas requeridas
    if 'FECHA' not in df.columns:
        errores.append("Falta la columna 'FECHA'")
    
    if 'TOTAL' not in df.columns:
        errores.append("Falta la columna 'TOTAL'")
    
    # Validar que existan columnas de locales
    locales = [col for col in df.columns if col.startswith('LOCAL')]
    if len(locales) == 0:
        errores.append("No se encontraron columnas de locales (Ej: LOCAL 1, LOCAL 2)")
    
    # Validar que haya datos
    if len(df) == 0:
        errores.append("El archivo está vacío")
    
    return len(errores) == 0, errores


def limpiar_datos(df: pd.DataFrame) -> pd.DataFrame:
    """Limpia y prepara los datos para análisis"""
    df = df.copy()
    
    # Convertir fechas
    df['FECHA'] = pd.to_datetime(df['FECHA'], errors='coerce')
    
    # Eliminar filas sin fecha
    df = df[df['FECHA'].notna()]
    
    # Eliminar fila de totales si existe
    df = df[~df['FECHA'].astype(str).str.contains('TOTAL', case=False, na=False)]
    
    # Identificar columnas numéricas
    locales_cols = [col for col in df.columns if col.startswith('LOCAL')]
    numeric_cols = locales_cols + ['TOTAL']
    
    # Convertir a numérico
    for col in numeric_cols:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors='coerce').fillna(0)
    
    # Ordenar por fecha
    df = df.sort_values('FECHA').reset_index(drop=True)
    
    return df