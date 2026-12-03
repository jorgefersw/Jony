# Estilo y método de los gráficos de @jongonzlz

Revisión de los 246 gráficos de la carpeta `Gráficos @jongonzlz | Notion/` (la 247.ª imagen es un anuncio de
Notion). Los números entre corchetes son su orden en `ls` de esa carpeta (índice de las hojas de contacto),
para poder ir al ejemplo. Lo que aquí se adopta pasa a la skill `grafico-estadistico`; lo que no se
copia está al final, con el motivo.

## 1. Formato y tipografía

- **Horizontal, ~16:9** (mediana 1.024 × 576 px). Fondo blanco, sin marco, rejilla horizontal gris fina,
  sin ejes superior ni derecho. → `nuevo_grafico()` usa 11 × 6,2 pulgadas; `guardar(..., redes=True)` saca
  además una copia 1.600 × 900.
- **Título** en negrita arriba a la izquierda, con tema, ámbito y periodo («Evolución del salario mediano por
  CCAA en términos reales» [156]). A veces es una pregunta («¿Los empresarios españoles pagan poco o la
  productividad es baja?» [56]).
- **Subtítulo** gris con la unidad y la base: «Índice 2008 = 100», «Euros constantes de 2024», «% del coste
  laboral», «Millones de euros constantes 2023» [12, 20, 164].
- **Pie**: «Fuente:» en cursiva con el organismo y la operación o el código (`gov_10a_exp`, `ilc_peps01n`,
  «Encuesta Trimestral de Coste Laboral»); «Elaboración propia a partir de…» cuando hay cálculos; «Nota:» o
  «Notas:» con definiciones, deflactor, empalmes y correcciones; firma en negrita abajo a la derecha [67].
- **Etiquetas de datos** en las barras y en el último punto de cada línea, con el color de la serie
  [16, 58, 75]. Formato español (1.234,5; «28,1k» en Datawrapper).
- **Leyenda** arriba, horizontal, con cuadrados de color, o dentro del panel arriba a la izquierda [3, 7, 38].

## 2. Color y resaltado

- **España resaltada** en rojo entre barras azules, amarillas o grises; el total nacional o la media UE/OCDE en
  otro color o con un recuadro discontinuo [23, 56, 106, 125, 167, 194].
- **Colores con significado fijo** en la descomposición del trabajo: salario neto verde, IRPF rojo,
  cotizaciones del trabajador amarillo claro, cotizaciones de la empresa mostaza [7, 10, 31, 57, 243].
  Españoles rojo / extranjeros naranja en pirámides en espejo [122, 241]. Rojo y verde se usan juntos.
- **Contexto en gris**: el resto de países o comunidades en gris claro y solo los protagonistas en color [52].

## 3. Tipos de gráfico y para qué los usa

| Tipo | Para qué | Ejemplos | En el proyecto |
|---|---|---|---|
| Barras apiladas de descomposición | Del coste laboral al salario neto, por país o por percentil | 7, 10, 31, 57, 109, 243 | barras apiladas + etiquetas |
| Flechas «antes → después» | Cambio por CCAA o país entre dos fechas | 40, 155, 156, 180, 205 | `flechas()` |
| Puntos inicio-fin (mancuerna) | Dos años por categoría, con ambos valores | 25, 62, 185, 215 | `vivienda_esfuerzo_ccaa.py` |
| Índices base 100 en términos reales con eventos | Salario, pensión, vivienda; leyes y cambios de ciclo marcados | 58, 79, 139, 189 | `evento()`, `periodo()` |
| Pequeños múltiplos por país o función | Muchas series con la misma escala | 99, 147, 161, 163 | `vivienda_salarios_ue.py` |
| Pirámides por lugar de nacimiento | Peso de la inmigración y de las segundas generaciones por edad | 2, 14, 97, 100, 138 | `piramide_nacimiento.py` |
| Ranking horizontal ordenado | CCAA, provincias, países, grados; total resaltado | 1, 71, 224 | barras horizontales |
| Curvas por percentil | Distribución de salarios, IRPF marginal y medio por salario bruto | 45, 53, 120, 128, 202 | curvas + áreas |
| Treemap | Composición del gasto o de la deuda | 5, 33, 61 | (no disponible aún) |
| Áreas apiladas | Rentas por tipo, presión fiscal por impuesto | 15, 68, 149 | `stackplot` |
| Descomposición de un cambio | PIB → per cápita → por ocupado → por hora | 55 | cálculo + barras |
| Tabla con colores | Cifras clave de un presupuesto o de cotizaciones | 119, 211, 230 | (fuera de matplotlib) |
| Proyección señalada | Parte proyectada separada por una línea vertical | 9, 29 | `evento()` + supuestos |

## 4. Prácticas de método que se adoptan

1. **Términos reales casi siempre**, con el año de los euros en el subtítulo y el deflactor en la nota (IPC);
   entre países, paridad de poder adquisitivo [7].
2. **Índices base 100** con el año base explícito y elegido con un motivo (2008 antes de la crisis, 2018T2,
   4T2019 antes de la pandemia); los cambios de ciclo se nombran («Burbuja», «Ajuste», «Recuperación»,
   «COVID + inflación») [39].
3. **Leyes y hechos marcados en el tiempo**: entrada en vigor de la Ley de Vivienda, del MEI, de la cuota de
   solidaridad, crisis de inflación [58, 79, 139, 189] → `evento()`.
4. **Lugar de nacimiento además de nacionalidad**, y segundas generaciones cuando el dato existe [0, 2, 14, 64].
5. **Tasas por 100.000 habitantes** del mismo grupo y separadas por sexo [34, 87, 219].
6. **Distribución, no solo la media**: percentiles, deciles, mediana [39, 42, 128, 156].
7. **Descomponer diferencias** en sus factores (poder adquisitivo [143], PIB [55]).
8. **Empalmes de series largas explicados** en la nota (Encuesta de Salarios 1964-2000 → EES/EACL [207]).
9. **Filtros de comparabilidad** en la nota: «países de más de 5 M de habitantes» [3, 37], «se excluye 2020T2
   (encierro)» [169].
10. **Series desestacionalizadas y corregidas de calendario** en datos trimestrales [67].
11. **Datos provisionales** marcados con «(p)» [68, 149].

## 5. Lo que no se copia (y por qué)

| Práctica | Ejemplos | Regla del proyecto |
|---|---|---|
| Doble eje vertical | 24, 46, 78, 130, 153 | Dos paneles o un índice común: dos escalas permiten sugerir cruces que dependen de la escala elegida |
| Fuentes secundarias o de terceros (Fedea, World Income Database, BBVA Research, Observatorio CJE, cuentas de terceros) | 21, 28, 48, 54, 59, 178 | Solo fuentes primarias oficiales; si el dato solo existe procesado, se busca el equivalente oficial |
| Estimaciones propias complejas con supuestos solo en texto | 4, 6, 95 | Todo parámetro que no sea dato va con `supuesto()` y aparece en el pie |
| Títulos irónicos u opinativos («Hay que subir el IRPF», «Y aquí seguimos») | 75, 114, 130 | Título descriptivo o pregunta neutra; la conclusión, en la respuesta y solo si los datos la sostienen |
| Ejes con todas las etiquetas de trimestre o de euro | 46, 53, 76 | Ticks redondos; menos etiquetas |
| Decenas de series de colores sin protagonista | 52, 190, 244 | Protagonistas en color, resto en gris |
| Figuras conceptuales sin datos (esquemas, ejes ideológicos, cuadros de cifras sueltas) | 177, 187, 227 | Fuera del alcance de la regla de procedencia: solo gráficos con datos descargados |
