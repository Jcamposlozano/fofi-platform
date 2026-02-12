
import requests
import ast
from tqdm import tqdm
from datetime import datetime
from ..db.db_data import Db_datos
import re
from bs4 import BeautifulSoup

class Is_domestic():


    def __init__():
        pass

    def extract_aditional_information(self):
        """
        Extrae información adicional de cada convocatoria.
        Usa consultas parametrizadas para seguridad.
        """
        db_data = Db_datos()
        df_datasets = db_data.extracData("SELECT DISTINCT notice_number, url FROM results WHERE due_date IS NULL;")
        
        for i, row in df_datasets.iterrows():
            url = row['url']
            is_domestic, dates_application, budget_text, expiration_date = self.extract_grant_information(url)
            
            # Usar consulta parametrizada para prevenir SQL injection
            sql = """
                UPDATE results 
                SET is_domestic = ?, 
                    due_date = ?, 
                    budget_award = ?, 
                    expiration_date2 = ? 
                WHERE notice_number = ?;
            """
            params = [
                str(is_domestic),
                str(dates_application),
                budget_text,
                expiration_date,
                row['notice_number']
            ]
            db_data.run_query(sql, params)

    def extract_grant_information(self, grant_url):
        try:
            response = requests.get(grant_url, timeout=10)
            response.raise_for_status()  # Lanza un error si la solicitud falla
        except requests.RequestException as e:
            print(f"Error al obtener la página: {e}")
            return None

        soup = BeautifulSoup(response.text, 'html.parser')

        expiration_date = self.extract_expiration_date(soup)
        is_domestic = self.is_no_domestic(soup)
        dates_application = self.extract_first_column_dates(soup)
        budget_text = self.extract_award_budget_text(response.text)

        return is_domestic, dates_application, budget_text, expiration_date
    

    def extract_award_budget_text(self, html_content):
        pattern = r'Award Budget\s*</div>\s*<div[^>]*>\s*<p>(.*?)</p>'
        match = re.search(pattern, html_content, re.DOTALL)
        if match:
            return match.group(1).strip()
        return None

    def extract_expiration_date(self,soup):
        for row in soup.find_all("div", class_="row"):
            label_div = row.find("div", class_="col-md-4 datalabel")
            if label_div:
                label_text = label_div.get_text(separator=" ", strip=True).lower()
                if "expiration date" in label_text:
                    value_div = row.find("div", class_="col-md-8 datacolumn")
                    if value_div:
                        raw_text = value_div.get_text(" ", strip=True)
                        if "per" in raw_text:
                            return raw_text.split("per")[0].strip() + " per"
                        return raw_text
        return None

    def is_no_domestic(self, soup):
        texts_to_find = [
        'Non-domestic (non-U.S.) Entities (Foreign Institutions) are eligible to apply.',
        'Non-domestic (non-U.S.) Entities (Foreign Organizations) are eligible to apply.'
        ]
        text_site = soup.get_text()
        return any(phrase in text_site for phrase in texts_to_find)
    

    def extract_first_column_dates(self, soup):
        first_column_dates = []
        table = soup.find('table', class_='eraDataTable')
        if table:
            rows = table.find('tbody').find_all('tr')
            for row in rows:
                first_cell = row.find('td')
                if first_cell:
                    date_text = first_cell.get_text(strip=True)
                    first_column_dates.append(date_text)
        return first_column_dates