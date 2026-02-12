from adapters.out.browser.nih_scraper import Nih_Process
from application.services.data_versions import Data_Versions
from adapters.out.browser.is_domestic import Is_domestic
from dotenv import load_dotenv


load_dotenv()
## Proceso de descarga del Scraping
activity_codes = [
            'RC2', 'RM1', 'R01', 'R03', 'R13', 'R15', 'R16', 'R18', 'R21',
            'R24', 'R25', 'R34', 'R35', 'R36', 'R44', 'R50',
            'R61', 'R41/R42', 'R43/R44', 'R21/R33', 'R61/R33', 'K99/R00', 'R33', 'R00'
        ]
use_filters=True, 

n = Nih_Process(activity_codes,
        use_filters)
n.main()

## Proceso de validacion Is domestic

is_d = Is_domestic()
is_d.extract_aditional_information()


## Proceso de versionamiento
dv = Data_Versions()
dv.classificator_oportunities()