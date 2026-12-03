# Catálogo de fuentes

Fuentes que usa @jongonzlz en su galería «Gráficos @jongonzlz» (Notion), agrupadas por cómo
accede el agente a ellas. Las marcadas con ✅ se han visto citadas en los pies de sus gráficos;
el resto se deducen del tema del gráfico y hay que confirmarlas al usarlas.

## 1. Con MCP (acceso directo, preferente)

| Fuente | MCP | Para qué la usa jongonzlz | Códigos útiles (verificar siempre con el MCP) |
|---|---|---|---|
| **INE** ✅ | `ine` (local, `ine-mcp/`) | EPA (empleo, paro, nacidos en el extranjero), ETCL ✅ (coste laboral, salarios, horas), Estadística Continua de Población ✅, EPF (gasto de hogares), ECV (pobreza, AROPE, llegar a fin de mes), EES (salario medio/mediano por edad y CCAA), MNP (nacimientos por origen de la madre), IPC (deflactar), Proyecciones de población y hogares, Contabilidad Nacional | Los ids de operación y tabla los da el MCP; no se inventan |
| **Eurostat** ✅ | `eurostat` | Comparativas UE: vivienda, renta disponible, población, gasto COFOG, productividad, paro | `prc_hpi_a` ✅ (precio vivienda), `nama_10_fte` ✅ (salario medio FTE), `nasa_10_ki` ✅ (renta bruta disponible hogares), `gov_10a_exp` (gasto por funciones COFOG), `demo_pjan` (población 1 enero), `une_rt_a`/`une_rt_q` (paro), `nama_10_lp_ulc` (productividad / CLU), `prc_hicp_aind` (IPCA), `spr_exp_sum` (protección social) |
| **OCDE** ✅ | `oecd` | Taxing Wages (cuña fiscal, soltero vs familia con 2 hijos), Pensions at a Glance ✅ (tasa de reemplazo, riqueza de pensión), Revenue Statistics (presión fiscal), horas trabajadas, productividad vs coste laboral, empleo público, fondos de pensiones | Buscar siempre con `search_dataflows` antes de consultar |

## 2. Sin MCP (descarga manual: CSV/XLSX/PDF desde la web oficial)

| Fuente | Qué publica | Dónde |
|---|---|---|
| **IGAE** ✅ | Clasificación funcional del gasto de las AAPP (COFOG España, más reciente que Eurostat) | igae.pap.hacienda.gob.es → Contabilidad Nacional |
| **AIReF** ✅ | Proyecciones de población y de gasto a 2050/2070, Opinión sobre la sostenibilidad de las AAPP | airef.es |
| **Seguridad Social** | Pensiones (número, importe medio, altas), afiliación, cotizaciones, RETA, ingresos/gastos contributivos | seg-social.es → Estadísticas; eSTADISS. Serie larga de pensión media: un fichero `REG…xlsx` por mes en «Histórico de estadísticas de pensiones publicadas» (formato cambia en 2020-2021 y 2022); ejemplo en `graficos/scripts/pensiones_salarios_reales.py` |
| **AEAT** | Estadística de declarantes del IRPF por tramos de renta, recaudación | sede.agenciatributaria.gob.es → Estadísticas |
| **Comisión Europea (DG ECFIN)** ✅ | Ageing Report: proyecciones de gasto en pensiones, cotizantes, pensionistas y dependencia a 2070 (fichas por país en PDF, anexo estadístico) | economy-finance.ec.europa.eu → Ageing Report |
| **Banco de España** | Series históricas, activos financieros, vivienda | bde.es → Estadísticas (BIEST) |
| **Ministerio de Hacienda** | Financiación autonómica (competencias homogéneas), liquidaciones | hacienda.gob.es |
| **Eustat / Ertzaintza** ✅ | Datos del País Vasco (población, detenciones) | eustat.eus; Gobierno Vasco |
| **Ministerio de Universidades (SIIU)** | Inserción laboral de egresados por grado | universidades.gob.es |
| **Magnitudes / series históricas** | Salarios 1964–, presión fiscal 1965– (p. ej. «Magnitudes» de la Seguridad Social, series de Fedea) | Citar la serie exacta |

## 3. MCP complementarios (instalados en `mcps/`, configurados en `.mcp.json`)

| MCP | Origen | Estado (26-11-2026) |
|---|---|---|
| `datos-gob-es` | `AlbertoUAH/datos-gob-es-mcp` @c48def6 (sin búsqueda semántica, que requiere PyTorch) | ✅ probado: `ine_download` de la tabla 15021. AEMET necesita `AEMET_API_KEY` |
| `imf` | `c-cf/imf-data-mcp` @316fcb1 | ✅ probado: `imf_search_databases`. Argumentos dentro de `{"params": {...}}` |
| `world-bank` | `anshumax/world_bank_mcp_server` @4f29eb3 (Python 3.12) | ✅ probado: población de España |
| `fred` | npm `fred-mcp-server@1.2.0` | ⛔ no arranca sin `FRED_API_KEY` (gratis en fred.stlouisfed.org) |

## 4. URLs de descarga para gráficos (`estadista/procedencia.py`)

