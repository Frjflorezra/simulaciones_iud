"""Genera el informe academico en Word a partir de resultados reproducibles."""
import csv
import json
from pathlib import Path

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_CELL_VERTICAL_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Cm, Pt, RGBColor
from docx.oxml import OxmlElement
from docx.oxml.ns import qn

BASE = Path(__file__).resolve().parent
S = json.loads((BASE / "resultados" / "resumen.json").read_text(encoding="utf8"))
with (BASE / "resultados" / "replicas.csv").open(encoding="utf-8-sig", newline="") as f:
    R = list(csv.DictReader(f))
P = S["parametros"]
DOC = Document()
sec = DOC.sections[0]
sec.top_margin = Cm(2.1); sec.bottom_margin = Cm(2.1)
sec.left_margin = Cm(2.5); sec.right_margin = Cm(2.5)
styles = DOC.styles
styles["Normal"].font.name = "Aptos"
styles["Normal"].font.size = Pt(10)
styles["Normal"].paragraph_format.space_after = Pt(7)
for name, size in (("Title", 17), ("Heading 1", 13), ("Heading 2", 11)):
    st = styles[name]; st.font.name = "Aptos"; st.font.size = Pt(size)
    st.font.color.rgb = RGBColor(0,0,0); st.font.bold = True
    st.paragraph_format.space_before = Pt(12)
    st.paragraph_format.space_after = Pt(6)

def para(text="", style=None):
    return DOC.add_paragraph(text, style)

def heading(text, level=1):
    DOC.add_heading(text, level)

def f(x, d=2):
    return f"{x:.{d}f}".replace(".", ",")

def table(headers, rows, widths=None):
    t = DOC.add_table(rows=1, cols=len(headers)); t.alignment = WD_TABLE_ALIGNMENT.CENTER
    t.style = "Table Grid"
    for j, h in enumerate(headers):
        t.rows[0].cells[j].text = str(h)
    for row in rows:
        for cell, value in zip(t.add_row().cells, row): cell.text = str(value)
    for i, row in enumerate(t.rows):
        for j, cell in enumerate(row.cells):
            cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
            cell.margin_top = Cm(.1)
            if widths: cell.width = Cm(widths[j])
            for p in cell.paragraphs:
                p.paragraph_format.space_after = Pt(1)
                for run in p.runs: run.font.size = Pt(8.5)
            if i == 0:
                tcPr = cell._tc.get_or_add_tcPr()
                shd = OxmlElement("w:shd"); shd.set(qn("w:fill"), "DCEAF5"); tcPr.append(shd)
                for p in cell.paragraphs:
                    for run in p.runs: run.bold = True
    DOC.add_paragraph().paragraph_format.space_after = Pt(1)

def figure(name, caption):
    p = DOC.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.add_run().add_picture(str(BASE / "graficas" / name), width=Cm(15.0))
    cap = DOC.add_paragraph(caption); cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
    cap.paragraph_format.keep_with_next = False
    for r in cap.runs: r.italic = True; r.font.size = Pt(9)

DOC.add_paragraph("Simulación del pago de parqueaderos en Supercentro", "Title")
para("Francisco Javier Flórez Ramírez  |  29 de noviembre de 2026")
heading("Introducción")
para("Se evaluó si tres cajeros de pago con filas independientes por salida ofrecen una espera aceptable. "
     "La simulación estima servicio, espera y composición de usuarios, compara dos, tres y cuatro cajeros, "
     "y elimina el arranque transitorio antes de decidir. Con el criterio de espera adoptado, tres cajeros resultan suficientes bajo los supuestos descritos.")
heading("Metodología")
heading("Entradas y supuestos", 2)
table(["Tipo", "Participación", "Servicio medio", "Llegada media indicada"],
      [["Rápido", "25 %", "1 min", "3 min"], ["Normal", "20 %", "3 min", "3 min"],
       ["Lento", "27,5 %*", "4 min", "5 min"], ["Muy lento", "27,5 %*", "6 min", "7 min"]])
para("* Se conoce una participación conjunta del 55 % para lentos y muy lentos; el modelo la reparte en partes iguales. "
     "No se dispone de demanda por hora, costos, capacidad máxima ni una meta oficial de servicio.")
para("Para conservar llegadas Poisson y la mezcla 25/20/27,5/27,5, se usó un intervalo exponencial global "
     "con media ponderada 4,65 min, es decir, λ = 0,2151 usuarios/min. En cada llegada se sortea el tipo y una fila uniforme; "
     "el servicio es exponencial con la media del tipo. Los tres cajeros atienden FIFO sin cambios de fila ni deserción. "
     "Las cuatro medias de llegada por tipo no pueden imponerse a la vez con esos porcentajes en un único flujo Poisson; "
     "esta elección debe validarse con registros observados.")
