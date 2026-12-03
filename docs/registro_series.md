# Registro de series: rupturas, cambios de definición y decisiones de medición

Este fichero recoge **todo cambio en cómo se mide algo** (rupturas de serie, cambios de definición,
de formato o de cobertura) y **toda decisión metodológica** tomada al hacer los gráficos. Es
obligatorio: cuando se descubre algo nuevo, se añade aquí en el mismo turno (ver la skill
`grafico-estadistico`, sección 7). Cada entrada dice qué pasa, desde cuándo, cómo se trata en el
código y qué gráficos afecta.

Formato de cada entrada: **Qué** · **Desde** · **Tratamiento** · **Afecta a** · fecha de registro.

---

## 1. Rupturas de serie y cambios de definición en las fuentes

### 1.1 Brexit: la UE pasa de 28 a 27 países (INE, Estadística de Condenados)
- **Qué:** hasta 2019 la estadística de condenados agrupa a los extranjeros europeos en «UE-28 sin
  España» (con Reino Unido) y «Europa menos UE-28»; desde 2020, en «UE-27_2020» y «Europa menos
  UE-27_2020». Reino Unido pasa de un grupo a otro. Los grupos que no aplican salen con valor 0.
- **Desde:** 2020 (salida del Reino Unido el 31-1-2020).
- **Tratamiento:** cada año se usa la definición vigente, **la misma en numerador y denominador**
  (la ECP publica ambas agrupaciones). Se detecta solo: si «UE-27_2020» suma 0 ese año, se usa UE-28.
  La nota del gráfico lo dice.
- **Afecta a:** `condenados_nacionalidad.py` (estabilidad 2013-2025), `condenados_ajustada_serie.py`.
- Registrado: 2026-11-26.

### 1.2 Seguridad Social: tres formatos del fichero de pensiones en vigor
- **Qué:** el fichero mensual «Pensiones en vigor por régimen, clase y sexo» cambia de estructura:
  hasta mediados de 2020 (`REG3…`) da número y pensión media por sexo y no hay total; en 2020-2021
  (`REG2…`/`REG…`) hay varias hojas y la buena es «REG3»; desde 2022 la hoja «Régimen_clase» da
  número e importe total. Hasta 2012 existían los regímenes Agrario y de Empleados de hogar
  (integrados después en el General); el «Total sistema» es comparable.
- **Tratamiento:** `estadista/seguridad_social.py` detecta el formato; en el antiguo la media se
  pondera por número de pensiones de cada sexo; en el nuevo es importe / número, con `assert` contra
  la media publicada.
- **Afecta a:** `pensiones_salarios_reales.py`, `pensiones_altas_vigor.py`.
- Registrado: 2026-11-26.

### 1.3 Seguridad Social: no hay serie larga en un único fichero
- **Qué:** las «Series de pensiones en vigor» solo cubren los últimos 5 años (2022-2026).
- **Tratamiento:** serie 2008-… construida con el fichero de **julio de cada año** del «Histórico de
  estadísticas de pensiones publicadas» (foto a mitad de año, comparable con medias anuales).
- Registrado: 2026-11-26.

### 1.4 INE, ECP: periodicidad semestral hasta 2020, trimestral después
- **Qué:** la tabla 56938 tiene 1 de enero y 1 de julio hasta 2020 y cuatro fechas al año después.
- **Tratamiento:** denominadores anuales siempre a **1 de julio** (mitad de año); pirámides a 1 de enero.
- Registrado: 2026-11-26.

### 1.5 INE, EES: valores con signo negativo en «Menos de 20 años»
- **Qué:** la tabla 28189 publica salarios negativos para ese grupo en 2011-2017, 2020 y 2021. Un
  salario no puede ser negativo: es una marca de la tabla (presumiblemente baja fiabilidad), no un dato.
- **Tratamiento:** se excluye el grupo y se dice en la nota; `assert` de que no quedan negativos.
- **Afecta a:** `salarios_distribucion_edad.py`. Registrado: 2026-11-26.