| Fuente | Función | Formato |
|---|---|---|
| INE | `url_ine(tabla)` → `https://www.ine.es/jaxiT3/files/t/es/csv_bdsc/{tabla}.csv` | `;`, miles con `.`, BOM: `cargar(f, sep=";", thousands=".", decimal=",", encoding="utf-8-sig")` |
| INE (Excel) | `url_ine(tabla, "xlsx")` | xlsx |
| Eurostat | `url_eurostat("prc_hpi_a", "A.TOTAL.I15_A_AVG.ES+EU27_2020")` | SDMX-CSV (`OBS_VALUE`, `TIME_PERIOD`, `geo`…) |
| OCDE | `url_ocde("OECD.ELS.SPD", "DSD_SOCX_AGG@DF_SOCX_AGG", clave)` (clave: un valor por dimensión separado por puntos, según `get_data_structure`; una clave mal formada da 403) | CSV con etiquetas; con clave `all` puede pesar >20 MB, filtra o usa `lastNObservations` |
| Banco Mundial | `url_banco_mundial("SP.POP.TOTL", "ESP")` | JSON → `cargar_json()` |

## 5. Deflactores (`estadista/precios.py`)

| Función | Índice | Uso |
|---|---|---|
| `ipc_anual(region="Nacional")` | IPC general, media anual (INE, tabla 76150) | importes españoles en el tiempo |
| `ipc_anual_ccaa()` | IPC general por comunidad (INE, tabla 76150) | importes regionales |
| `ipca_anual()` | IPCA/HICP general CP00, media anual (Eurostat `prc_hicp_aind`) | comparaciones europeas |

## 6. Tablas y series ya localizadas (usadas en gráficos)

| Tema | Fuente y código | Notas |
|---|---|---|
| Pensión media de jubilación en vigor, serie larga | Seguridad Social, ficheros mensuales `REG…xlsx` (julio de cada año) | `estadista/seguridad_social.py` → `pension_media_jubilacion()`; el formato cambia en 2020-2021 y 2022 |
| Pensión media de las altas de jubilación | Seguridad Social, `EVOMOD<aaaamm>.xlsx` (página EST44), hoja «PENSIÓN MEDIA» | Desde 2017; el último año va «a septiembre» (incompleto) |
| Salario: media y percentiles | INE, EES anual, tabla 28191 | La mediana por edad no se publica; tabla 28189 (edad) solo media. «Menos de 20 años» tiene valores con signo negativo (marca, no dato) |
| Condenados | INE, tablas 26014 (delitos por tipo y nacionalidad) y 25645 (personas por sexo, edad y nacionalidad) | Hasta 2019, grupos UE-28; desde 2020, UE-27 |
| Población por edad simple, nacionalidad y país de nacimiento | INE, ECP, tabla 56938 (350 MB; leer por trozos con `chunksize`) | Trimestral desde 2020, semestral antes; 1 de julio para denominadores anuales |
| Nacionalizaciones | INE, tabla 15021 | Todas las edades |
| Paro por edad y CCAA / temporalidad por CCAA | INE, EPA medias anuales, tablas 66055 y 66050 | Sin Ceuta ni Melilla en indicadores finos (muestra) |
| Cuña fiscal e IRPF medio | OCDE, `DSD_TAX_WAGES_COMP@DF_TW_COMP`: `AV_TW` (% coste laboral), `AV_ITR`, `AV_R_EMPEE_SSC`, `AV_R_EMPER_SSC` (% salario bruto); niveles `AW67/AW100/AW167` | Medias `OECD_REP`, `EU22OECD`: los componentes no suman exactamente la cuña media |
| Gasto público por funciones | Eurostat `gov_10a_exp`, clave `A.PC_GDP.S13..TE.<geo>` | Subfunciones: `GF1002` vejez, `GF0107` intereses |
| Productividad por hora en PPA | Eurostat `nama_10_lp_ulc`, clave `A.PC_EU27_2020_MPPS_CP.NLPR_HW.<geo>` | Índice UE-27 = 100 |

## Microdatos (comprobado 28-11-2026)

- **INE** (EES, EPA, ECV, EPF…): descarga libre en `ine.es/ftp/microdatos/…` (dominio ya admitido), con diseño de
  registro y factor de elevación. Fiables: con los de la EES 2022 se reproducen al céntimo la media (26.948,87 €) y
  la mediana (22.383,11 €) publicadas. Cuidado con: usar siempre el factor de elevación (`FACTOTAL` en la EES); los
  5 salarios más altos y más bajos de cada CCAA están enmascarados (pequeñas diferencias al desagregar); en grupos
  pequeños el error de muestreo es grande; las variables derivadas (días, salario anual, jornada equivalente) se
  calculan con el documento «Obtención de los resultados publicados» que va en el zip.
- **Banco de España, EFF**: microdatos gratuitos pero con registro personal de usuario para uso científico (lo
  tiene que hacer el usuario, no el agente). Traen 5 imputaciones por valor no observado y sobremuestreo de hogares
  ricos: toda cifra debe promediar las 5 réplicas y usar los factores de elevación.
