import pypdf
import json
import re

# Notas musicales a filtrar
NOTAS = re.compile(
    r'^\s*(DO|RE|MI|FA|SOL|LA|SI|REb|MIb|SOLb|LAb|SIb|DO#|FA#|SOL#|LA#|SI#)'
    r'(m|7|9|\+|º|ma7|m7|m6|7\+5|\.|\d)*\s*$',
    re.IGNORECASE
)

# Líneas que son solo números de página o URLs
IGNORAR = re.compile(
    r'^(\d{1,3})$|Descargado de|http://|https://'
)

# Líneas que son solo marcadores de posición de acordes en la guitarra (tablatura)
GUITARRA = re.compile(r'^[|\s\d]+$')

def es_linea_acorde(linea):
    """Detecta si una línea es una nota/acorde musical o basura."""
    linea = linea.strip()
    if not linea:
        return True
    if IGNORAR.search(linea):
        return True
    if GUITARRA.match(linea):
        return True
    # Línea que es SOLO notas musicales separadas por espacios
    if NOTAS.match(linea):
        return True
    # Línea que contiene solo notas musicales (DO RE MI FA SOL LA SI + variantes)
    palabras = linea.split()
    if len(palabras) <= 3:
        partes_musicales = all(
            re.match(r'^(DO|RE|MI|FA|SOL|LA|SI|REb|MIb|SOLb|LAb|SIb|DO#|FA#|SOL#|LA#|SI#)'
                     r'(m|7|9|\+|º|ma7|m7|m6|7\+5|\.|\d)*$', p, re.IGNORECASE)
            for p in palabras
        )
        if partes_musicales:
            return True
    return False

def extraer_texto_pdfs(filepath):
    """Extrae todo el texto del PDF página por página."""
    with open(filepath, 'rb') as f:
        reader = pypdf.PdfReader(f)
        paginas = []
        for i, page in enumerate(reader.pages):
            texto = page.extract_text() or ""
            paginas.append((i + 1, texto))
    return paginas

def parsear_himnos(paginas):
    """Parsea las páginas y extrae himnos con número, título y letra."""
    # Primero unimos todo en un solo texto
    texto_completo = ""
    for num_pag, texto in paginas:
        texto_completo += texto + "\n"

    lineas = texto_completo.split('\n')

    himnos = []
    himno_actual = None
    letra_lines = []

    # Patrón: número de himno seguido de título
    # Ejemplo: "1 Gloria A Dios En Las AlturasGloria A Dios En Las AlturasBis..."
    # También: "10  Grande Amor, Sublime, Eterno..."
    # Y: "250En Esta Reunión..."
    patron_himno = re.compile(r'^(\d{1,3})\s{0,3}([A-ZÁÉÍÓÚÜÑ¡¿].+)')

    for linea in lineas:
        linea_stripped = linea.strip()

        # Detectar nuevo himno
        m = patron_himno.match(linea_stripped)
        if m:
            num_str = m.group(1)
            titulo_raw = m.group(2)
            num = int(num_str)

            # El título a veces se repite 4 veces por el PDF
            # Tomamos solo la primera ocurrencia
            titulo = limpiar_titulo(titulo_raw)

            # Verificar que el num sea un himno válido (1-260 aprox)
            if 1 <= num <= 260:
                # Guardar himno anterior
                if himno_actual is not None:
                    himno_actual['letra'] = limpiar_letra(letra_lines)
                    himnos.append(himno_actual)

                himno_actual = {
                    'numero': num,
                    'titulo': titulo,
                    'letra': ''
                }
                letra_lines = []
                continue

        # Si estamos dentro de un himno, acumular letra
        if himno_actual is not None:
            if not es_linea_acorde(linea_stripped):
                letra_lines.append(linea_stripped)

    # Último himno
    if himno_actual is not None:
        himno_actual['letra'] = limpiar_letra(letra_lines)
        himnos.append(himno_actual)

    return himnos

def limpiar_titulo(titulo_raw):
    """Limpia el título que puede aparecer repetido."""
    # El PDF repite el título 4 veces seguidas
    # Intentamos detectar la repetición
    # Ejemplo: "Gloria A Dios En Las AlturasGloria A Dios En Las AlturasBis..."
    titulo = titulo_raw.strip()

    # Buscar repeticiones: el título se repite, tomamos la primera mitad
    # Estrategia: encontrar la primera subcadena que se repite
    for longitud in range(5, len(titulo) // 2 + 1):
        sub = titulo[:longitud]
        if titulo[longitud:longitud + longitud] == sub:
            return sub.strip()

    # Si no encontramos repetición, devolver como está pero limpiando caracteres raros
    return titulo[:80].strip()  # máximo 80 chars

def limpiar_letra(lineas):
    """Une las líneas de letra, elimina duplicados y formatea."""
    vistas = set()
    resultado = []
    for linea in lineas:
        if linea and linea not in vistas:
            # Filtrar líneas que son solo acordes sueltos que se colaron
            if len(linea) < 3:
                continue
            # Filtrar líneas que son el índice (letra espaciada tipo "S a n t o")
            if re.match(r'^[A-Za-záéíóúüñÁÉÍÓÚÜÑ]\s[a-záéíóúüñ]\s', linea):
                continue
            vistas.add(linea)
            resultado.append(linea)

    return '\n'.join(resultado)

def main():
    filepath = "himnarioAcordes.pdf"
    print(f"Leyendo PDF: {filepath}")
    paginas = extraer_texto_pdfs(filepath)
    print(f"Total de páginas: {len(paginas)}")

    print("Parseando himnos...")
    himnos = parsear_himnos(paginas)

    # Ordenar por número
    himnos.sort(key=lambda h: h['numero'])

    # Eliminar duplicados por número (quedarse con el que tiene más letra)
    himnos_unicos = {}
    for h in himnos:
        n = h['numero']
        if n not in himnos_unicos or len(h['letra']) > len(himnos_unicos[n]['letra']):
            himnos_unicos[n] = h

    himnos_finales = list(himnos_unicos.values())
    himnos_finales.sort(key=lambda h: h['numero'])

    resultado = {
        "himnario": "Himnario con Acordes - Cancionero Cristiano",
        "fuente": "https://cancionero-cristiano.com/wp-content/uploads/2011/09/himnarioAcordes.pdf",
        "total_himnos": len(himnos_finales),
        "himnos": himnos_finales
    }

    out_file = "himnarioAcordes.json"
    with open(out_file, 'w', encoding='utf-8') as f:
        json.dump(resultado, f, ensure_ascii=False, indent=2)

    print(f"\nOK - JSON generado: {out_file}")
    print(f"   Total himnos encontrados: {len(himnos_finales)}")

    # Mostrar los primeros 5 para verificar
    print("\n--- Primeros 5 himnos (preview) ---")
    for h in himnos_finales[:5]:
        print(f"\n[{h['numero']}] {h['titulo']}")
        print(f"  Letra ({len(h['letra'])} chars): {h['letra'][:100]}...")

if __name__ == "__main__":
    main()