### 1.6 INE, IPVA (tabla 59060): sin País Vasco ni Navarra
- **Qué:** el índice de alquiler se elabora con IRPF de régimen común; no hay municipios de las
  haciendas forales (provincias 01, 20, 31, 48). Bilbao no aparece.
- **Tratamiento:** `assert` de que no aparecen (si el INE los añade, el script avisa) y nota.
- **Afecta a:** `vivienda_alquiler_municipios.py`.

### 1.7 INE, ECV: la encuesta del año *t* recoge la renta del año *t − 1*
- **Tratamiento:** se desplaza un año el índice de la renta para emparejarla con el año al que se refiere.
- **Afecta a:** `vivienda_ahorro_entrada.py`.

### 1.8 OCDE, Taxing Wages: las medias no se descomponen exactamente
- **Qué:** en `OECD_REP` y `EU22OECD` cada componente (IRPF, cotizaciones) es la media de su tasa
  entre países, así que no suman la cuña media (diferencia de hasta ~1 pp).
- **Tratamiento:** comprobación estricta solo para España; para las medias, tolerancia y nota.
- **Afecta a:** `cuna_fiscal_evolucion.py`. Registrado: 2026-11-26.

### 1.9 Seguridad Social, altas de jubilación (EVOMOD): último año incompleto
- **Qué:** la columna del año en curso va «a septiembre» (o al mes publicado).
- **Tratamiento:** solo se usan columnas «AÑO aaaa» completas (expresión regular exacta).
- Registrado: 2026-11-26.

### 1.10 Ministerio de Vivienda: descarga bloqueada (403)
- **Qué:** la web del MIVAU rechaza la descarga automática del valor tasado €/m².
- **Tratamiento:** no se esquiva el bloqueo. El precio de partida del escenario de ahorro es un
  `supuesto()`; el gráfico de años de salario por CCAA queda pendiente de descarga manual.

### 1.12 Deflactor regional frente a nacional: puede cambiar el sentido del resultado
- **Qué:** al pasar el salario mediano de 2008 a euros de 2023, usar el IPC de cada comunidad o el nacional
  mueve el punto de partida hasta 850 € (Canarias) y cambia el signo de la variación en 6 comunidades
  (Asturias, Canarias, Madrid, Murcia, País Vasco, La Rioja). El gráfico #156 de @jongonzlz usa el nacional.
- **Tratamiento:** regla del proyecto: IPC de cada comunidad para datos regionales; si el resultado
  depende del deflactor, se dice en la nota con las comunidades afectadas (calculado en el código).
- **Afecta a:** `salario_mediano_ccaa_flechas.py`, `salario_real_ccaa.py`. Registrado: 2026-11-27.

### 1.11 Datos provisionales y años incompletos
- ETCL: el último año solo tiene los trimestres publicados → solo se usan años con 4 trimestres.
- EES: último año publicado 2024 (se publica con ~2 años de retraso).

---

## 2. Decisiones de medición (cómo se mide en este proyecto)

