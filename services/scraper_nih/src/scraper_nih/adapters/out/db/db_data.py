import sqlite3
import pandas as pd
#from oauth2client.service_account import ServiceAccountCredentials

import os
import sys
import traceback


def get_resource_path(relative_path):
    """Obtener la ruta del archivo en entorno de desarrollo o en el ejecutable."""
    try:
        # Para el ejecutable de PyInstaller
        if getattr(sys, 'frozen', False):
            # Si el programa está ejecutándose desde el ejecutable
            base_path = sys._MEIPASS
        else:
            # Si se está ejecutando desde el entorno de desarrollo
            base_path = os.path.abspath(".")

        return os.path.join(base_path, relative_path)
    except Exception as e:
        print(f"Error al obtener la ruta del recurso: {e}")
        return None

class Db_datos:
    def __init__(self):
        self.DB_PATH = os.environ["DATABASE_PATH"]
        #print(f"Ruta de la base de datos: {self.DB_PATH}")

    def test(self):
        return "ok desde aqui"
    
    def run_query(self, query='', params=None):
        """Ejecuta una consulta en la base de datos SQLite."""
        try:
            con = sqlite3.connect(self.DB_PATH)
            cur = con.cursor()
            if query.strip().upper().startswith(('SELECT', 'WITH')):
                cur.execute(query, params or [])
                data = cur.fetchall()
            else:
                cur.execute(query, params or [])
                con.commit()
                data = None
            cur.close()
            con.close()
            return data
        except Exception as e:
            print(f"Error: {e}")
            return None

    def extracData(self, sql):
        """Extrae datos de la base de datos y los retorna como un DataFrame."""
        try:
            con = sqlite3.connect(self.DB_PATH)
            df_respuesta = pd.read_sql(sql, con)
            con.close()
            return df_respuesta
        except Exception as e:
            print(f"Error extracting data: {e}")
            return pd.DataFrame()

    def pushData(self, df_data, table, clear_table, dictionary):
        """
        Inserta datos en una tabla SQLite desde un DataFrame.
        Si `clear_table` es True, limpia la tabla antes de insertar.
        """
        try:
            if clear_table:
                self.run_query(f"DELETE FROM {table}")
            
            columns_sql = ", ".join([col['column_sql'] for col in dictionary])
            placeholders = ", ".join("?" for _ in dictionary)
            query = f"INSERT INTO {table} ({columns_sql}) VALUES ({placeholders})"
            data = [
                tuple(df_data[col['column_df']].iloc[i] for col in dictionary)
                for i in range(len(df_data))
            ]      
            con = sqlite3.connect(self.DB_PATH)
            cur = con.cursor()
            cur.executemany(query, data)
            con.commit()
            cur.close()
            con.close()
            return len(data)
        except Exception as e:
            print(f"Error: {e}")
            print(traceback.format_exc())
            return 0
        
    def clear_tables(self):
        self.run_query('delete from words;')
        self.run_query('delete from results;')
        self.run_query('delete from datails;')

    def read_file_words(self, file_path, to_clear_tables=False):
        try:
            if to_clear_tables:
                self.clear_tables()
            df = pd.read_excel(file_path, sheet_name='List')
            dc_toPush = [
                        {'column_sql': 'word', 'column_df': 'Word'},
                        {'column_sql': 'line_research', 'column_df': 'Line of Research'},
                        ]
            
            self.pushData(df, 'words', True, dc_toPush)
            total_words = len(df)
            exit_text = f'Upload {total_words} words'
            return exit_text
        except Exception as e:
            exit_text = f'Error function read_file_words: {str(e)}'
            return exit_text