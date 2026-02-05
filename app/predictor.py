"""
Módulo de predicción de ventas para CaravanaBI
Implementa múltiples modelos matemáticos para predicciones precisas
"""

import pandas as pd
import numpy as np
from sklearn.linear_model import LinearRegression
from sklearn.preprocessing import PolynomialFeatures
from typing import Dict, Tuple, Optional
import warnings
warnings.filterwarnings('ignore')

class PredictorVentas:
    """Clase para generar predicciones de ventas usando múltiples modelos"""
    
    def __init__(self):
        self.modelo_regresion = LinearRegression()
        self.modelo_polinomial = None
        self.poly_features = None
    
    def preparar_datos_mensuales(self, df_ventas_mensuales: pd.DataFrame) -> Tuple[np.ndarray, np.ndarray]:
        """
        Prepara los datos mensuales para el modelo
        
        Args:
            df_ventas_mensuales: DataFrame con columnas 'mes_num' y 'ventas_totales'
            
        Returns:
            X, y para entrenamiento
        """
        if 'mes_num' not in df_ventas_mensuales.columns:
            # Crear numeración secuencial
            df_ventas_mensuales = df_ventas_mensuales.sort_values('fecha_carga').reset_index(drop=True)
            df_ventas_mensuales['mes_num'] = range(1, len(df_ventas_mensuales) + 1)
        
        X = df_ventas_mensuales['mes_num'].values.reshape(-1, 1)
        y = df_ventas_mensuales['ventas_totales'].values
        
        return X, y
    
    def predecir_regresion_lineal(self, X: np.ndarray, y: np.ndarray, meses_adelante: int = 1) -> Dict:
        """
        Predicción usando regresión lineal simple
        
        Args:
            X: Meses (variable independiente)
            y: Ventas (variable dependiente)
            meses_adelante: Número de meses a predecir
            
        Returns:
            Diccionario con predicciones y métricas
        """
        # Entrenar modelo
        self.modelo_regresion.fit(X, y)
        
        # Predecir
        ultimo_mes = X.max()
        predicciones = []
        
        for i in range(1, meses_adelante + 1):
            mes_futuro = ultimo_mes + i
            pred = self.modelo_regresion.predict([[mes_futuro]])[0]
            predicciones.append(pred)
        
        # Calcular intervalo de confianza
        y_pred = self.modelo_regresion.predict(X)
        error_std = np.std(y - y_pred)
        
        # Calcular R²
        r2 = self.modelo_regresion.score(X, y)
        
        return {
            'modelo': 'Regresión Lineal',
            'predicciones': predicciones,
            'intervalo_inferior': [pred - 2*error_std for pred in predicciones],
            'intervalo_superior': [pred + 2*error_std for pred in predicciones],
            'r2': r2,
            'error_std': error_std,
            'pendiente': self.modelo_regresion.coef_[0],
            'intercepto': self.modelo_regresion.intercept_
        }
    
    def predecir_regresion_polinomial(self, X: np.ndarray, y: np.ndarray, grado: int = 2, meses_adelante: int = 1) -> Dict:
        """
        Predicción usando regresión polinomial
        
        Args:
            X: Meses
            y: Ventas
            grado: Grado del polinomio (2 = cuadrático, 3 = cúbico)
            meses_adelante: Número de meses a predecir
            
        Returns:
            Diccionario con predicciones y métricas
        """
        # Crear características polinomiales
        self.poly_features = PolynomialFeatures(degree=grado)
        X_poly = self.poly_features.fit_transform(X)
        
        # Entrenar modelo
        self.modelo_polinomial = LinearRegression()
        self.modelo_polinomial.fit(X_poly, y)
        
        # Predecir
        ultimo_mes = X.max()
        predicciones = []
        
        for i in range(1, meses_adelante + 1):
            mes_futuro = ultimo_mes + i
            X_futuro_poly = self.poly_features.transform([[mes_futuro]])
            pred = self.modelo_polinomial.predict(X_futuro_poly)[0]
            predicciones.append(pred)
        
        # Calcular intervalo de confianza
        y_pred = self.modelo_polinomial.predict(X_poly)
        error_std = np.std(y - y_pred)
        
        # Calcular R²
        r2 = self.modelo_polinomial.score(X_poly, y)
        
        return {
            'modelo': f'Regresión Polinomial (grado {grado})',
            'predicciones': predicciones,
            'intervalo_inferior': [pred - 2*error_std for pred in predicciones],
            'intervalo_superior': [pred + 2*error_std for pred in predicciones],
            'r2': r2,
            'error_std': error_std
        }
    
    def predecir_promedio_movil(self, y: np.ndarray, ventana: int = 3, meses_adelante: int = 1) -> Dict:
        """
        Predicción usando promedio móvil
        
        Args:
            y: Ventas históricas
            ventana: Tamaño de la ventana para el promedio
            meses_adelante: Número de meses a predecir
            
        Returns:
            Diccionario con predicciones
        """
        if len(y) < ventana:
            ventana = len(y)
        
        # Calcular promedio de los últimos n meses
        ultimos_valores = y[-ventana:]
        prediccion = np.mean(ultimos_valores)
        
        # Estimar variabilidad
        desv_std = np.std(ultimos_valores)
        
        predicciones = [prediccion] * meses_adelante
        
        return {
            'modelo': f'Promedio Móvil (ventana={ventana})',
            'predicciones': predicciones,
            'intervalo_inferior': [prediccion - 2*desv_std] * meses_adelante,
            'intervalo_superior': [prediccion + 2*desv_std] * meses_adelante,
            'desv_std': desv_std
        }
    
    def predecir_tendencia_exponencial(self, X: np.ndarray, y: np.ndarray, meses_adelante: int = 1) -> Dict:
        """
        Predicción usando suavizado exponencial (tendencia)
        
        Args:
            X: Meses
            y: Ventas
            meses_adelante: Número de meses a predecir
            
        Returns:
            Diccionario con predicciones
        """
        # Calcular tasa de crecimiento promedio
        if len(y) < 2:
            return self.predecir_promedio_movil(y, ventana=len(y), meses_adelante=meses_adelante)
        
        tasas_crecimiento = []
        for i in range(1, len(y)):
            if y[i-1] != 0:
                tasa = (y[i] - y[i-1]) / y[i-1]
                tasas_crecimiento.append(tasa)
        
        tasa_promedio = np.mean(tasas_crecimiento) if tasas_crecimiento else 0
        
        # Predecir aplicando la tasa de crecimiento
        ultimo_valor = y[-1]
        predicciones = []
        
        for i in range(1, meses_adelante + 1):
            pred = ultimo_valor * (1 + tasa_promedio) ** i
            predicciones.append(pred)
        
        # Intervalo basado en variabilidad de las tasas
        desv_tasas = np.std(tasas_crecimiento) if len(tasas_crecimiento) > 1 else 0.1
        
        return {
            'modelo': 'Tendencia Exponencial',
            'predicciones': predicciones,
            'intervalo_inferior': [pred * (1 - 2*desv_tasas) for pred in predicciones],
            'intervalo_superior': [pred * (1 + 2*desv_tasas) for pred in predicciones],
            'tasa_crecimiento': tasa_promedio
        }
    
    def predecir_ensemble(self, X: np.ndarray, y: np.ndarray, meses_adelante: int = 1) -> Dict:
        """
        Predicción combinando múltiples modelos (ensemble)
        
        Args:
            X: Meses
            y: Ventas
            meses_adelante: Número de meses a predecir
            
        Returns:
            Diccionario con predicción combinada
        """
        # Obtener predicciones de cada modelo
        pred_lineal = self.predecir_regresion_lineal(X, y, meses_adelante)
        pred_poli = self.predecir_regresion_polinomial(X, y, grado=2, meses_adelante=meses_adelante)
        pred_promedio = self.predecir_promedio_movil(y, ventana=min(3, len(y)), meses_adelante=meses_adelante)
        
        # Calcular pesos basados en R² (para modelos que lo tienen)
        peso_lineal = pred_lineal.get('r2', 0.5)
        peso_poli = pred_poli.get('r2', 0.3)
        peso_promedio = 0.2  # Peso fijo para promedio móvil
        
        # Normalizar pesos
        suma_pesos = peso_lineal + peso_poli + peso_promedio
        peso_lineal /= suma_pesos
        peso_poli /= suma_pesos
        peso_promedio /= suma_pesos
        
        # Combinar predicciones
        predicciones_combinadas = []
        for i in range(meses_adelante):
            pred_combined = (
                peso_lineal * pred_lineal['predicciones'][i] +
                peso_poli * pred_poli['predicciones'][i] +
                peso_promedio * pred_promedio['predicciones'][i]
            )
            predicciones_combinadas.append(pred_combined)
        
        # Intervalo conservador (el más amplio)
        intervalo_inf = []
        intervalo_sup = []
        for i in range(meses_adelante):
            inf = min(
                pred_lineal['intervalo_inferior'][i],
                pred_poli['intervalo_inferior'][i],
                pred_promedio['intervalo_inferior'][i]
            )
            sup = max(
                pred_lineal['intervalo_superior'][i],
                pred_poli['intervalo_superior'][i],
                pred_promedio['intervalo_superior'][i]
            )
            intervalo_inf.append(inf)
            intervalo_sup.append(sup)
        
        return {
            'modelo': 'Ensemble (Combinado)',
            'predicciones': predicciones_combinadas,
            'intervalo_inferior': intervalo_inf,
            'intervalo_superior': intervalo_sup,
            'pesos': {
                'lineal': peso_lineal,
                'polinomial': peso_poli,
                'promedio_movil': peso_promedio
            },
            'modelos_individuales': {
                'lineal': pred_lineal,
                'polinomial': pred_poli,
                'promedio_movil': pred_promedio
            }
        }
    
    def analizar_estacionalidad(self, df_ventas: pd.DataFrame) -> Dict:
        """
        Analiza patrones estacionales en los datos
        
        Args:
            df_ventas: DataFrame con columnas 'mes', 'ano', 'ventas_totales'
            
        Returns:
            Diccionario con análisis de estacionalidad
        """
        if len(df_ventas) < 12:
            return {'estacionalidad_detectada': False, 'mensaje': 'Se necesitan al menos 12 meses para análisis estacional'}
        
        # Agrupar por mes del año
        meses_map = {
            'enero': 1, 'febrero': 2, 'marzo': 3, 'abril': 4,
            'mayo': 5, 'junio': 6, 'julio': 7, 'agosto': 8,
            'septiembre': 9, 'octubre': 10, 'noviembre': 11, 'diciembre': 12
        }
        
        df_ventas['mes_numero'] = df_ventas['mes'].map(meses_map)
        ventas_por_mes = df_ventas.groupby('mes_numero')['ventas_totales'].mean()
        
        # Calcular índice estacional
        promedio_general = ventas_por_mes.mean()
        indices_estacionales = (ventas_por_mes / promedio_general * 100).to_dict()
        
        # Identificar meses pico y valle
        mejor_mes = ventas_por_mes.idxmax()
        peor_mes = ventas_por_mes.idxmin()
        
        return {
            'estacionalidad_detectada': True,
            'indices_estacionales': indices_estacionales,
            'mejor_mes': mejor_mes,
            'peor_mes': peor_mes,
            'variacion_maxima': ((ventas_por_mes.max() - ventas_por_mes.min()) / promedio_general) * 100
        }
    
    def predecir_con_estacionalidad(self, X: np.ndarray, y: np.ndarray, indice_estacional: float, meses_adelante: int = 1) -> Dict:
        """
        Predicción ajustada por estacionalidad
        
        Args:
            X: Meses
            y: Ventas
            indice_estacional: Índice estacional del mes a predecir (100 = promedio)
            meses_adelante: Número de meses a predecir
            
        Returns:
            Diccionario con predicción ajustada
        """
        # Obtener predicción base
        pred_base = self.predecir_ensemble(X, y, meses_adelante)
        
        # Ajustar por estacionalidad
        factor_estacional = indice_estacional / 100
        
        predicciones_ajustadas = [pred * factor_estacional for pred in pred_base['predicciones']]
        intervalo_inf = [pred * factor_estacional for pred in pred_base['intervalo_inferior']]
        intervalo_sup = [pred * factor_estacional for pred in pred_base['intervalo_superior']]
        
        return {
            'modelo': 'Ensemble con Ajuste Estacional',
            'predicciones': predicciones_ajustadas,
            'intervalo_inferior': intervalo_inf,
            'intervalo_superior': intervalo_sup,
            'indice_estacional': indice_estacional,
            'prediccion_base': pred_base
        }


def seleccionar_mejor_modelo(X: np.ndarray, y: np.ndarray, meses_adelante: int = 1) -> Dict:
    """
    Selecciona automáticamente el mejor modelo basado en los datos disponibles
    
    Args:
        X: Meses
        y: Ventas
        meses_adelante: Número de meses a predecir
        
    Returns:
        Predicción del mejor modelo
    """
    predictor = PredictorVentas()
    
    # Con pocos datos, usar promedio móvil
    if len(y) < 3:
        return predictor.predecir_promedio_movil(y, ventana=len(y), meses_adelante=meses_adelante)
    
    # Con datos moderados, usar regresión lineal
    elif len(y) < 6:
        return predictor.predecir_regresion_lineal(X, y, meses_adelante)
    
    # Con suficientes datos, usar ensemble
    else:
        return predictor.predecir_ensemble(X, y, meses_adelante)