| Decisión | Motivo | Dónde |
|---|---|---|
| Importes en el tiempo siempre en euros constantes con el IPC general nacional (o el de cada CCAA para datos regionales; IPCA por país para la UE) | Comparar poder adquisitivo; obligatorio por código (`guardar(precios=...)`) | todos |
| Pensión anual = media mensual × 14 pagas; salario = coste salarial mensual × 12 | Pagas legales; el coste salarial de la ETCL ya prorratea extras | `pensiones_salarios_reales.py` |
| Pensión media del **total sistema** (incluye SOVI) | Es la cifra oficial agregada; el SOVI la reduce ligeramente y se dice | pensiones |
| La pensión media en vigor tiene **efecto composición** (entran pensiones más altas que las que salen) | No es lo que cobra un jubilado concreto | nota de ambos gráficos de pensiones |
| Condenas: **nacionalidad**, no origen ni lugar de nacimiento | Es la única variable que publica el INE; los nacionalizados cuentan como españoles | condenados, libertad sexual |
| Denominador de condenas: residentes **de 18 y más años** a 1 de julio | Los condenados de la estadística son adultos | condenados |
| Ajuste directo por **edad y sexo** con población estándar **fija** (todos los adultos del último año) | La población extranjera es más joven y masculina; estándar fijo para comparar años | `condenados_ajustada_serie.py` |
| El tipo de delito **no** se puede ajustar por edad | El INE no cruza tipo de delito con edad | nota de `condenados_nacionalidad.py` |
| Mínimo de **30 casos** para mostrar una tasa | Tasas sobre pocos casos son inestables (`supuesto()`) | `condenados_nacionalidad.py` |
| Descomposición composición / tasas en «X en función de Y» | Separar cuánto se debe a más población de un grupo y cuánto a las tasas | `libertad_sexual_nacionalidad.py` |
| Año de la **condena**, no de los hechos | Así lo publica la estadística; los delitos sexuales tienen juicios largos | condenados |
| Sin Ceuta ni Melilla en indicadores finos de la EPA | Muestra muy pequeña | `epa_paro_temporalidad_ccaa.py` |
| EPA en **medias anuales** | Evita la estacionalidad trimestral | EPA |
| Reforma laboral: comparar 2021 con el último año, con 2019 de referencia | 2021 es el último año completo antes de la reforma; 2019, antes de la pandemia (ambos `supuesto()`) | EPA |
| Pirámides: el grupo abierto de edad no se dibuja como barra | Acumula varias edades y deforma la forma; se da en la nota | pirámides |
| Productividad y gasto en % del PIB se declaran `ratio` | Cociente de magnitudes nominales del mismo año | Eurostat |
| Colores neutros para diferencias de gasto | Gastar más o menos no es bueno ni malo en sí | `gasto_cofog_ue.py` |
| Sensibilidad al año de inicio comprobada en el código | Evitar elegir el año que favorece la conclusión | pensiones, salarios |
| Rojo y verde permitidos juntos; sin comprobación automática de daltonismo | Decisión del usuario (2026-11-27): convención de @jongonzlz (neto verde, IRPF rojo) | todos |
| Formato horizontal ~16:9 por defecto | Formato de @jongonzlz y de las redes | `nuevo_grafico()` |
| Réplica de «Ahorras, pero cada vez estás más lejos»: IPV del 4.º trimestre (base 2017T4), ahorro de un año sumado en el periodo siguiente, meses redondeados hacia arriba | Método del original reconstruido a partir de sus cifras (el capital cuadra al euro); renta oficial más parecida a la suya: renta neta media por persona 30-44 (ECV) | `ahorras_mas_lejos_replica.py` |
| Sin doble eje vertical | Dos escalas permiten fabricar cruces; se usan dos paneles o índices | todos |
| Medias frente a medianas: si solo hay media, se dice | Distribuciones con cola alta | salarios, pensiones |
| IRPF 2025: deducción por rendimientos del trabajo (DA 61.ª Ley 35/2006, Ley 5/2025): 340 € hasta 16.576 € brutos, nula desde 18.276 € | El texto consolidado vigente ya muestra la redacción de 2026 (1.033,58 €, hasta 23.171,89 €): para 2025 se usa la versión del BOE del 24-12-2025 (`&p=20251224`) | `estadista/irpf.py` |
| Efecto de la inflación en el IRPF: mismo sueldo real (bruto OCDE del último año deflactado con el IPC) con la ley de cada año frente a la ley de 2016 congelada | Separa lo que hace la inflación sola de lo que hacen los cambios de ley | `irpf_progresividad_en_frio.py` |
| Gasto en mayores = COFOG 10.2 + 10.3 (vejez + supervivencia), sin 10.1 | 10.2 y 10.3 recogen jubilación y viudedad; 10.1 mezcla incapacidad de todas las edades | `gasto_vejez_ue.py` |
| Salario mínimo relativo: mediana (no media) del salario a jornada completa, OCDE MIN2AVE | La media sube con los salarios altos; la mediana es la referencia habitual (índice de Kaitz) | `salario_minimo_mediano_ocde.py` |
| Precio real de compra y alquiler: IPV, IPVA y subíndice de alquiler del IPC, deflactados con el IPC general, 2015 = 100 | El IPVA (IRPF) solo existe desde 2011 y sin forales; el subíndice del IPC alarga la serie pero mide alquileres de la muestra del IPC | `vivienda_compra_alquiler_real.py` |
| Hogares en alquiler = % ECV (mercado + inferior al mercado) × hogares privados EPA (Eurostat lfst_hhnhtych) | No hay recuento anual oficial; ECP solo tiene hogares desde 2021. Ruptura EPA en 2021 | `vivienda_hogares_alquiler.py` |
| Franquismo: PIB per cápita del Banco Mundial (NY.GDP.PCAP.KD, dólares constantes de 2015, tipos de cambio de mercado) desde 1960; referencia = media simple de FR, DE, IT y UK | No hay serie oficial descargable antes de 1960 (autarquía sin datos; Maddison descartado por no ser oficial, decisión del usuario 2026-12-02); PPA del Banco Mundial solo desde 1990 | `franquismo_pib_pc_convergencia.py`, `franquismo_crecimiento_comparado.py` |
| Inflación 1960-1990: Banco Mundial FP.CPI.TOTL.ZG (media anual) para España y los comparados | El IPC del INE desde 1961 (tabla 24077) solo trae valores desde 2002 en la descarga; la tabla 76134 da tasas diciembre sobre diciembre, no comparables con la media anual de otros países | `franquismo_inflacion.py` |
| Gasto público por tramo salarial: asalariados y salario medio por tramo de la AEAT (Mercado de trabajo 2025, tabla HTML; cargar() lee HTML desde 2026-12-03 con permiso del usuario); IRPF y cotizaciones con estadista.irpf sobre el salario medio del tramo; gasto = gov_10a_main TE | La AEAT no publica retenciones por tramo; el IRPF calculado se contrasta con las retenciones reales sobre salarios (+5 %). Incluye cotizaciones de empresa (cuña fiscal, como la OCDE) | `gasto_publico_por_tramo_salarial.py` |
| IVA y especiales por tramo salarial: salario neto × (D211 o D214 de gov_10a_taxag / renta disponible bruta de los hogares B6G de nasa_10_nf_tr), declarado con supuesto() | Cota alta (parte del IVA no recae en hogares) y % fijo que ignora el ahorro creciente con la renta. Sociedades, sucesiones y patrimonio no se reparten por tramo (decisión del usuario 2026-12-03) | `gasto_publico_por_tramo_salarial.py` |

---

## 3. Reglas de presentación

1. Cada gráfico lleva **leyenda** (`ax.legend()` en cada panel, `fig.legend()` común o barra de color
   en mapas de calor). Las etiquetas directas al final de las líneas se mantienen además de la leyenda.
2. Cada eje lleva **título y unidad entre paréntesis**: «Año (-)», «Población (millones de personas)»,
   «Tasa de paro (%)». Si no tiene unidad, «(-)». Lo comprueba `guardar()` y el verificador.
3. Barras desde 0; ticks redondos; años sin separador de miles; formato numérico español.
4. Sin solapes: `guardar()` mide textos, leyendas y pie y avisa (los avisos se corrigen antes de entregar).
5. El pie se parte en líneas para no llegar a la firma.
6. Cifras de la nota calculadas en el código; las que son definiciones (umbral del 40 % de Eurostat) llevan
   `# procedencia: ok <motivo>`.
7. Estilo de referencia y lo que no se copia: `docs/estilo_jongonzlz.md`.
