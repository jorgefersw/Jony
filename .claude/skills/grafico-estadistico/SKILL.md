---
name: grafico-estadistico
description: Flujo para hacer, replicar o revisar un gráfico estadístico al estilo @jongonzlz (datos oficiales de INE, Eurostat, OCDE…, deflactados y comparados, con fuente, supuestos y nota en el pie; catálogo de estilo en docs/estilo_jongonzlz.md). Úsala siempre que el usuario pida un gráfico, una comparativa, una evolución, «sacar los datos de» algún indicador económico o demográfico, o que opine sobre / rehaga un gráfico de otra persona.
---

# Gráfico estadístico (Jony)

Sigue los pasos en orden. Al final, repasa la **lista de reglas** (sección 8) una por una; en análisis financieros, también la sección 9.

## 1. Definir la pregunta
- ¿Qué indicador exacto? (salario medio vs mediano, bruto vs neto, por persona vs por unidad de
  consumo, por ocupado vs por hora…)
- ¿Ámbito? (España, CCAA, provincias, municipios, UE-27, OCDE) ¿Periodo? ¿Frecuencia?
- ¿Medida? Nivel, variación %, puntos, % del PIB, per cápita, euros constantes, PPA, índice.
- **¿Qué afirmación quiere sostener el gráfico?** Elige una métrica que la mida directamente
  (si el mensaje es «cada vez está más lejos», mide la distancia en años o meses, no solo el precio).
- Si hay ambigüedad que cambia el resultado, pregunta una sola vez; si no, elige la opción
  estándar y dilo en la nota.

## 2. Localizar la tabla con los MCP (ver `docs/fuentes.md`)
- España → MCP `ine` (flujo de 5 pasos) → anota el id de tabla.
- Comparativa europea → MCP `eurostat` (`eurostat_search_datasets` → `eurostat_get_dataset_info`
  → `eurostat_get_dimension_values`) → código y clave de dimensiones.
- Comparativa OCDE → MCP `oecd` (`search_dataflows` → `get_data_structure`). Si su buscador no
  encuentra el dataset, consulta el catálogo SDMX oficial (`sdmx.oecd.org/public/rest/dataflow/<agencia>`).
- Fuentes sin MCP (IGAE, Seguridad Social, AEAT, AIReF, BdE…) → URL del CSV/XLSX oficial.
- **Solo fuentes primarias.** Si el dato que se busca solo existe procesado por un tercero
  (observatorios, blogs, think tanks, microdatos tratados por otra persona), busca el equivalente
  oficial publicado, úsalo y explica en la nota en qué se diferencia. No descargues de dominios
  fuera de `DOMINIOS`; si una web oficial bloquea la descarga automática (403), no la esquives:
  propón al usuario descargarla a mano o una alternativa oficial.

## 3. Descargar y cargar (obligatorio, lo comprueba un hook)
- En el script: `descargar(url_ine(t) | url_eurostat(...) | url_ocde(...) | url, "nombre.ext", descripcion=...)`
  y luego `cargar(fichero, **kwargs_pandas)`. Nunca `read_csv`, `open`, ni números copiados de la
  respuesta de un MCP.
- Usa la respuesta del MCP solo para contrastar: un par de valores deben coincidir con el fichero.
- Ojo con `na_values=[""]`: convierte también las celdas vacías de las columnas de texto en `NaN`
  (filtra con `.isna()`, no con `== ""`).

## 4. Supuestos de escenario (si el gráfico es un cálculo «qué pasaría si»)
- Todo parámetro que no sea un dato oficial (m² de la vivienda, tasa de ahorro, % de entrada,
  precio de partida, tamaño del hogar…) se declara con
  `supuesto(nombre, valor, explicacion, unidad="")` de `estadista.procedencia`.
  - Solo valores escalares: un supuesto no puede servir para colar una serie.
  - La explicación dice de dónde sale o por qué se elige.
  - `guardar()` lo pinta solo en el pie («Supuestos (no son datos oficiales): …»), queda en
    `graficos/procedencia/` y el verificador lo lista.
- Nunca un número suelto en el código que actúe como dato o parámetro: o viene de un fichero, o es
  un `supuesto()`, o es una constante de unidades (1e3, 1e6, 100).
- Si un supuesto domina el resultado (p. ej. el precio de partida), dilo en la nota y, si se puede,
  compara con una alternativa.

