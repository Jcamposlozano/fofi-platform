from bs4 import BeautifulSoup
import pandas as pd
import re

from selenium import webdriver
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.common.action_chains import ActionChains
from selenium.webdriver.support.ui import Select
from selenium.webdriver.common.keys import Keys
import time
from selenium.webdriver.common.by import By



from ..db.db_data import Db_datos

from urllib.parse import urljoin

class Nih_Process():

    def __init__(self, activity_codes, use_filters=False):
        self.activity_codes = activity_codes
        self.use_filters = use_filters

    def _wait_results_loaded(self, driver, timeout=25):
        wait = WebDriverWait(driver, timeout)
        # Espera a que exista el bloque que muestra el conteo, o la tabla de resultados
        wait.until(EC.presence_of_element_located(
            (By.CSS_SELECTOR, "div.col-lg-6.col-12.d-flex.align-items-center.mb-3")
        ))
        # y/o espera a que la tabla tenga al menos 1 fila (si aplica)
        # wait.until(EC.presence_of_element_located((By.CSS_SELECTOR, "table tbody tr")))
        return True

    def _parse_total_results(self, html: str) -> int:
        soup = BeautifulSoup(html, "html.parser")
        node = soup.select_one("div.col-lg-6.col-12.d-flex.align-items-center.mb-3")
        if not node:
            return 0

        texto = node.get_text(" ", strip=True)
        # Ej: "Showing 1-20 of 123" o "Results: 5"
        m = re.search(r"\bof\s+(\d+)\b", texto)
        if m:
            return int(m.group(1))

        m = re.search(r"Results?\s*:\s*(\d+)", texto, re.IGNORECASE)
        if m:
            return int(m.group(1))

        # fallback: si hay números, tomar el último
        nums = re.findall(r"\d+", texto)
        return int(nums[-1]) if nums else 0


    def find_all_words(self, driver, word):
        # Solo lee el total con lo que ya está cargado
        self._wait_results_loaded(driver)
        total = self._parse_total_results(driver.page_source)
        return word, str(total)

    def recolecta_informacion(self, driver, word):
        tittles = [
            "Title", "Notice Number", "url",
            "Issuing Organization", "Participating Organization",
            "Release Date", "Expiration Date", "Activity Codes"
        ]

        soup = BeautifulSoup(driver.page_source, "html.parser")
        base_url = driver.current_url

        rows = soup.select("table.table-striped.border.table-bordered.responsive-table tbody tr")
        lista = []

        for row in rows:
            tds = row.select("td")
            if len(tds) < 7:
                continue

            title = tds[0].get_text(" ", strip=True)

            issuing = tds[1].get_text(" ", strip=True)

            participating = tds[2].get_text(" ", strip=True)

            activity_codes = tds[3].get_text(" ", strip=True)

            release_date = tds[4].get_text(" ", strip=True)
            expiration_date = tds[5].get_text(" ", strip=True)

            notice_a = tds[6].select_one("a[href]")
            if not notice_a:
                # Si no hay link, igual guardamos notice, pero sin URL
                notice_number = tds[6].get_text(" ", strip=True)
                href = ""
            else:
                notice_number = notice_a.get_text(" ", strip=True)
                href = urljoin(base_url, notice_a["href"].strip())

            lista.append([
                title,
                notice_number,
                href,
                issuing,
                participating,
                release_date,
                expiration_date,
                activity_codes,
            ])

        df_description = pd.DataFrame(lista, columns=tittles)

        # 🔥 Marcador: cuántas URLs quedaron vacías
        empty_urls = (df_description["url"].isna() | (df_description["url"] == "")).sum()
        print(f"[DBG] rows={len(df_description)} | empty_urls={empty_urls}")

        self.push_result(df_description, word)
        return df_description

    def if_canContinue(self, driver):
        soup = BeautifulSoup(driver.page_source, "html.parser")
        nxt = soup.select_one("li.next")
        if not nxt:
            return False
        classes = nxt.get("class", [])
        return "disabled" not in classes

    def next_pages(self, driver):
        wait = WebDriverWait(driver, 20)

        # botón Next real
        next_btn = wait.until(EC.presence_of_element_located(
            (By.CSS_SELECTOR, "a[aria-label='Next page'][rel='next']")
        ))

        # Si ya está deshabilitado, no hay siguiente página
        if next_btn.get_attribute("aria-disabled") == "true":
            return False

        prev_html = driver.page_source

        # Click robusto
        driver.execute_script("arguments[0].scrollIntoView({block:'center'});", next_btn)
        driver.execute_script("arguments[0].click();", next_btn)

        # Esperar cambio real
        wait.until(lambda d: d.page_source != prev_html)
        self._wait_results_loaded(driver)

        return True

    def colect_infoGrant(self, driver, number, word):
        wait = WebDriverWait(driver, 15)

        # Intentar volver a la página 1 (si existe)
        try:
            first_page = wait.until(EC.element_to_be_clickable((By.XPATH, "//li/a[normalize-space()='1']")))
            driver.execute_script("arguments[0].click();", first_page)
            self._wait_results_loaded(driver)
        except Exception:
            pass

        # Si hay menos de 20, solo una página (asumiendo page size 20)
        # OJO: si el site cambió a 25/50, esto falla. Mejor: paginar por "next" siempre.
        while True:
            self._wait_results_loaded(driver)

            self.recolecta_informacion(driver, word)
            self.get_details(driver)

            if self.if_canContinue(driver):
                self.next_pages(driver)
            else:
                break

    def reiniciar_marcadores(self,):
        db_data = Db_datos()
        sql = 'update words set consulted = 0;'
        db_data.run_query(sql)

    def push_result(self,data_frame, word):
        db_data = Db_datos()

        dc_toPush = [
                    {'column_sql': 'title', 'column_df': 'Title'},
                    {'column_sql': 'notice_number', 'column_df': 'Notice Number'},
                    {'column_sql': 'url', 'column_df': 'url'},
                    {'column_sql': 'issuing_organization', 'column_df': 'Issuing Organization'},
                    {'column_sql': 'participating_organization', 'column_df': 'Participating Organization'},
                    {'column_sql': 'release_date', 'column_df': 'Release Date'},
                    {'column_sql': 'expiration_date', 'column_df': 'Expiration Date'},
                    {'column_sql': 'activity_codes', 'column_df': 'Activity Codes'},
                    {'column_sql': 'word', 'column_df': 'word'} 
                            ]
        
        data_frame['word'] = word
        db_data.pushData(data_frame,'results',False,dc_toPush)

    def separar_titulo_contenido(self, texto):
        # Limpiar espacios raros y caracteres invisibles
        texto = texto.strip().replace('\xa0', ' ').replace('\n', ' ').replace('\r', ' ').strip()
        
        if ':' in texto:
            partes = texto.split(':', 1)
            titulo = partes[0].strip()
            contenido = partes[1].strip()
            return titulo, contenido
        else:
            return None, None

    def get_details(self, driver):
        db_data = Db_datos()
        wait = WebDriverWait(driver, 20)

        # Mapeo fuera del loop (más limpio)
        dc_toPush = [
            {'column_sql': 'title', 'column_df': 'tittle'},
            {'column_sql': 'notice_number', 'column_df': 'Notice Number'},
            {'column_sql': 'funding_instrument', 'column_df': 'Funding Instrument'},
            {'column_sql': 'funding_category', 'column_df': 'Funding Category'},
            {'column_sql': 'activity_code', 'column_df': 'Activity Code'},
            {'column_sql': 'purpose', 'column_df': 'Purpose'},
            {'column_sql': 'issuing_organization', 'column_df': 'Issuing Organization'},
            {'column_sql': 'participating_organization', 'column_df': 'Participating Organization(s)'},
            {'column_sql': 'application_types_allowed', 'column_df': 'Application Types Allowed'},
            {'column_sql': 'release_date', 'column_df': 'Release Date'},
            {'column_sql': 'expiration_date', 'column_df': 'Expiration Date'},
            {'column_sql': 'clinical_trials', 'column_df': 'Clinical Trials'},
            {'column_sql': 'career_stage', 'column_df': 'Career Stage'},
            {'column_sql': 'citizenship_requirement', 'column_df': 'PD/PI US Citizenship Requirement'},
            {'column_sql': 'mentored', 'column_df': 'Mentored'},
        ]

        # 1) Cambiar a Detailed View (clickable, no solo presence)
        detailed_label = wait.until(
            EC.element_to_be_clickable(
                (By.XPATH, "//label[@for='btnradio2' and .//span[normalize-space()='Detailed View']]")
            )
        )
        driver.execute_script("arguments[0].click();", detailed_label)


        # 2) Esperar a que el DOM refleje la vista detallada
        wait.until(
            EC.presence_of_element_located((By.CSS_SELECTOR, "div.results-wrapper"))
        )
        # Si quieres algo aún más específico:
        # wait.until(EC.presence_of_element_located((By.CSS_SELECTOR, "div.results-wrapper div.row.mt-3")))

        # 3) Parsear
        soup = BeautifulSoup(driver.page_source, "html.parser")

        rows = soup.select("div.results-wrapper div.row.mt-3")
        df_rows = []

        for component in rows:
            renglon = []

            title_node = component.select_one("div.fs-5.mb-3")
            titulo = title_node.get_text(strip=True) if title_node else None
            renglon.append(("tittle", titulo))

            for p in component.select("p"):
                tittle, content = self.separar_titulo_contenido(p.get_text(strip=True))
                renglon.append((tittle, content))

            df_rows.append(dict(renglon))

        df_final = pd.DataFrame(df_rows)

        # 4) Push a DB solo con columnas que existan
        dc_toPush_clean = [item for item in dc_toPush if item["column_df"] in df_final.columns]

        if not df_final.empty:
            db_data.pushData(df_final, "datails", False, dc_toPush_clean)

        # 5) Volver a Table View
        table_label = wait.until(
            EC.element_to_be_clickable((By.XPATH, "//span[normalize-space()='Table View']/ancestor::label"))
        )
        driver.execute_script("arguments[0].click();", table_label)

    def apply_filters(self, driver):

        wait = WebDriverWait(driver, 20)

        def log(msg):
            print(f"[APPLY_FILTERS] {msg}", flush=True)

        def set_react_select(input_id: str, text: str):
            log(f"set_react_select START id={input_id} text={text}")
            inp = wait.until(EC.presence_of_element_located((By.ID, input_id)))
            control = inp.find_element(By.XPATH, "./ancestor::div[contains(@class,'react-select__control')]")
            driver.execute_script("arguments[0].scrollIntoView({block:'center'});", control)
            driver.execute_script("arguments[0].click();", control)
            driver.execute_script("arguments[0].focus();", inp)
            inp.send_keys(Keys.CONTROL, "a")
            inp.send_keys(Keys.DELETE)
            inp.send_keys(text)
            inp.send_keys(Keys.ENTER)
            log(f"set_react_select DONE id={input_id}")

        try:
            log("START")

            # checkbox opcional
            log("trying checkbox nosisCheck (optional)...")
            try:
                checkbox = WebDriverWait(driver, 5).until(
                    EC.presence_of_element_located((By.NAME, "nosisCheck"))
                )
                if checkbox.is_selected():
                    driver.execute_script("arguments[0].click();", checkbox)
                    log("checkbox unchecked")
            except Exception:
                log("checkbox not found, skipping")

            # Advanced Search
            log("finding Advanced Search...")
            adv = wait.until(EC.presence_of_element_located(
                (By.XPATH, "//span[contains(@class,'advancedSearch') and contains(normalize-space(.),'Advanced Search')]")
            ))
            driver.execute_script("arguments[0].scrollIntoView({block:'center'});", adv)
            driver.execute_script("arguments[0].click();", adv)
            log("advancedSearch clicked")

            # esperar panel filtros
            wait.until(EC.presence_of_element_located((By.CSS_SELECTOR, "input.react-select__input")))
            log("filters panel opened")

            # filtros
            set_react_select("react-select-4-input",  "Research and Development")
            set_react_select("react-select-11-input", "Research Projects")
            set_react_select("react-select-6-input",  "New")

            # activity codes
            codes_inp = wait.until(EC.presence_of_element_located((By.ID, "react-select-8-input")))
            control = codes_inp.find_element(By.XPATH, "./ancestor::div[contains(@class,'react-select__control')]")
            driver.execute_script("arguments[0].click();", control)
            for code in self.activity_codes:
                codes_inp.send_keys(code)
                codes_inp.send_keys(Keys.ENTER)
            log("activity codes DONE")

            # Search
            search_button = wait.until(EC.element_to_be_clickable(
                (By.XPATH, "//button[normalize-space()='Search']")
            ))
            driver.execute_script("arguments[0].click();", search_button)
            log("DONE OK")

        except Exception as e:
            log(f"ERROR: {type(e).__name__}: {e}")
            try:
                log(f"URL={driver.current_url}")
                log(f"TITLE={driver.title}")
            except:
                pass
            raise


    def process_all_words(self,driver):
        db_data = Db_datos()
        db_data.clear_tables()
        word = 'Unselected'
        self.colect_infoGrant(driver, 20, word)


    def main(self):
        try:
            driver = webdriver.Chrome()
            # Abre la página web
            url = 'https://grants.nih.gov/funding/explore-nih-opportunities'
            driver.get(url)

            driver.execute_script("document.body.style.zoom='25%'")

            time.sleep(3)
            
            if self.use_filters:
                self.apply_filters(driver)


            self.process_all_words(driver)
            
            driver.quit()

            print('Process Is Domestic validation')
            if self.check_is_domestic:
                self.extract_aditional_information()      
        except Exception as e:
            print('Print desde Main', e)
            raise e