para("La media de servicio es 3,60 min y la carga por cajero es ρ = λE[S]/c: 0,387 con dos, 0,258 con tres y 0,194 con cuatro. "
     "Aunque cada servicio condicionado al tipo es exponencial, su mezcla no es exponencial: el proceso por fila es M/G/1. "
     "La referencia M/M/1 usa una exponencial única de media 3,60 min; se muestra como aproximación y no se confunde con la simulación principal.")
heading("Réplicas y eliminación del estado transitorio", 2)
para(f"Se realizaron {P['replicas_piloto']} réplicas piloto de {P['llegadas_por_replica']:,} llegadas. "
     "Se graficó la media acumulada de espera y se compararon bloques de 500 llegadas con la media tardía. "
     f"Tres bloques consecutivos alcanzaron una desviación relativa máxima de 15 % desde la llegada {P['estabilidad_piloto']}; "
     f"se descartaron de forma conservadora las primeras {P['descarte']} llegadas en cada réplica. "
     "El número de réplicas se eligió cuando el semiancho del intervalo t del 95 % de la espera media "
     f"fue como máximo el 10 % de su media, con un mínimo de 30: se requirieron {P['replicas_elegidas']} réplicas independientes. "
     "Cada réplica aporta 17 500 observaciones posteriores al descarte.")
figure("01_estabilizacion.png", "Figura 1. Estabilización de la media de espera y punto de descarte.")
heading("Resultados")
heading("Atención y espera de cada cajero", 2)
cash = S["cajeros_3"]
table(["Cajero", "Usuarios por réplica", "Servicio medio ± IC95", "Desv. servicio", "Mín.–máx. servicio", "Espera media ± IC95"],
      [[k, f(cash[str(k)]["usuarios"]["media"],0),
        f(cash[str(k)]["servicio_medio"]["media"],3)+" ± "+f(cash[str(k)]["servicio_medio"]["semiancho95"],3),
        f(cash[str(k)]["servicio_desviacion"]["media"],2),
        f(cash[str(k)]["servicio_minimo"],3)+"–"+f(cash[str(k)]["servicio_maximo"],1),
        f(cash[str(k)]["espera_media"]["media"],3)+" ± "+f(cash[str(k)]["espera_media"]["semiancho95"],3)] for k in (1,2,3)])
short = min((1,2,3),key=lambda k:cash[str(k)]["servicio_medio"]["media"])
long = max((1,2,3),key=lambda k:cash[str(k)]["servicio_medio"]["media"])
para(f"En la muestra, el cajero {short} tuvo el menor servicio medio y el cajero {long} el mayor. "
     "La diferencia pequeña proviene del azar y de la composición de usuarios asignados: los cajeros tienen la misma distribución de atención. "
     "La desviación es el promedio de las desviaciones por réplica; los extremos son los valores observados en las 30 réplicas. "
     "El tiempo de sistema es espera más servicio; el promedio para los tres cajeros es "
     f"{f(S['3']['sistema_medio']['media'],2)} min.")
heading("Composición de usuarios", 2)
types = S["tipos_3"]
table(["Tipo", "Usuarios por réplica", "Promedio por cajero", "Fracción", "Servicio medio", "Espera media"],
      [[name, f(types[name]["usuarios"]["media"],1), f(types[name]["usuarios_por_cajero"]["media"],1),
        f(100*types[name]["fraccion"]["media"],2)+" %",
        f(types[name]["servicio_medio"]["media"],2), f(types[name]["espera_media"]["media"],2)] for name in types])
para("Los tiempos están en minutos. Estos conteos corresponden a los 17 500 usuarios posteriores al descarte en cada réplica y suman los tres cajeros. "
     "El promedio por cajero es el total dividido por tres, no una nueva muestra independiente.")
figure("04_calibracion.png", "Figura 2. Proporciones configuradas y observadas en las corridas.")
heading("Escenarios y criterio de decisión", 2)
para("Se adopta como criterio operativo una espera media no mayor de 5 min y un percentil 90 no mayor de 10 min. "
     "Se evalúa también el extremo superior del IC del 95 % de la media, para evitar aprobar una configuración por una fluctuación favorable. "
     "Este criterio es una propuesta de trabajo; no es un requisito declarado por Supercentro.")
table(["Cajeros", "Espera media ± IC95", "Percentil 90 ± IC95", "Más de 5 min", "ρ", "Cola media/cajero"],
      [[c, f(S[str(c)]["espera_media"]["media"],2)+" ± "+f(S[str(c)]["espera_media"]["semiancho95"],2),
        f(S[str(c)]["espera_p90"]["media"],2)+" ± "+f(S[str(c)]["espera_p90"]["semiancho95"],2),
        f(100*S[str(c)]["espera_mayor_5"]["media"],1)+" %",f(S[str(c)]["rho_teorico"],3),
        f(S[str(c)]["cola_media_por_cajero"]["media"],3)] for c in (2,3,4)])
