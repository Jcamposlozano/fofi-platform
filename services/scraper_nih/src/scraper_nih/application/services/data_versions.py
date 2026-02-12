
from datetime import datetime, timedelta
from adapters.out.db.db_data import Db_datos
import pandas as pd
import re
import ast

class Data_Versions():

    def __init__(self):
        self.__con = Db_datos()

    def evaluar_fechas(self, texto_lista_fechas):
        """
        Evalúa si alguna fecha en la lista está a más de 90 días de la fecha actual.
        Usa ast.literal_eval por seguridad en lugar de eval().
        """
        try:
            lista_fechas = ast.literal_eval(texto_lista_fechas)
        except (ValueError, SyntaxError) as e:
            print(f"Error al parsear lista de fechas: {e}")
            return False, None
        fechas_convertidas = [datetime.strptime(fecha.replace('*', '').strip(), '%B %d, %Y') for fecha in lista_fechas]
        fecha_actual = datetime.today()
        for fecha in fechas_convertidas:
            if (fecha - fecha_actual).days > 90:

                return True, str(fecha)
        return False, None

    def evaluar_new_date(self, text_date):
        if not text_date:
            return False, None, False
        elif str(text_date).find('New Date') < 0:
            return False, None, False
        else:
            is_new_date = True

        
        clean_text = text_date.replace('New Date', '').strip()
        # 2. Buscar fecha tipo "May 24, 2025"
        match = re.search(r'([A-Z][a-z]+ \d{1,2}, \d{4})', clean_text)
        if not match:
            return False, None, False # no se encontró fecha válida
        fecha_str = match.group(1)
        try:
            # 3. Convertir a datetime
            fecha_obj = datetime.strptime(fecha_str, '%B %d, %Y')  # ej: May 24, 2025
            # 4. Comparar con la fecha actual
            dias_diferencia = (fecha_obj - datetime.today()).days
            return dias_diferencia > 90, fecha_obj.date(), is_new_date
        except ValueError:
            return False, None, False  # error al convertir la fecha

    def aplicar_evaluacion(self, row):
        is_applicable, fecha = self.evaluar_fechas(row['due_date'])
        is_applicable_second, fecha_second, is_new_date = self.evaluar_new_date(row['expiration_date2'])
        
        if is_new_date == True:        
            return pd.Series([is_applicable_second, fecha_second])
        else:
            print(is_applicable, fecha)
            return pd.Series([is_applicable, fecha])

    def classificator_oportunities(self):
        df = self.__con.extracData(""" 
            SELECT notice_number, due_date, expiration_date2
            FROM results 
            WHERE due_date <> '[]' 
            AND due_date NOT LIKE '%Not Applicable%'
            AND is_domestic = 'True';
        """)

        if len(df) == 0:
            print("[DATA_VERSIONS] No hay datos para clasificar.")
            return

        df[['is_applicable', 'date']] = df.apply(
            self.aplicar_evaluacion,
            axis=1,
            result_type="expand"
        )

        df_applicable = df[df['is_applicable'] == True][['notice_number','date']].reset_index(drop=True)

        dc_toPush = [
            {'column_sql': 'notice_number', 'column_df': 'notice_number'},
            {'column_sql': 'date_aplication', 'column_df': 'date'}
        ]

        self.__con.pushData(df_applicable, 'applicable_opportunities', True, dc_toPush)

