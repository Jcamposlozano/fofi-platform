# 🚀 Funding Platform – SmartGrant-U

Plataforma modular para la identificación, clasificación y gestión automatizada de oportunidades de financiación científica.

Actualmente el sistema se encuentra en fase inicial con el microservicio , encargado de la recolección y procesamiento de convocatorias del National Institutes of Health (NIH).

## 🎯 Objetivo

El proyecto busca:

- Automatizar la recolección de convocatorias de financiación.
- Clasificar oportunidades según criterios institucionales.
- Reducir tiempos de análisis manual y evaluación de elegibilidad.
- Preparar la información para indexación semántica y búsqueda inteligente.
- Escalar hacia múltiples fuentes internacionales.

## 🧱 Arquitectura

El sistema está construido bajo una arquitectura hexagonal (Ports & Adapters) y organizado en microservicios.

### Estructura general

funding-platform/
  services/
    scraper_nih/
    scraper_nsf/
    scraper_eu/
    orchestrator/
    indexer/
    search_api/
  libs/
  infra/
  scripts/
  docs/

### Estructura interna del servicio 

Ejemplo: scraper_nih

scraper_nih/
  src/scraper_nih/
    domain/          → Reglas de negocio puras
    application/     → Casos de uso y lógica de proceso
    adapters/
      in/            → Entradas (CLI, API, jobs)
      out/
        db/          → Persistencia SQLite
        browser/     → Selenium scraper
    main.py          → Punto de arranque del servicio
  data/              → Base de datos local SQLite
  .env               → Variables de entorno
  pyproject.toml     → Gestión de dependencias (Poetry)

## ⚙️ Tecnologías

- Python 3.11 / 3.12
- Poetry (gestión de dependencias)
- Selenium (web scraping)
- SQLite (persistencia local)
- Pandas (procesamiento de datos)
- Arquitectura Hexagonal

## 🗄️ Base de Datos

Se utiliza SQLite como almacenamiento local.

Ubicación recomendada:

services/scraper_nih/data/nih.db


Configuración mediante variable de entorno:

DATABASE_PATH=data/nih.db

La base de datos se crea automáticamente si no existe.

## 🧠 Flujo de Procesamiento

1. Scraping de convocatorias NIH.
2. Inserción en tabla  (capa Bronze).
3. Clasificación automática de oportunidades aplicables ().
4. Generación de tablas derivadas:

## ▶️ Ejecución

Desde la carpeta del servicio:

cd services/scraper_nih
poetry install
poetry run python src/scraper_nih/main.py

## 🔐 Seguridad

Los archivos de configuración  están excluidos del repositorio mediante:

.env
.env.*

No se almacenan credenciales en el código fuente.

## 📌 Estado Actual

- Scraper NIH funcional
- Persistencia SQLite desacoplada
- Clasificación automática de aplicabilidad
- Gestión de entorno con Poetry

## 🛣️ Próximos Pasos

- Integración con múltiples fuentes internacionales
- Implementación de indexación semántica
- API de búsqueda
- Orquestador central
- Contenerización completa con Docker