para("La cola media por cajero se estima mediante la ley de Little: Lq = (λ/c)Wq. "
     "Es un promedio temporal, no la longitud máxima observada.")
para("Con dos cajeros el percentil 90 ronda el límite de 10 min y su IC superior lo supera; tres cajeros cumplen "
     "ambas metas con holgura. El cuarto reduce la espera media aproximadamente 0,49 min frente a tres, pero no es necesario "
     "para cumplir el criterio. Se recomienda mantener tres por salida, vigilar horas pico y reconsiderar un cuarto si las mediciones reales "
     "superan el umbral. No se puede justificar una inversión sin datos de costos y demanda horaria.")
figure("03_escenarios.png", "Figura 3. Comparación de espera media e intervalos de confianza.")
heading("Verificación, calibración y validación", 2)
para("Verificación: el algoritmo comprueba que ninguna espera sea negativa, que inicio y fin respeten el orden FIFO por cajero, "
     "y que tiempo de sistema = espera + servicio. No se pierde ninguna llegada. El script verificar.py ejecuta estas pruebas.")
para("Control de parámetros: se contrastan las proporciones observadas con 25 %, 20 %, 27,5 % y 27,5 %, el intervalo entre llegadas "
     "con 4,65 min y las medias de servicio simuladas con 1, 3, 4 y 6 min. La figura 2 ilustra el control de mezcla. "
     "Estos controles verifican la configuración del modelo; no equivalen a un ajuste con observaciones del sistema real.")
es2=2*(.25*1**2+.2*3**2+.275*4**2+.275*6**2)
analytic=(1/4.65/3)*es2/(2*(1-S["3"]["rho_teorico"]))
mm1=S["3"]["rho_teorico"]/(1/3.6-1/4.65/3)
para(f"Validación interna: E[S²] = {f(es2,2)} min² y la fórmula M/G/1 de Pollaczek y Khinchine da "
     f"Wq = λc E[S²] / [2(1−ρ)] = {f(analytic,3)} min con tres cajeros, frente a "
     f"{f(S['3']['espera_media']['media'],3)} min simulados. La aproximación M/M/1 daría {f(mm1,3)} min y subestima "
     "la variación de la mezcla. La validación externa requiere datos históricos de llegadas, clases y tiempos de pago, que no se suministraron.")
figure("05_verificacion_validacion.png", "Figura 4. Secuencia de verificación y validación del modelo.")
heading("Antes y después del descarte", 2)
table(["Cajeros", "Antes, min", "Después, min", "Cambio, min"],
      [[c, f(sum(float(r["espera_media"]) for r in R if int(r["cajeros"])==c and r["periodo"]=="antes")/P["replicas_elegidas"],3),
        f(S[str(c)]["espera_media"]["media"],3),
        f(S[str(c)]["espera_media"]["media"]-sum(float(r["espera_media"]) for r in R if int(r["cajeros"])==c and r["periodo"]=="antes")/P["replicas_elegidas"],3)] for c in (2,3,4)])
para("El algoritmo descarta por índice las llegadas 1 a 2500 de cada réplica y recalcula todas las estadísticas sobre las restantes. "
     "La diferencia antes y después es pequeña porque las colas son relativamente ligeras; aun así, el descarte impide usar "
     "el arranque vacío como si fuera operación permanente.")
figure("02_antes_despues.png", "Figura 5. Media de espera antes y después del descarte transitorio.")
heading("Sensibilidad y limitaciones", 2)
para("Si todo el 55 % no identificado fuese muy lento, el cálculo analítico M/G/1 para tres cajeros daría "
     "aproximadamente 1,91 min de espera media; si fuese lento, daría cerca de 1,17 min. Ambas cifras cumplen la meta media, "
     "pero el percentil 90 y los picos de demanda aún requieren mediciones. La elección de llegada global ponderada, la "
     "asignación uniforme a filas y la ausencia de congestión por horario son supuestos, no hechos observados.")
heading("Conclusiones")
para("Bajo la demanda y mezcla adoptadas, tres cajeros son suficientes: espera media de "
     f"{f(S['3']['espera_media']['media'],2)} ± {f(S['3']['espera_media']['semiancho95'],2)} min "
     f"(IC 95 %) y percentil 90 de {f(S['3']['espera_p90']['media'],2)} min. "
     "La diferencia de servicio entre cajeros es muestral y no evidencia distinta velocidad de equipos. "
     "La próxima decisión operativa debe basarse en llegadas por franja horaria y tiempos reales de interacción, "
     "contrastados con los umbrales acordados.")
para("Cálculos, figuras y pruebas reproducibles: scripts adjuntos en esta carpeta; semilla 20261129.")
out=BASE / "Florez_Francisco_problemaParqueadero.docx"
DOC.save(out)
print(out)
