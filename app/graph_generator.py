"""
Módulo de generación de gráficos para CaravanaBI
Contiene funciones para crear visualizaciones con Plotly
"""

import plotly.graph_objects as go
import plotly.express as px
import pandas as pd
from typing import Dict, List, Optional

class GraphGenerator:
    """Clase para generar diferentes tipos de gráficos"""
    
    def __init__(self):
        self.color_palette = px.colors.qualitative.Set3
        self.primary_color = '#e74c3c'
        self.secondary_color = '#3498db'
        self.success_color = '#2ecc71'
        self.warning_color = '#f39c12'
    
    def grafico_barras_comparativo(
        self, 
        df: pd.DataFrame, 
        x_col: str, 
        y_col: str, 
        promedio: float = None,
        titulo: str = "Gráfico Comparativo",
        color_sobre: str = None,
        color_bajo: str = None
    ) -> go.Figure:
        """
        Genera un gráfico de barras comparativo
        
        Args:
            df: DataFrame con los datos
            x_col: Columna para eje X
            y_col: Columna para eje Y
            promedio: Línea de promedio (opcional)
            titulo: Título del gráfico
            color_sobre: Color para valores sobre promedio
            color_bajo: Color para valores bajo promedio
        """
        color_sobre = color_sobre or self.success_color
        color_bajo = color_bajo or self.primary_color
        
        # Determinar colores según el promedio
        if promedio is not None:
            colors = [color_sobre if val > promedio else color_bajo for val in df[y_col]]
        else:
            colors = self.primary_color
        
        fig = go.Figure()
        
        # Añadir barras
        fig.add_trace(go.Bar(
            x=df[x_col],
            y=df[y_col],
            marker_color=colors,
            text=df[y_col].apply(lambda x: f'${x:,.2f}'),
            textposition='outside',
            hovertemplate='<b>%{x}</b><br>Ventas: $%{y:,.2f}<extra></extra>'
        ))
        
        # Añadir línea de promedio
        if promedio is not None:
            fig.add_hline(
                y=promedio,
                line_dash="dash",
                line_color=self.secondary_color,
                line_width=2,
                annotation_text=f"Promedio: ${promedio:,.2f}",
                annotation_position="top right"
            )
        
        fig.update_layout(
            title=titulo,
            xaxis_title=x_col,
            yaxis_title="Ventas ($)",
            height=500,
            showlegend=False,
            hovermode='x',
            plot_bgcolor='white',
            paper_bgcolor='white'
        )
        
        fig.update_xaxes(showgrid=False)
        fig.update_yaxes(showgrid=True, gridcolor='lightgray')
        
        return fig
    
    def grafico_pastel(
        self,
        df: pd.DataFrame,
        values_col: str,
        names_col: str,
        titulo: str = "Distribución"
    ) -> go.Figure:
        """
        Genera un gráfico de pastel/sectores
        
        Args:
            df: DataFrame con los datos
            values_col: Columna con los valores
            names_col: Columna con los nombres
            titulo: Título del gráfico
        """
        fig = px.pie(
            df,
            values=values_col,
            names=names_col,
            title=titulo,
            color_discrete_sequence=self.color_palette,
            hole=0.3  # Donut chart
        )
        
        fig.update_traces(
            textposition='inside',
            textinfo='percent+label',
            hovertemplate='<b>%{label}</b><br>Ventas: $%{value:,.2f}<br>Porcentaje: %{percent}<extra></extra>'
        )
        
        fig.update_layout(
            height=500,
            showlegend=True,
            legend=dict(
                orientation="v",
                yanchor="middle",
                y=0.5,
                xanchor="left",
                x=1.1
            )
        )
        
        return fig
    
    def grafico_lineas_tendencia(
        self,
        df: pd.DataFrame,
        x_col: str,
        y_col: str,
        titulo: str = "Tendencia de Ventas",
        mostrar_prediccion: bool = False,
        prediccion_data: pd.DataFrame = None
    ) -> go.Figure:
        """
        Genera un gráfico de líneas para mostrar tendencias
        
        Args:
            df: DataFrame con datos históricos
            x_col: Columna para eje X (fechas/períodos)
            y_col: Columna para eje Y (ventas)
            titulo: Título del gráfico
            mostrar_prediccion: Si se debe mostrar predicción
            prediccion_data: DataFrame con datos de predicción
        """
        fig = go.Figure()
        
        # Línea histórica
        fig.add_trace(go.Scatter(
            x=df[x_col],
            y=df[y_col],
            mode='lines+markers',
            name='Histórico',
            line=dict(color=self.secondary_color, width=3),
            marker=dict(size=8),
            hovertemplate='<b>%{x}</b><br>Ventas: $%{y:,.2f}<extra></extra>'
        ))
        
        # Añadir predicción si existe
        if mostrar_prediccion and prediccion_data is not None:
            fig.add_trace(go.Scatter(
                x=prediccion_data[x_col],
                y=prediccion_data[y_col],
                mode='markers',
                name='Predicción',
                marker=dict(
                    size=15,
                    color=self.primary_color,
                    symbol='star',
                    line=dict(width=2, color='white')
                ),
                hovertemplate='<b>Predicción</b><br>Ventas: $%{y:,.2f}<extra></extra>'
            ))
        
        fig.update_layout(
            title=titulo,
            xaxis_title="Período",
            yaxis_title="Ventas ($)",
            height=500,
            hovermode='x unified',
            plot_bgcolor='white',
            paper_bgcolor='white'
        )
        
        fig.update_xaxes(showgrid=True, gridcolor='lightgray')
        fig.update_yaxes(showgrid=True, gridcolor='lightgray')
        
        return fig
    
    def grafico_barras_agrupadas(
        self,
        df: pd.DataFrame,
        x_col: str,
        y_cols: List[str],
        titulo: str = "Comparación por Categorías"
    ) -> go.Figure:
        """
        Genera un gráfico de barras agrupadas
        
        Args:
            df: DataFrame con los datos
            x_col: Columna para eje X
            y_cols: Lista de columnas para mostrar
            titulo: Título del gráfico
        """
        fig = go.Figure()
        
        for i, col in enumerate(y_cols):
            fig.add_trace(go.Bar(
                x=df[x_col],
                y=df[col],
                name=col,
                marker_color=self.color_palette[i % len(self.color_palette)],
                hovertemplate=f'<b>{col}</b><br>%{{x}}<br>$%{{y:,.2f}}<extra></extra>'
            ))
        
        fig.update_layout(
            title=titulo,
            xaxis_title=x_col,
            yaxis_title="Ventas ($)",
            height=500,
            barmode='group',
            hovermode='x unified',
            plot_bgcolor='white',
            paper_bgcolor='white'
        )
        
        return fig
    
    def grafico_heatmap(
        self,
        df: pd.DataFrame,
        titulo: str = "Mapa de Calor de Ventas"
    ) -> go.Figure:
        """
        Genera un mapa de calor con las ventas por local y período
        
        Args:
            df: DataFrame con datos (debe tener fechas como índice y locales como columnas)
            titulo: Título del gráfico
        """
        fig = go.Figure(data=go.Heatmap(
            z=df.values,
            x=df.columns,
            y=df.index,
            colorscale='RdYlGn',
            hovertemplate='<b>%{x}</b><br>%{y}<br>Ventas: $%{z:,.2f}<extra></extra>'
        ))
        
        fig.update_layout(
            title=titulo,
            xaxis_title="Local",
            yaxis_title="Período",
            height=600
        )
        
        return fig
    
    def grafico_area_apilada(
        self,
        df: pd.DataFrame,
        x_col: str,
        y_cols: List[str],
        titulo: str = "Contribución por Local"
    ) -> go.Figure:
        """
        Genera un gráfico de áreas apiladas
        
        Args:
            df: DataFrame con los datos
            x_col: Columna para eje X (fechas/períodos)
            y_cols: Lista de columnas a apilar
            titulo: Título del gráfico
        """
        fig = go.Figure()
        
        for i, col in enumerate(y_cols):
            fig.add_trace(go.Scatter(
                x=df[x_col],
                y=df[col],
                name=col,
                mode='lines',
                stackgroup='one',
                fillcolor=self.color_palette[i % len(self.color_palette)],
                line=dict(width=0.5, color=self.color_palette[i % len(self.color_palette)]),
                hovertemplate=f'<b>{col}</b><br>%{{x}}<br>$%{{y:,.2f}}<extra></extra>'
            ))
        
        fig.update_layout(
            title=titulo,
            xaxis_title="Período",
            yaxis_title="Ventas ($)",
            height=500,
            hovermode='x unified',
            plot_bgcolor='white',
            paper_bgcolor='white'
        )
        
        return fig
    
    def grafico_gauge(
        self,
        valor_actual: float,
        valor_meta: float,
        titulo: str = "Cumplimiento de Meta"
    ) -> go.Figure:
        """
        Genera un gráfico tipo gauge (medidor)
        
        Args:
            valor_actual: Valor alcanzado
            valor_meta: Valor objetivo
            titulo: Título del gráfico
        """
        porcentaje = (valor_actual / valor_meta) * 100 if valor_meta > 0 else 0
        
        # Determinar color según porcentaje
        if porcentaje >= 100:
            color = self.success_color
        elif porcentaje >= 80:
            color = self.warning_color
        else:
            color = self.primary_color
        
        fig = go.Figure(go.Indicator(
            mode="gauge+number+delta",
            value=porcentaje,
            domain={'x': [0, 1], 'y': [0, 1]},
            title={'text': titulo, 'font': {'size': 24}},
            delta={'reference': 100, 'suffix': '%'},
            gauge={
                'axis': {'range': [None, 150], 'ticksuffix': '%'},
                'bar': {'color': color},
                'steps': [
                    {'range': [0, 80], 'color': 'lightgray'},
                    {'range': [80, 100], 'color': 'gray'}
                ],
                'threshold': {
                    'line': {'color': "red", 'width': 4},
                    'thickness': 0.75,
                    'value': 100
                }
            }
        ))
        
        fig.update_layout(height=400)
        
        return fig
    
    def grafico_boxplot(
        self,
        df: pd.DataFrame,
        y_cols: List[str],
        titulo: str = "Distribución de Ventas por Local"
    ) -> go.Figure:
        """
        Genera un gráfico de caja (boxplot) para comparar distribuciones
        
        Args:
            df: DataFrame con los datos
            y_cols: Lista de columnas a comparar
            titulo: Título del gráfico
        """
        fig = go.Figure()
        
        for i, col in enumerate(y_cols):
            fig.add_trace(go.Box(
                y=df[col],
                name=col,
                marker_color=self.color_palette[i % len(self.color_palette)],
                boxmean='sd'
            ))
        
        fig.update_layout(
            title=titulo,
            yaxis_title="Ventas ($)",
            height=500,
            showlegend=True,
            plot_bgcolor='white',
            paper_bgcolor='white'
        )
        
        return fig


def crear_grafico_rapido(tipo: str, datos: Dict) -> go.Figure:
    """
    Función auxiliar para crear gráficos rápidamente
    
    Args:
        tipo: Tipo de gráfico ('barras', 'pastel', 'linea', etc.)
        datos: Diccionario con los datos necesarios
    """
    generator = GraphGenerator()
    
    if tipo == 'barras':
        return generator.grafico_barras_comparativo(
            df=datos['df'],
            x_col=datos['x_col'],
            y_col=datos['y_col'],
            promedio=datos.get('promedio'),
            titulo=datos.get('titulo', 'Gráfico de Barras')
        )
    elif tipo == 'pastel':
        return generator.grafico_pastel(
            df=datos['df'],
            values_col=datos['values_col'],
            names_col=datos['names_col'],
            titulo=datos.get('titulo', 'Gráfico de Pastel')
        )
    elif tipo == 'linea':
        return generator.grafico_lineas_tendencia(
            df=datos['df'],
            x_col=datos['x_col'],
            y_col=datos['y_col'],
            titulo=datos.get('titulo', 'Tendencia')
        )
    else:
        raise ValueError(f"Tipo de gráfico '{tipo}' no soportado")