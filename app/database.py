"""
Módulo de gestión de base de datos para CaravanaBI
Almacena datos históricos de ventas por mes para predicciones mejoradas
"""

import sqlite3
import pandas as pd
from datetime import datetime
from typing import List, Dict, Optional, Tuple
import json

class VentasDatabase:
    """Clase para gestionar la base de datos de ventas históricas"""
    
    def __init__(self, db_path: str = "/app/data/ventas.db"):
        """
        Inicializa la conexión a la base de datos
        
        Args:
            db_path: Ruta al archivo de base de datos SQLite
        """
        self.db_path = db_path
        self._crear_tablas()
    
    def _crear_tablas(self):
        """Crea las tablas necesarias si no existen"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # Tabla de meses registrados
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS meses (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                mes TEXT NOT NULL,
                ano INTEGER NOT NULL,
                fecha_carga TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                num_registros INTEGER,
                ventas_totales REAL,
                UNIQUE(mes, ano)
            )
        """)
        
        # Tabla de ventas diarias
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS ventas_diarias (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                mes_id INTEGER NOT NULL,
                fecha DATE NOT NULL,
                local_1 REAL DEFAULT 0,
                local_2 REAL DEFAULT 0,
                local_3 REAL DEFAULT 0,
                local_4 REAL DEFAULT 0,
                local_5 REAL DEFAULT 0,
                local_6 REAL DEFAULT 0,
                local_7 REAL DEFAULT 0,
                local_8 REAL DEFAULT 0,
                local_9 REAL DEFAULT 0,
                local_10 REAL DEFAULT 0,
                total REAL NOT NULL,
                FOREIGN KEY (mes_id) REFERENCES meses(id) ON DELETE CASCADE,
                UNIQUE(mes_id, fecha)
            )
        """)
        
        # Tabla de resumen mensual
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS resumen_mensual (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                mes_id INTEGER NOT NULL,
                ventas_totales REAL,
                promedio_diario REAL,
                mejor_dia DATE,
                mejor_dia_ventas REAL,
                dias_activos INTEGER,
                FOREIGN KEY (mes_id) REFERENCES meses(id) ON DELETE CASCADE
            )
        """)
        
        conn.commit()
        conn.close()
    
    def agregar_mes(self, df: pd.DataFrame, mes: str, ano: int) -> Tuple[bool, str]:
        """
        Agrega un mes completo de datos a la base de datos
        
        Args:
            df: DataFrame con los datos del mes
            mes: Nombre del mes (enero, febrero, etc.)
            ano: Año
            
        Returns:
            Tuple con (éxito: bool, mensaje: str)
        """
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            # Verificar si el mes ya existe
            cursor.execute(
                "SELECT id FROM meses WHERE mes = ? AND ano = ?",
                (mes.lower(), ano)
            )
            
            existing = cursor.fetchone()
            if existing:
                return False, f"El mes {mes} {ano} ya existe en la base de datos"
            
            # Insertar registro del mes
            ventas_totales = df['TOTAL'].sum()
            num_registros = len(df)
            
            cursor.execute("""
                INSERT INTO meses (mes, ano, num_registros, ventas_totales)
                VALUES (?, ?, ?, ?)
            """, (mes.lower(), ano, num_registros, ventas_totales))
            
            mes_id = cursor.lastrowid
            
            # Obtener columnas de locales dinámicamente
            locales_cols = [col for col in df.columns if 'LOCAL' in str(col).upper()]
            
            # Insertar ventas diarias
            for _, row in df.iterrows():
                # Preparar valores para cada local (hasta 10 locales)
                valores_locales = []
                for i in range(1, 11):
                    col_name = f'LOCAL {i}'
                    if col_name in locales_cols:
                        valores_locales.append(float(row[col_name]))
                    else:
                        valores_locales.append(0.0)
                
                # Verificar si ya existe esta fecha para este mes
                cursor.execute("""
                    SELECT id FROM ventas_diarias 
                    WHERE mes_id = ? AND fecha = ?
                """, (mes_id, row['FECHA'].date()))
                
                existing_date = cursor.fetchone()
                
                if existing_date:
                    # Actualizar registro existente
                    cursor.execute("""
                        UPDATE ventas_diarias 
                        SET local_1=?, local_2=?, local_3=?, local_4=?, local_5=?, 
                            local_6=?, local_7=?, local_8=?, local_9=?, local_10=?, total=?
                        WHERE id = ?
                    """, (*valores_locales, float(row['TOTAL']), existing_date[0]))
                else:
                    # Insertar nuevo registro
                    cursor.execute("""
                        INSERT INTO ventas_diarias 
                        (mes_id, fecha, local_1, local_2, local_3, local_4, local_5, 
                         local_6, local_7, local_8, local_9, local_10, total)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """, (mes_id, row['FECHA'].date(), *valores_locales, float(row['TOTAL'])))
            
            # Calcular y guardar resumen mensual
            mejor_dia = df.loc[df['TOTAL'].idxmax(), 'FECHA'].date()
            mejor_dia_ventas = df['TOTAL'].max()
            promedio_diario = df['TOTAL'].mean()
            
            cursor.execute("""
                INSERT INTO resumen_mensual 
                (mes_id, ventas_totales, promedio_diario, mejor_dia, mejor_dia_ventas, dias_activos)
                VALUES (?, ?, ?, ?, ?, ?)
            """, (mes_id, ventas_totales, promedio_diario, mejor_dia, 
                  mejor_dia_ventas, num_registros))
            
            conn.commit()
            conn.close()
            
            return True, f"✅ Mes {mes} {ano} agregado correctamente ({num_registros} días, ${ventas_totales:,.2f})"
            
        except Exception as e:
            return False, f"❌ Error al agregar mes: {str(e)}"
    
    def obtener_meses_disponibles(self) -> pd.DataFrame:
        """Obtiene lista de meses disponibles en la base de datos"""
        conn = sqlite3.connect(self.db_path)
        
        query = """
            SELECT 
                m.id,
                m.mes,
                m.ano,
                m.fecha_carga,
                m.num_registros,
                m.ventas_totales,
                r.promedio_diario
            FROM meses m
            LEFT JOIN resumen_mensual r ON m.id = r.mes_id
            ORDER BY m.ano DESC, m.id DESC
        """
        
        df = pd.read_sql_query(query, conn)
        conn.close()
        
        return df
    
    def obtener_datos_mes(self, mes_id: int) -> pd.DataFrame:
        """Obtiene todos los datos de un mes específico"""
        conn = sqlite3.connect(self.db_path)
        
        query = """
            SELECT 
                fecha,
                local_1 as 'LOCAL 1',
                local_2 as 'LOCAL 2',
                local_3 as 'LOCAL 3',
                local_4 as 'LOCAL 4',
                local_5 as 'LOCAL 5',
                local_6 as 'LOCAL 6',
                local_7 as 'LOCAL 7',
                local_8 as 'LOCAL 8',
                local_9 as 'LOCAL 9',
                local_10 as 'LOCAL 10',
                total as 'TOTAL'
            FROM ventas_diarias
            WHERE mes_id = ?
            ORDER BY fecha
        """
        
        df = pd.read_sql_query(query, conn, params=(mes_id,))
        df['fecha'] = pd.to_datetime(df['fecha'])
        df.rename(columns={'fecha': 'FECHA'}, inplace=True)
        
        conn.close()
        
        return df
    
    def obtener_ventas_mensuales_totales(self) -> pd.DataFrame:
        """Obtiene resumen de ventas totales por mes para predicción"""
        conn = sqlite3.connect(self.db_path)
        
        query = """
            SELECT 
                m.mes,
                m.ano,
                m.ventas_totales,
                r.promedio_diario,
                r.dias_activos,
                m.fecha_carga
            FROM meses m
            LEFT JOIN resumen_mensual r ON m.id = r.mes_id
            ORDER BY m.ano, 
                CASE m.mes
                    WHEN 'enero' THEN 1
                    WHEN 'febrero' THEN 2
                    WHEN 'marzo' THEN 3
                    WHEN 'abril' THEN 4
                    WHEN 'mayo' THEN 5
                    WHEN 'junio' THEN 6
                    WHEN 'julio' THEN 7
                    WHEN 'agosto' THEN 8
                    WHEN 'septiembre' THEN 9
                    WHEN 'octubre' THEN 10
                    WHEN 'noviembre' THEN 11
                    WHEN 'diciembre' THEN 12
                END
        """
        
        df = pd.read_sql_query(query, conn)
        conn.close()
        
        # Agregar columna de mes numérico para análisis
        if len(df) > 0:
            df['mes_num'] = df.apply(lambda row: self._mes_a_numero(row['mes'], row['ano']), axis=1)
        
        return df
    
    def _mes_a_numero(self, mes: str, ano: int) -> int:
        """Convierte mes y año a número secuencial"""
        meses_dict = {
            'enero': 1, 'febrero': 2, 'marzo': 3, 'abril': 4,
            'mayo': 5, 'junio': 6, 'julio': 7, 'agosto': 8,
            'septiembre': 9, 'octubre': 10, 'noviembre': 11, 'diciembre': 12
        }
        
        mes_num = meses_dict.get(mes.lower(), 1)
        return (ano * 12) + mes_num
    
    def eliminar_mes(self, mes_id: int) -> Tuple[bool, str]:
        """Elimina un mes de la base de datos"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            # Obtener info del mes antes de eliminar
            cursor.execute("SELECT mes, ano FROM meses WHERE id = ?", (mes_id,))
            mes_info = cursor.fetchone()
            
            if not mes_info:
                return False, "Mes no encontrado"
            
            # Eliminar (CASCADE eliminará también ventas_diarias y resumen_mensual)
            cursor.execute("DELETE FROM meses WHERE id = ?", (mes_id,))
            
            conn.commit()
            conn.close()
            
            return True, f"✅ Mes {mes_info[0]} {mes_info[1]} eliminado correctamente"
            
        except Exception as e:
            return False, f"❌ Error al eliminar mes: {str(e)}"
    
    def obtener_estadisticas_generales(self) -> Dict:
        """Obtiene estadísticas generales de la base de datos"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # Número total de meses
        cursor.execute("SELECT COUNT(*) FROM meses")
        total_meses = cursor.fetchone()[0]
        
        # Ventas totales acumuladas
        cursor.execute("SELECT SUM(ventas_totales) FROM meses")
        ventas_totales = cursor.fetchone()[0] or 0
        
        # Promedio de ventas mensuales
        promedio_mensual = ventas_totales / total_meses if total_meses > 0 else 0
        
        # Mejor mes
        cursor.execute("""
            SELECT mes, ano, ventas_totales 
            FROM meses 
            ORDER BY ventas_totales DESC 
            LIMIT 1
        """)
        mejor_mes = cursor.fetchone()
        
        # Total de días registrados
        cursor.execute("SELECT SUM(num_registros) FROM meses")
        total_dias = cursor.fetchone()[0] or 0
        
        conn.close()
        
        return {
            'total_meses': total_meses,
            'ventas_totales': ventas_totales,
            'promedio_mensual': promedio_mensual,
            'mejor_mes': mejor_mes,
            'total_dias': total_dias
        }
    
    def limpiar_base_datos(self) -> Tuple[bool, str]:
        """Elimina todos los datos de la base de datos"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            cursor.execute("DELETE FROM ventas_diarias")
            cursor.execute("DELETE FROM resumen_mensual")
            cursor.execute("DELETE FROM meses")
            
            conn.commit()
            conn.close()
            
            return True, "✅ Base de datos limpiada correctamente"
            
        except Exception as e:
            return False, f"❌ Error al limpiar base de datos: {str(e)}"


def exportar_datos_combinados(db: VentasDatabase) -> pd.DataFrame:
    """
    Exporta todos los datos de todos los meses en un solo DataFrame
    
    Args:
        db: Instancia de VentasDatabase
        
    Returns:
        DataFrame con todos los datos combinados
    """
    meses_df = db.obtener_meses_disponibles()
    
    if len(meses_df) == 0:
        return pd.DataFrame()
    
    todos_los_datos = []
    
    for _, mes_row in meses_df.iterrows():
        mes_id = mes_row['id']
        df_mes = db.obtener_datos_mes(mes_id)
        df_mes['Mes'] = mes_row['mes']
        df_mes['Año'] = mes_row['ano']
        todos_los_datos.append(df_mes)
    
    df_combinado = pd.concat(todos_los_datos, ignore_index=True)
    df_combinado = df_combinado.sort_values('FECHA').reset_index(drop=True)
    
    return df_combinado