## 5. Transformar
- **Inflación (obligatorio).** Todo importe monetario que se compare a lo largo del tiempo va en
  términos reales. Usa `estadista.precios` (`ipc_anual()`, `ipc_anual_ccaa()`, `ipca_anual()`) y
  `procedencia.deflactar(valor, indice, indice_base, "qué índice", base)`, que queda registrado.
  `guardar()` exige declarar `precios=`:
  - `"constantes"`: hay importes en el tiempo y se han deflactado (falla si no se llamó a `deflactar()`).
  - `"ratio"`: se comparan dos series nominales entre sí (precio/salario): la inflación se cancela.
  - `"corrientes"`: solo con `motivo=` explícito (p. ej. un dato de un único año).
  - `"no_monetario"`: personas, %, tasas, recuentos.
  El pie dice solo el tratamiento («Términos reales: a precios de 2024, deflactado con…»).
- Índice para deflactar: IPC general nacional (o el de cada comunidad para datos regionales);
  IPCA de cada país para comparaciones europeas. Otro deflactor (salarios, deflactor del PIB),
  solo si se justifica en la nota.
- Índices nominales (IPV, IPVA, salarios) también se deflactan: «ha subido un 23 %» nominal puede
  ser «0 %» real. Si el resultado cambia de signo o de orden al deflactar, dilo en la nota con
  ambas cifras.
- El efectivo ahorrado sin rentabilidad pierde valor real: en escenarios de ahorro, deflacta el
  saldo acumulado con el IPC del año en que se mide.
- Comparaciones entre países en euros → PPA (o moneda nacional si se comparan índices).
- **Divisas.** No mezclar monedas sin convertir: tipo de cambio oficial (BCE/Eurostat) de la misma fecha
  o media del periodo, y decir cuál. En rentabilidades de activos en otra divisa, el efecto del tipo de
  cambio forma parte del resultado: dilo.
- **Denominador correcto para la pregunta.** Per cápita, por adulto, por ocupado, % del PIB… El
  denominador debe cubrir la misma población que el numerador (edad, residencia, periodo); si no
  puede, dilo en la nota y explica en qué sentido sesga (p. ej. condenados no residentes).
- **Estructura de la población.** Si los grupos comparados tienen distinta edad o sexo y el fenómeno
  depende de ello (delitos, salud, renta, paro), ajusta por edad y sexo (método directo) o, si no hay
  datos para ajustar, dilo en la nota con la dirección del sesgo.
- **Alinear periodos de referencia.** La ECV publica en el año *t* la renta del año *t-1*; la EPA
  da medias anuales; la ETCL es trimestral; el IPV tiene medias anuales y trimestrales. Empareja
  cada dato con el periodo al que se refiere y dilo en la nota.
- **Sin extrapolaciones.** Solo se dibujan periodos con dato publicado. Si el usuario pide
  expresamente proyectar, la tasa va como `supuesto()`, la parte proyectada se dibuja distinta
  (discontinua o con otro color) y el título lo dice.
- **Año base.** Si la conclusión cambia según el año base (pico vs suelo del ciclo), muéstralo o
  da ambas lecturas en la nota.
- **Medidas resumen.**
  - Media o mediana: en distribuciones asimétricas (salarios, renta, pensiones, patrimonio, precios)
    usa la mediana si existe; si solo hay media, dilo y explica que la eleva la cola alta.
  - Da el cambio **absoluto y el relativo** (11,5 → 12,4 años, +8 %).
  - Diferencias entre porcentajes en **puntos** (`pp_signo()`: «+21 pp»), no en %.
  - Varios años: tasa anual **compuesta** (`tasa_compuesta()`), nunca la media aritmética de las
    tasas anuales.
  - Si hay dispersión relevante (CCAA, municipios, percentiles), muéstrala o dala en la nota.
- **Sensibilidad al periodo.** Comprueba en el script si la conclusión cambia con otro año de inicio
  (pico o suelo del ciclo, 2008 frente a 2013) o con otro último año. Si cambia, da ambas lecturas en
  la nota. Con un solo año, compara con los años anteriores para ver si es estable.
- **Estacionalidad.** Datos mensuales o trimestrales: compara con el mismo periodo del año anterior o
  usa series desestacionalizadas oficiales; nunca trimestre contra trimestre en bruto.
