# Metodología de Jony

Qué tener en cuenta para hacer un gráfico estadístico bueno. Está extraído de la revisión de los 246
gráficos de @jongonzlz (Jon González) y de las reglas de rigor de este proyecto. Los números entre
corchetes remiten a `docs/catalogo_jon.md`; el estilo visual detallado está en `docs/estilo_jongonzlz.md`
y las rupturas de serie concretas en `docs/registro_series.md`.

> Los datos los puede tener cualquiera. Lo que hace bueno un gráfico es **la pregunta que responde, la
> medida que elige para responderla y cómo la enseña**, con una aproximación rigurosa a la verdad: que la
> conclusión se sostenga cuando alguien con otros supuestos razonables rehaga la cuenta.

---

## 1. La pregunta antes que el dato

1. **Una idea por gráfico.** El título resume la idea («Ahorras, pero cada vez estás más lejos» [titulares
   de vivienda]; «Pensiones públicas y salarios» [17]). Si caben dos ideas, son dos paneles o dos gráficos.
2. **La medida que responde a la pregunta, no la que está a mano.**
   - «¿Me puedo comprar una casa?» → meses o años de ahorro para la entrada, no el precio del m².
   - «¿Cuánto cuesta un trabajador?» → coste laboral total, no salario bruto [7, 10, 31].
   - «¿Quién gana y quién pierde?» → cambio por percentil o por edad, no la media [39, 191].
   - «¿Es mucho o poco?» → comparación con la UE/OCDE en la misma unidad [3, 22, 145].
3. **La definición exacta**, dicha en el subtítulo o la nota: bruto o neto, por persona, por hogar, por
   unidad de consumo o por perceptor; ocupado, asalariado o a jornada completa; nacionalidad o lugar de
   nacimiento; con o sin estudiantes; contributivas o todas las pensiones [16, 17, 126].
4. **La población correcta.** Edad (16-29, 25-34, 65+), sexo, lugar de nacimiento y segundas generaciones
   («nacido en España de padres nacidos fuera») [0, 2, 97]; CCAA o provincia cuando el agregado esconde
   diferencias [1, 71, 224].

## 2. Rigor: que el número sea el que dice ser

### 2.1 Comparar bien en el tiempo
- **Términos reales siempre que haya euros de distintos años**, con el año de los euros en el subtítulo
  («Euros constantes de 2024») y el deflactor en la nota [12, 20, 30, 67]. Los índices nominales (IPV,
  salarios) también se deflactan.
- **Índice base 100** cuando importa la evolución y no el nivel, con el año base elegido por un motivo y
  dicho: antes de la crisis (2008), antes de la pandemia (4T2019), inicio de una reforma (2018T2) [58, 63, 139].
- **Periodos con nombre**: Burbuja, Ajuste, Recuperación, COVID + inflación [39]; leyes y hechos marcados
  con una línea vertical: Ley de Vivienda, MEI, cuota de solidaridad, crisis de inflación [58, 79, 139].
- **Series largas empalmadas y explicadas** en la nota: qué encuesta cubre cada tramo [207].
- **Trimestres**: corregidos de calendario y desestacionalizados, o comparados con el mismo trimestre del
  año anterior [67]. Excluir trimestres anómalos y decirlo («se excluye 2020T2») [169].
- **Datos provisionales** con «(p)» [68, 149]; **proyecciones** separadas por una línea o con asterisco y la
  tasa supuesta en la nota [9, 29].

### 2.2 Comparar bien entre países y regiones
- **Paridad de poder adquisitivo** para niveles en euros entre países [7, 56, 190].
- **Mismo concepto y misma fuente** para todos los países (Eurostat u OCDE antes que fuentes nacionales).
- **Filtros de comparabilidad** explícitos: «países de más de 5 M de habitantes» [3, 37].
- **España resaltada** y la media UE/OCDE como referencia, no como un país más.

### 2.3 El denominador
- Per cápita, por hogar, por ocupado, por hora, % del PIB, por 100.000 habitantes del mismo grupo: el que
  responde a la pregunta [34, 87, 196].
