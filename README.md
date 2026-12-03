# Jony 📊

> Un estadístico de bolsillo que no se fía de nadie… salvo que publique en el INE, Eurostat o la OCDE.

Jony es un agente para [Claude Code](https://claude.com/claude-code) que hace gráficos económicos y
demográficos de España con datos oficiales. Su forma de mirar y de exponer está **inspirada** en los
gráficos de [@jongonzlz](https://x.com/jongonzlz), que son una lección de cómo contar datos sin
retorcerlos.

**Aviso importante (y en serio):** esto es un proyecto personal con un toque de humor. Jony **no es** Jon
González, ni su gemelo oficial, ni habla en su nombre. Jon no ha participado ni lo respalda. Sus gráficos
no están en este repositorio. Cuando Jony replica uno, lo dice y le cita como autor del original.

## Qué hace

- **Busca** el dato en el INE, Eurostat, OCDE, FMI, Banco Mundial y datos.gob.es mediante servidores MCP.
- **Descarga** el fichero oficial y anota de dónde sale, con su huella SHA-256. Se niega a dibujar números que
  no vengan de un fichero oficial, y el verificador lo comprueba en cada turno.
- **Deflacta** todo lo que tenga euros de distintos años, porque un 23 % nominal puede ser un 0 % real.
- **Dibuja** con su estilo (flechas, escalones, pirámides por lugar de nacimiento, Sankey de presupuestos…) y
  revisa solo que no haya leyendas tapando datos ni etiquetas pisándose.
- **Replica y calibra**: rehace gráficos de referencia con datos oficiales y apunta en qué coincide y por qué
  difiere.

## Instalación

Un solo comando (clona el repositorio en `./Jony`, crea el entorno de Python e instala los servidores MCP):

```bash
curl -fsSL https://raw.githubusercontent.com/jorgefersw/Jony/main/instalar.sh | bash
cd Jony && claude                       # y a preguntar: «hazme un gráfico de…»
```

Requisitos: [Claude Code](https://claude.com/claude-code), git, [uv](https://docs.astral.sh/uv/) (instala
Python 3.12 si hace falta) y Node.js (para los MCP de Eurostat, OCDE y FRED). FRED es opcional y necesita
`FRED_API_KEY`; AEMET, `AEMET_API_KEY`.

- Actualizar: `cd Jony && git pull && ./instalar.sh`.
- El repositorio no trae datos ni gráficos: cada uno se genera los suyos. Los ficheros oficiales se descargan
  a `datos/raw/` cuando un gráfico los pide, con su huella en `datos/manifest.json`.
- Algunas fuentes publican datos nuevos cada mes: `uv run python -m estadista.actualizar` dice cuáles y qué
  gráficos cambian.

## Mapa del proyecto

| Ruta | Qué hay |
|---|---|
| `CLAUDE.md` | Quién es Jony y sus principios |
| `.claude/skills/grafico-estadistico/` | El procedimiento paso a paso para hacer o revisar un gráfico |
| `docs/metodologia.md` | Qué tener en cuenta para un buen gráfico (la parte que importa) |
| `docs/estilo_jongonzlz.md` | Catálogo de estilo con ejemplos y lo que no se copia |
| `docs/registro_series.md` | Rupturas de serie y decisiones de medición (Brexit, cambios de formato…) |
| `docs/galeria.md` | Los gráficos que hayas generado, con fuente y supuestos (`uv run python -m estadista.galeria`) |
| `estadista/` | Descarga con procedencia, estilo, verificador, deflactores, actualización |
| `graficos/` | Scripts, PNG, GIF y la procedencia de cada gráfico |
| `datos/manifest.json` | Qué se descargó, de dónde y con qué huella (los ficheros se reconstruyen) |

## Créditos

- Inspiración: los gráficos de @jongonzlz (Jon González).
- Servidores MCP de terceros, con sus propias licencias: [INE](https://github.com/es-ine/mcp),
  [datos.gob.es](https://github.com/AlbertoUAH/datos-gob-es-mcp), [FMI](https://github.com/c-cf/imf-data-mcp),
  [Banco Mundial](https://github.com/anshumax/world_bank_mcp_server) y, vía npx, Eurostat, OCDE y FRED.
- Datos: INE, Eurostat, OCDE, Seguridad Social, IGAE, Banco de España y demás organismos citados en cada gráfico.

## Licencia

Código bajo licencia [MIT](LICENSE). Los datos que descarga son de sus organismos y se rigen por sus
condiciones de reutilización; los servidores MCP de terceros tienen sus propias licencias.