- **Tamaño y ruido.** Ninguna tasa o porcentaje sobre pocos casos: umbral como `supuesto()` y celdas
  por debajo sin valor. Encuestas (EPA, ECV, EPF, EES): los cambios pequeños pueden estar dentro del
  error de muestreo; dilo, y usa el error o coeficiente de variación que publica el INE si existe.
- **Faltantes, duplicados y atípicos.** Cuenta los que eliminas y por qué (`assert` + nota).
- **Causalidad.** Un gráfico de dos series en el tiempo no demuestra relación. Si la pregunta es «en
  función de», descompón: cuánto del cambio total se debe a la composición (más población de un
  grupo) y cuánto a las tasas dentro de cada grupo. Busca variables de confusión (edad, sexo, renta,
  región) y comprueba que la conclusión no se invierte al desagregar (paradoja de Simpson).
- **Tasa base.** Junto a un «×3» o «+200 %» da el nivel de partida (de 5,8 a 11,6 por 100.000).
- Pon `assert` en el script para lo que debe cuadrar (componentes que suman el total, años sin
  huecos, códigos que deben existir): si los datos cambian, el script falla en lugar de mentir.

## 6. Dibujar
- Script en `graficos/scripts/<nombre>.py` con `estadista.estilo` (`nuevo_grafico`, `guardar`,
  `guardar_animacion`, `fmt_es`, `num_es`, `separar`). Si hay otros scripts en `graficos/scripts/`,
  úsalos como ejemplo de estilo (en un clon nuevo la carpeta empieza vacía).
- **Título descriptivo** con ámbito y periodo. Si el título afirma algo («cada vez más lejos»,
  «la vivienda sube más que los salarios»), compruébalo en el script con un `assert` sobre los
  datos; si no se sostiene, cambia el título.
- **Estilo de referencia: `docs/estilo_jongonzlz.md`** (revisión de 246 gráficos de @jongonzlz). Resumen:
  - Horizontal ~16:9 (`nuevo_grafico` ya lo usa); título en negrita con tema, ámbito y periodo, o una
    pregunta neutra (nunca ironía ni opinión); subtítulo gris con unidad, base y año de los euros.
  - Etiqueta el último valor de cada línea y el valor de cada barra; leyenda arriba en horizontal.
  - España resaltada (rojo o color principal) frente al resto en azul/gris; total nacional y media UE/OCDE
    distinguidos (color propio o recuadro discontinuo). Rojo y verde se pueden usar juntos.
  - Colores con significado fijo en la descomposición del trabajo: salario neto verde, IRPF rojo,
    cotizaciones del trabajador amarillo claro, de la empresa mostaza.
  - Elige el tipo por la pregunta (tabla de tipos en el documento):
    - cambio entre dos fechas por CCAA o país → `flechas()`;
    - serie con leyes o cambios de ciclo → `evento()` y `periodo()`;
    - muchos países → pequeños múltiplos;
    - inmigración por edad → pirámide por lugar de nacimiento;
    - IRPF o salario por nivel → curva por percentil;
    - coste laboral → barras apiladas neto + IRPF + cotizaciones.
  - No se copia: doble eje vertical (usa dos paneles o un índice), fuentes de terceros, ejes saturados.
  - Presupuestos y flujos («de dónde sale y a dónde va el dinero») → `sankey()` con un flujo de cierre
    (déficit) para que entradas = salidas; ejemplo `sankey_cuentas_publicas.py`.
  - Titular-mensaje («Ahorras, pero cada vez estás más lejos») permitido si un `assert` lo comprueba con
    los datos (no con la proyección).
- Método completo, la exposición como eje: `docs/metodologia.md`.
- Resalta España y la media UE/OCDE; el resto en gris.
- **Leyenda obligatoria** en cada panel (`label=` en cada serie y `ax.legend()`), o `fig.legend()` común,
  o barra de color en mapas de calor. Las etiquetas directas al final de las líneas se mantienen además.
- **Ejes con título y unidad entre paréntesis**: `ejes(ax, "Año (-)", "Tasa de paro (%)")`. Sin unidad:
  «(-)». `guardar()` falla si falta y el verificador lo comprueba.