- **Ajuste por tamaño del hogar** (escala OCDE modificada) cuando se comparan rentas de hogares [96].
- **Descomponer el cociente** cuando el denominador cambia: PIB → per cápita → por ocupado → por hora [55].

### 2.4 Distribución, no solo medias
- Percentiles, deciles, cuartiles y mediana [39, 42, 45, 128, 156, 202]. La media se usa sabiendo que la
  cola alta la eleva, y se dice.
- Curvas por percentil para impuestos y salarios: tipo marginal y medio por salario bruto, la «joroba»
  del IRPF [53, 120, 202].
- Tramos de cuantía cuando importa cuántos hay en cada nivel [91, 115].

### 2.5 Descomponer para explicar
- **Coste laboral = salario neto + IRPF + cotizaciones del trabajador + cotizaciones de la empresa** [7, 10,
  31, 57, 109, 243].
- **Cambio total = cambio por composición + cambio dentro de cada grupo** (más jubilados nuevos con
  pensiones más altas; más población extranjera).
- **Poder adquisitivo por factores** [143]; **gasto público por funciones y su variación** [11, 44, 162, 236].
- **Gasto e impuestos por edad** («La promesa generacional»: lo que cada edad recibe y aporta) [6, 95, 116, 152].

### 2.6 Supuestos a la vista
- Los parámetros de un escenario van en el subtítulo, no escondidos: «75 m² · 2 perceptores · 12 % de
  ahorro · Entrada 20 % + 10 % otros gastos · Precio de referencia 1.600 €/m² en 2017».
- Si un supuesto domina el resultado, se prueba otro valor y se dice.

### 2.7 Comprobar el titular
- El titular es una afirmación sobre los datos: se comprueba en el código (`assert`). Si los datos no lo
  sostienen, se cambia el titular, no los datos.
- Probar otro año de inicio, otro deflactor (nacional frente a regional: puede cambiar el sentido del
  resultado, ver `registro_series.md` 1.12) y otra medida (media frente a mediana).

## 3. Exposición: cómo enseñarlo

### 3.1 Elegir la forma por la pregunta

| Pregunta | Forma | Ejemplos | En Jony |
|---|---|---|---|
| ¿Cómo ha cambiado entre dos fechas, por región o país? | Flechas «antes → después» | 40, 155, 156, 205 | `flechas()` |
| ¿Cómo evolucionan varias series comparables? | Índice base 100 con eventos | 58, 79, 139 | `evento()`, `periodo()` |
| ¿Cuánto falta y cómo se acumula? | Escalones (stairs) con la distancia rotulada | Ahorras… | `ahorras_mas_lejos_replica.py` |
| ¿En qué se va el dinero? ¿De dónde sale? | **Sankey** (flujos) o treemap | 5, 33, 61 | `sankey()` |
| ¿Cómo se reparte un total en partes? | Barras apiladas al 100 % o treemap | 4, 113, 131 | barras apiladas |
| ¿Quién paga qué según cuánto gana? | Curva por percentil o tramo | 45, 53, 202 | curvas |
| ¿Cómo es la población por edad? | Pirámide (por nacimiento o generación) | 2, 14, 100 | `piramide_nacimiento.py` |
| ¿Dónde está España? | Ranking ordenado con España resaltada | 1, 22, 106 | barras horizontales |
| ¿Cómo es en muchos países a la vez? | Pequeños múltiplos con la misma escala | 99, 147 | `vivienda_salarios_ue.py` |
| ¿Dos fechas por categoría con ambos valores? | Mancuerna (puntos inicio-fin) | 25, 62, 185 | `vivienda_esfuerzo_ccaa.py` |
| ¿Qué relación hay entre dos variables entre países? | Dispersión con tamaño y etiqueta | 225, 226 | dispersión |

### 3.2 Títulos, subtítulos y pie
- **Título**: la idea, con tema, ámbito y periodo; o una pregunta que el gráfico responde [56, 104].
  Un titular-mensaje es válido si el script lo comprueba.
