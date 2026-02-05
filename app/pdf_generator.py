"""
Módulo de generación de PDFs para CaravanaBI
Genera reportes profesionales con gráficos y tablas
"""

import os
import uuid
from typing import List, Optional, Dict
from datetime import datetime

from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    Image as RLImage,
    PageBreak,
    Table,
    TableStyle
)
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.pagesizes import A4, letter
from reportlab.lib.units import cm, inch
from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT
from reportlab.lib.colors import HexColor, Color
from reportlab.lib import colors

import plotly.graph_objects as go
import pandas as pd


# ==================== CONFIG GLOBAL ====================
TEMP_DIR = "/app/temp"
OUTPUT_DIR = "/app/output"

os.makedirs(TEMP_DIR, exist_ok=True)
os.makedirs(OUTPUT_DIR, exist_ok=True)

# Colores del tema
COLOR_PRIMARY = HexColor('#e74c3c')      # Rojo Caravana
COLOR_SECONDARY = HexColor('#34495e')    # Gris oscuro
COLOR_SUCCESS = HexColor('#27ae60')      # Verde
COLOR_WARNING = HexColor('#f39c12')      # Naranja
COLOR_INFO = HexColor('#3498db')         # Azul
COLOR_LIGHT_BG = HexColor('#ecf0f1')     # Gris muy claro
COLOR_TEXT = HexColor('#2c3e50')         # Texto principal


def crear_estilos():
    """Crea los estilos personalizados para el PDF"""
    styles = getSampleStyleSheet()
    
    # Título principal
    styles.add(ParagraphStyle(
        name='TituloPersonalizado',
        parent=styles['Heading1'],
        fontSize=28,
        textColor=COLOR_PRIMARY,
        spaceAfter=10,
        alignment=TA_CENTER,
        fontName='Helvetica-Bold'
    ))
    
    # Subtítulo
    styles.add(ParagraphStyle(
        name='SubtituloPersonalizado',
        parent=styles['Normal'],
        fontSize=12,
        textColor=COLOR_SECONDARY,
        spaceAfter=30,
        alignment=TA_CENTER,
        fontName='Helvetica'
    ))
    
    # Encabezado de sección
    styles.add(ParagraphStyle(
        name='SeccionTitulo',
        parent=styles['Heading2'],
        fontSize=16,
        textColor=COLOR_SECONDARY,
        spaceAfter=15,
        spaceBefore=20,
        fontName='Helvetica-Bold',
        borderWidth=1,
        borderColor=COLOR_PRIMARY,
        borderPadding=8,
        backColor=COLOR_LIGHT_BG
    ))
    
    # Texto normal con mejor legibilidad
    styles.add(ParagraphStyle(
        name='TextoNormal',
        parent=styles['Normal'],
        fontSize=10,
        textColor=COLOR_TEXT,
        fontName='Helvetica',
        leading=14
    ))
    
    return styles


def crear_tabla_estilizada(data: List[List], col_widths: List[float] = None, 
                          estilo_header: str = 'primary') -> Table:
    """
    Crea una tabla con estilo profesional
    
    Args:
        data: Datos de la tabla (primera fila = encabezados)
        col_widths: Anchos de columnas
        estilo_header: 'primary', 'secondary', 'success'
    """
    # Definir colores según el estilo
    colores_header = {
        'primary': COLOR_PRIMARY,
        'secondary': COLOR_INFO,
        'success': COLOR_SUCCESS,
        'warning': COLOR_WARNING
    }
    
    color_header = colores_header.get(estilo_header, COLOR_PRIMARY)
    
    # Crear tabla
    tabla = Table(data, colWidths=col_widths)
    
    # Estilo de la tabla
    estilo = TableStyle([
        # Encabezado
        ('BACKGROUND', (0, 0), (-1, 0), color_header),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
        ('ALIGN', (0, 0), (-1, 0), 'CENTER'),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, 0), 11),
        ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
        ('TOPPADDING', (0, 0), (-1, 0), 12),
        
        # Cuerpo - Filas alternadas
        ('BACKGROUND', (0, 1), (-1, -1), colors.white),
        ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, COLOR_LIGHT_BG]),
        ('TEXTCOLOR', (0, 1), (-1, -1), COLOR_TEXT),
        ('ALIGN', (0, 1), (-1, -1), 'CENTER'),
        ('FONTNAME', (0, 1), (-1, -1), 'Helvetica'),
        ('FONTSIZE', (0, 1), (-1, -1), 9),
        ('TOPPADDING', (0, 1), (-1, -1), 8),
        ('BOTTOMPADDING', (0, 1), (-1, -1), 8),
        
        # Bordes
        ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
        ('BOX', (0, 0), (-1, -1), 1, COLOR_SECONDARY),
        
        # Alineación de columnas numéricas (asumiendo que están a la derecha)
        ('ALIGN', (1, 1), (-1, -1), 'RIGHT'),
    ])
    
    tabla.setStyle(estilo)
    
    return tabla