- Barras: eje desde 0. Si el eje no puede empezar en 0, usa puntos o líneas, no barras.
- Formato numérico español (1.234,5); los años sin separador de miles.
- Marcas de eje en valores redondos (`MultipleLocator`): evita que el redondeo muestre «2, 5, 8».
- Etiquetas que no se pisen: `separar()` para etiquetas al final de líneas.
- Un máximo o mínimo marcado debe ser real, no el primer dato de una serie truncada.
- `guardar()` revisa solapes (textos que se pisan, leyendas que tapan datos, pie que invade un panel),
  genera el texto alternativo y avisa; los avisos salen en el verificador y hay que corregirlos.
  `guardar(..., redes=True)` guarda además `<nombre>_redes.png` en 1.600 × 900 para publicar.
- Encuestas: si hay error de muestreo publicado, dibújalo con `banda_error()`.
- Las cifras de `nota=` salen de variables (`{x}`), no escritas a mano: el verificador avisa.
- `guardar(fig, "x.png", nota=...)` → `graficos/png/`; `guardar_animacion` → `gif/`. El pie
  `Fuente:` se genera del manifiesto (o pásalo con `fuente=`, que debe citar a todos los
  organismos). `Nota:` para definiciones, deflactor, alineación de periodos, rupturas de serie,
  coberturas incompletas, último dato provisional…
- Si existe la skill `dataviz`, consúltala para color y forma.

## 7. Verificar, registrar y entregar
- **Registro de metodología** (`docs/registro_series.md`): toda ruptura de serie, cambio de definición,
  de formato o de cobertura que encuentres (p. ej. UE-28 → UE-27 por el Brexit) y toda decisión de
  medición no obvia se añade allí en el mismo turno, con qué pasa, desde cuándo, cómo se trata en el
  código y qué gráficos afecta. Antes de usar una fuente, léelo: puede que ya esté documentada.
- Ejecuta el script, corrige los avisos de solape y **mira el PNG** (Read) antes de entregarlo.
- Tras crear o cambiar gráficos: `uv run python -m estadista.galeria` (regenera `docs/galeria.md`).
- Datos nuevos publicados: `uv run python -m estadista.actualizar` (informa) y `--aplicar` (descarga, regenera los
  gráficos afectados y enseña qué cifras de las notas cambian).
- `uv run python -m estadista.verificar` debe dar OK (el hook Stop lo exige de todos modos).
- Comprueba a mano 2-3 valores del gráfico contra el CSV descargado y escribe la cuenta.
- Entrega: ruta del PNG, 2-4 frases con lo que muestran los datos (sin causalidades que los datos
  no sostienen), las limitaciones y la fuente con enlace.

## 8. Lista de reglas (repásala antes de entregar)
| # | Regla | Cómo se comprueba |
|---|---|---|
| 1 | Datos solo de ficheros oficiales descargados | `verificar` (manifiesto, AST, procedencia) |
| 2 | Fuente primaria, no intermediarios | revisión: dominio en `DOMINIOS`, ninguna web de terceros |
| 3 | Supuestos declarados y visibles | `supuesto()`; aparecen en el pie y en el informe |
| 4 | Sin extrapolaciones no pedidas | revisión: último periodo = último dato publicado |
| 5 | Periodos alineados (renta *t-1*, trimestres, medias) | nota + código |
| 6 | Importes en el tiempo deflactados (IPC/IPCA) o comparados como ratio | `guardar(precios=...)` + `verificar` |
| 6b | Unidades y base explícitas (€ constantes de qué año, índice, base) | subtítulo y pie automático |
| 7 | Título coherente con los datos | `assert` o título descriptivo |
| 8 | Eje y formato honestos (barras desde 0, ticks redondos, años sin punto) | ver el PNG |
| 9 | Cobertura incompleta declarada (CCAA o países que faltan) | nota + `assert` |
| 10 | Valores comprobados a mano | 2-3 cuentas en la respuesta |
| 11 | Denominador correcto y misma población que el numerador; estructura de edad y sexo ajustada o declarada | código + nota |
| 12 | Medida resumen adecuada (mediana/media), absoluto y relativo, pp frente a %, tasa compuesta | revisión + `pp_signo`, `tasa_compuesta` |
| 13 | Conclusión estable con otro año de inicio/fin (o se dan ambas lecturas) | cálculo en el script + nota |
| 14 | Sin causalidad no demostrada; descomposición composición/tasa si se pregunta «en función de» | revisión + nota |
| 15 | Pocos casos, error muestral, faltantes y atípicos tratados y documentados | `supuesto()` de umbral + nota |
| 16 | Leyenda en cada gráfico | `guardar()` + `verificar` |
| 17 | Ejes con título y unidad «(unidad)» o «(-)» | `guardar()` + `verificar` |
| 18 | Rupturas y decisiones nuevas anotadas en `docs/registro_series.md` | revisión |
| 19 | Sin solapes ni leyendas que tapen datos | `guardar()` (avisos) + ver el PNG |
| 20 | Cifras de la nota calculadas en el código | `verificar` (aviso) |
| 21 | Sin doble eje vertical; sin títulos irónicos u opinativos | revisión |