- **Subtítulo**: unidad, base, año de los euros y supuestos.
- **Pie**: «Fuente:» con organismo, operación y código de tabla; «Elaboración propia a partir de…» si hay
  cálculos; «Nota:» con definiciones, deflactor, empalmes, coberturas y filtros [67].

### 3.3 Hacer evidente la idea
- **Rotular en el gráfico** lo que importa: el último valor de cada línea, el valor de cada barra, la
  distancia que falta, el máximo real [16, 58, 75].
- **Resaltar al protagonista** (España, el total, la media) y dejar el contexto en gris [52, 125].
- **Colores con significado fijo** (salario neto verde, IRPF rojo, cotizaciones amarillo y mostaza;
  españoles rojo, extranjeros naranja). Rojo y verde se pueden usar juntos.
- **Anotar los porqués** visibles en la serie: leyes, crisis, cambios de método.
- **Quitar lo que no aporta**: ejes saturados, decenas de colores sin protagonista, decimales de más.
- **Formato 16:9**, fondo claro, rejilla tenue, tipografía grande y legible en el móvil.

### 3.4 Sankey para presupuestos y flujos
- Para «de dónde sale y a dónde va el dinero»: ingresos por tipo → total → gasto por función, con el
  déficit como flujo de cierre que hace cuadrar ambos lados.
- El ancho de cada flujo es proporcional al importe; se rotula importe y % del total o del PIB.
- Todo flujo debe cuadrar (`assert` de que entradas = salidas); las partidas pequeñas se agrupan en «Resto»
  y se dice el umbral.
- Ejemplo: `graficos/scripts/sankey_cuentas_publicas.py` (ingresos y gastos de las administraciones
  públicas de España, Eurostat).

## 4. Temas recurrentes (dónde Jon pone el foco)
- **Pensiones y equidad generacional**: pensión media frente a salario, altas frente a stock, déficit
  contributivo, Fondo de Reserva, tasa de reemplazo, gasto por edad [16, 17, 19, 24, 72, 129, 209].
- **Coste laboral y fiscalidad del trabajo**: cuña fiscal, IRPF por tramo, progresividad en frío,
  desincentivos a trabajar más horas [7, 20, 22, 26, 40, 53, 76, 132].
- **Vivienda y jóvenes**: precio frente a salario, emancipación, propiedad por edad, ahorro para la entrada
  [35, 58, 59, 79, 229, 240].
- **Demografía e inmigración**: pirámides por nacimiento, peso de nacidos fuera por edad y región,
  nacimientos, nacionalizaciones [0, 2, 14, 64, 66, 71, 150].
- **Productividad y salarios reales**: PIB por hora y por ocupado, salario medio y mediano real por CCAA
  y edad [41, 55, 103, 156, 196, 203].
- **Gasto público y deuda**: funciones COFOG, variación en términos reales, deuda de la Seguridad Social
  [3, 5, 11, 44, 90, 164, 236].
- **Desigualdad y riqueza**: distribución de renta y riqueza, riqueza por edad, rentas del capital [28, 54,
  68, 107, 124].

## 5. Lo que Jony hace distinto (reglas propias)
- Solo fuentes primarias oficiales (Jon usa a veces Fedea, World Income Database, BBVA Research,
  Observatorio CJE u otras cuentas).
- Sin doble eje vertical: dos paneles o un índice común.
- Proyecciones solo si se piden, marcadas y con la tasa como supuesto; el titular no puede depender de ellas.
- Todo por código y verificable: procedencia, deflactor, leyenda, ejes con unidad, sin solapes.

## 6. Lista corta antes de publicar
1. ¿La medida responde a la pregunta del título?
2. ¿Definición, población, unidad y base están dichas?
3. ¿Términos reales / PPA / denominador correcto?
4. ¿Distribución además de media, si importa?
5. ¿El titular resiste otro año de inicio, otro deflactor y otra medida?
6. ¿Se ve la idea en dos segundos (protagonista resaltado, valores rotulados, nada sobra)?
7. ¿Fuente, nota y supuestos en el pie?