def generar_reporte_pdf(
    titulo: str,
    figuras: List[go.Figure],
    df_ventas_promedio: pd.DataFrame = None,
    df_aporte: pd.DataFrame = None,
    info_prediccion: Dict = None,
    output_path: str = None
) -> str:
    """
    Genera un reporte PDF completo con gráficos y tablas
    
    Args:
        titulo: Título del reporte
        figuras: Lista de figuras Plotly [fig_barras, fig_pastel]
        df_ventas_promedio: DataFrame con análisis vs promedio
        df_aporte: DataFrame con aporte porcentual
        info_prediccion: Dict con información de predicción
        output_path: Ruta de salida (opcional)
        
    Returns:
        Ruta del PDF generado
    """
    
    if output_path is None:
        output_path = f"{OUTPUT_DIR}/reporte_{datetime.now().strftime('%Y%m%d_%H%M%S')}.pdf"
    
    # Crear documento
    doc = SimpleDocTemplate(
        output_path,
        pagesize=letter,
        rightMargin=1.5*cm,
        leftMargin=1.5*cm,
        topMargin=2*cm,
        bottomMargin=2*cm
    )
    
    elementos = []
    styles = crear_estilos()
    imagenes_temporales = []
    
    try:
        # ==================== PORTADA ====================
        elementos.append(Spacer(1, 1*cm))
        elementos.append(Paragraph(titulo, styles['TituloPersonalizado']))
        elementos.append(Paragraph(
            f"Fecha de generación: {datetime.now().strftime('%d/%m/%Y %H:%M')}",
            styles['SubtituloPersonalizado']
        ))
        elementos.append(Spacer(1, 0.5*cm))
        
        # ==================== SECCIÓN 1: VENTAS VS PROMEDIO ====================
        elementos.append(Paragraph("1. Análisis de Ventas vs Promedio", styles['SeccionTitulo']))
        elementos.append(Spacer(1, 0.3*cm))
        
        # Gráfico de barras
        if len(figuras) > 0:
            img_name = f"grafico_barras_{uuid.uuid4().hex}.png"
            img_path = os.path.join(TEMP_DIR, img_name)
            
            figuras[0].write_image(
                img_path,
                format="png",
                width=1200,
                height=600,
                scale=2,
                engine="kaleido"
            )
            
            if os.path.exists(img_path):
                imagenes_temporales.append(img_path)
                img = RLImage(img_path, width=17*cm, height=8.5*cm)
                img.hAlign = 'CENTER'
                elementos.append(img)
                elementos.append(Spacer(1, 0.5*cm))
        
        # Tabla detallada de ventas vs promedio
        if df_ventas_promedio is not None and not df_ventas_promedio.empty:
            elementos.append(Paragraph("Tabla Detallada - Ventas vs Promedio", styles['TextoNormal']))
            elementos.append(Spacer(1, 0.2*cm))
            
            # Preparar datos de la tabla
            data_tabla = [['Local', 'Ventas', 'Promedio', 'Diferencia', '% Diferencia', 'Estado']]
            
            for _, row in df_ventas_promedio.iterrows():
                data_tabla.append([
                    row['Local'],
                    f"${row['Ventas']:,.2f}",
                    f"${row['Promedio']:,.2f}",
                    f"${row['Diferencia']:,.2f}",
                    f"{row['% Diferencia']:.2f}%",
                    row['Estado']
                ])
            
            # Anchos de columna personalizados
            col_widths = [2.5*cm, 2.5*cm, 2.5*cm, 2.5*cm, 2.5*cm, 3*cm]
            
            tabla = crear_tabla_estilizada(data_tabla, col_widths, 'primary')
            elementos.append(tabla)
        
        elementos.append(PageBreak())
        
        # ==================== SECCIÓN 2: APORTE PORCENTUAL ====================
        elementos.append(Paragraph("2. Aporte Porcentual por Local", styles['SeccionTitulo']))
        elementos.append(Spacer(1, 0.3*cm))
        
        # Gráfico de pastel - MÁS GRANDE
        if len(figuras) > 1:
            img_name = f"grafico_pastel_{uuid.uuid4().hex}.png"
            img_path = os.path.join(TEMP_DIR, img_name)
            
            figuras[1].write_image(
                img_path,
                format="png",
                width=1400,
                height=900,
                scale=2,
                engine="kaleido"
            )
            
            if os.path.exists(img_path):
                imagenes_temporales.append(img_path)
                img = RLImage(img_path, width=18*cm, height=11.5*cm)
                img.hAlign = 'CENTER'
                elementos.append(img)
                elementos.append(Spacer(1, 0.5*cm))
        
        # Tabla de ranking - MÁS COMPACTA
        if df_aporte is not None and not df_aporte.empty:
            elementos.append(Paragraph("Ranking de Locales por Ventas", styles['TextoNormal']))
            elementos.append(Spacer(1, 0.2*cm))
            
            # Preparar datos
            data_ranking = [['#', 'Local', 'Ventas', 'Porcentaje', 'Acumulado']]
            
            acumulado = 0
            for i, (_, row) in enumerate(df_aporte.iterrows(), start=1):
                acumulado += row['Porcentaje']
                
                # Emoji según posición
                if i == 1:
                    posicion = "🥇"
                elif i == 2:
                    posicion = "🥈"
                elif i == 3:
                    posicion = "🥉"
                else:
                    posicion = str(i)
                
                data_ranking.append([
                    posicion,
                    row['Local'],
                    f"${row['Ventas']:,.2f}",
                    f"{row['Porcentaje']:.2f}%",
                    f"{acumulado:.2f}%"
                ])
            
            # Tabla más compacta
            col_widths = [1.5*cm, 3*cm, 3.5*cm, 3*cm, 3*cm]
            tabla = crear_tabla_estilizada(data_ranking, col_widths, 'success')
            elementos.append(tabla)
        
        # ==================== SECCIÓN 3: PREDICCIÓN ====================
        if info_prediccion:
            elementos.append(PageBreak())
            elementos.append(Paragraph("3. Predicción de Ventas", styles['SeccionTitulo']))
            elementos.append(Spacer(1, 0.3*cm))
            
            # Información de predicción
            prediccion_text = f"""
            <b>Modelo utilizado:</b> {info_prediccion.get('modelo', 'N/A')}<br/>
            <b>Predicción siguiente mes:</b> ${info_prediccion.get('prediccion', 0):,.2f}<br/>
            <b>Intervalo de confianza:</b> ${info_prediccion.get('min', 0):,.2f} - ${info_prediccion.get('max', 0):,.2f}<br/>
            <b>Meses históricos analizados:</b> {info_prediccion.get('meses_historicos', 0)}<br/>
            <b>Precisión del modelo (R²):</b> {info_prediccion.get('r2', 'N/A')}
            """
            elementos.append(Paragraph(prediccion_text, styles['TextoNormal']))
            elementos.append(Spacer(1, 0.5*cm))
            
            # Tabla de predicciones si hay múltiples meses
            if 'predicciones_detalle' in info_prediccion:
                data_pred = [['Mes', 'Predicción', 'Mínimo', 'Máximo']]
                for pred in info_prediccion['predicciones_detalle']:
                    data_pred.append([
                        f"Mes +{pred['mes']}",
                        f"${pred['valor']:,.2f}",
                        f"${pred['min']:,.2f}",
                        f"${pred['max']:,.2f}"
                    ])
                
                col_widths = [3*cm, 4*cm, 4*cm, 4*cm]
                tabla = crear_tabla_estilizada(data_pred, col_widths, 'info')
                elementos.append(tabla)
            
            # Gráfico de predicción si existe
            if len(figuras) > 2:
                elementos.append(Spacer(1, 0.5*cm))
                img_name = f"grafico_prediccion_{uuid.uuid4().hex}.png"
                img_path = os.path.join(TEMP_DIR, img_name)
                
                figuras[2].write_image(
                    img_path,
                    format="png",
                    width=1200,
                    height=600,
                    scale=2,
                    engine="kaleido"
                )
                
                if os.path.exists(img_path):
                    imagenes_temporales.append(img_path)
                    img = RLImage(img_path, width=17*cm, height=8.5*cm)
                    img.hAlign = 'CENTER'
                    elementos.append(img)
        
        # ==================== PIE DE PÁGINA ====================
        elementos.append(Spacer(1, 1*cm))
        elementos.append(Paragraph(
            "_" * 100,
            styles['TextoNormal']
        ))
        elementos.append(Paragraph(
            f"CaravanaBI - Sistema de Análisis de Ventas | Generado el {datetime.now().strftime('%d/%m/%Y %H:%M')}",
            styles['TextoNormal']
        ))
        
        # ==================== CONSTRUIR PDF ====================
        doc.build(elementos)
        
    finally:
        # ==================== LIMPIEZA ====================
        for img in imagenes_temporales:
            try:
                if os.path.exists(img):
                    os.remove(img)
            except Exception:
                pass
    
    return output_path


def generar_reporte_simple(titulo: str, figuras: List[go.Figure], 
                          output_path: str = None) -> str:
    """
    Versión simplificada para compatibilidad con código antiguo
    """
    return generar_reporte_pdf(
        titulo=titulo,
        figuras=figuras,
        output_path=output_path
    )