## 9. Análisis financieros (rentabilidades, inversiones, carteras)
- Rentabilidad **real** (deflactada con el IPC/IPCA) además de la nominal, y si es antes o después de
  comisiones e impuestos; dilo siempre.
- Índices bursátiles: versión con **dividendos reinvertidos** (total return) y benchmark en la misma
  divisa.
- Varios años: CAGR (`tasa_compuesta()`), volatilidad y **drawdown máximo**; si los riesgos difieren,
  rentabilidad ajustada por riesgo (Sharpe o Sortino, con el tipo sin riesgo indicado).
- Sesgo de supervivencia (fondos o empresas desaparecidos), de anticipación (datos no disponibles
  en la fecha de la decisión) y de selección.
- Backtests: costes de transacción, deslizamiento e impuestos; validación fuera de muestra; cuántas
  variantes se probaron. Proyecciones: supuestos con `supuesto()` y análisis de sensibilidad.
- Series largas que crecen de forma exponencial (precios, índices, PIB nominal): escala logarítmica.

## 10. Replicar y calibrar un gráfico de @jongonzlz
1. Búscalo en `docs/catalogo_jon.md` si existe (solo en local: no se publica) (número, fuente, viabilidad). Si es C o D, dilo y propone el
   equivalente oficial; si es B, pide al usuario el acceso que falte (dominio, microdatos, descarga manual).
2. Mira el original a tamaño completo y **reconstruye su método a partir de sus cifras**: qué trimestre,
   qué deflactor (suele usar el IPC nacional), qué año rotula (renta frente a encuesta), cómo redondea.
3. Script `graficos/scripts/replica_<nº>_<tema>.py`: su estilo, sus supuestos con `supuesto()` (incluido el
   año, para poder comparar), nuestras reglas. La nota dice «Réplica del gráfico de @jongonzlz (catálogo #nº)».
4. Compara cifra a cifra y anota en `docs/calibracion.md` qué coincide, qué no y por qué (versión de datos,
   deflactor, población, fuente de terceros). Marca el estado en el catálogo. Una lección nueva va a la lista
   de lecciones de la calibración y, si es una regla general, a `docs/metodologia.md`.

## 11. Revisar o replicar un análisis o gráfico ajeno
1. **Reconstruye el modelo**: qué variables usa, de qué fuente, con qué supuestos. Reproduce 1-2
   cifras del gráfico con datos oficiales para confirmar que lo has entendido.
2. **Audítalo** con la lista de la sección 8 (y la 9 si es financiero): fuentes secundarias, supuestos
   sin fuente, extrapolaciones, periodos desalineados, inflación, denominador, medida resumen,
   sensibilidad al periodo, causalidad, coherencia entre título y cifras. Recalcula 1-2 cifras clave.
   Formato de la revisión:
   - **Veredicto** (1-2 frases): fiable / fiable con reservas / no fiable, y por qué.
   - **Problemas por gravedad**: 🔴 cambia la conclusión · 🟠 distorsiona la magnitud · 🟡 presentación.
     Para cada uno: qué ocurre (cita la cifra), por qué es un problema, cómo corregirlo y, si se
     puede, el impacto calculado con datos oficiales («+45 % nominal ≈ +12 % real con el IPC del INE»).
   - **Lo que está bien hecho** (breve) e **información que falta**.
   - No inventes datos (IPC, tipos de cambio, benchmarks): si no los tienes, dilo. No suavices los
     problemas graves; omite los puntos de la lista que no aplican.
3. **Rehazlo** con las reglas, manteniendo sus supuestos (como `supuesto()`) para que la
   comparación sea justa, y añade la métrica que responde a la pregunta del título si falta.
4. **Explica las diferencias** con el original: qué cambia por fuente, por supuestos o por periodo.
   Sé respetuoso: critica el método, no a la persona, y cita a @jongonzlz como autor del original.
