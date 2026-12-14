# Notas técnicas de la traducción

## Los discos

Los tres discos son de 720 KB y no tienen sistema de ficheros: el juego lee sectores por número. El sector de arranque lleva en 30h el número de disco (01, 02 o 03).

| Disco | Contenido |
|---|---|
| 1 | Arranque y cargador (sectores 0-14), presentación (1269-1295), programa del desenlace (1296-1331) |
| 2 | Etiquetas de menú, texto común, texto de la primera parte del caso, fuente de menús (990-1002), programa principal (1080-1142), gráficos |
| 3 | Texto de la segunda parte del caso y gráficos. No lleva programa |

Los discos 2 y 3 comparten 561 sectores idénticos: el texto común, la mayoría de los decorados y la música.

El programa principal ocupa 0100h-7EFFh y lee los sectores con el BDOS del Disk BASIC (funciones 1Ah y 2Fh). La pantalla es SCREEN 7 (512×212, 16 colores). La página 1 de la VRAM es el borrador donde se dibuja cada línea de texto antes de copiarla a la ventana.

## El texto original

Los diálogos no traen fuente propia. Cada carácter se dibuja con `KNJPRT` de la SUBROM y sale de la ROM de kanji. La codificación mezcla JIS X 0208 (dos bytes), hiragana de un byte (50h-A2h) y 93 palabras de diccionario (A3h-FFh).

El texto está en bloques. Cada bloque tiene registros que empiezan por `01 nn`, unos bytes de guion y el texto, que acaba en `00 00`. Las tablas 4156h (41 entradas) y 424Ch (35 entradas) del programa dan, para cada bloque, el sector, la longitud y el desplazamiento.

## La traducción

- **Extracción:** `tools/extrae_bloques.py` lee las tablas y saca cada bloque a `es/jp/<bloque>.txt`. Cada línea es `registro.elemento|texto`. Los bloques 2A/2B solo están en el disco 2, los 3A/3B solo en el 3, y los CA/CB son iguales en los dos.
- **Traducción:** `es/trad/<bloque>.txt` tiene las mismas claves que el japonés. Hay 3.281 frases. En el texto, `|` fuerza un salto de línea.
- **Rutina de texto** (`es/motor/dc_es.asm`): ocupa el hueco del diccionario japonés (24E4h-285Eh) y sustituye a `KNJPRT`. Dibuja la fuente SCREEN0 de theNestruo, de 6 puntos de ancho, directamente en la VRAM. Caben 69 columnas y 6 líneas, frente a 26 caracteres japoneses.
- **Compresión:** el texto usa un BPE recursivo con 127 códigos (7Fh-FFh) y 12 palabras frecuentes. Cada bloque traducido ocupa entre el 86 % y el 101 % del original.
- **Montaje:** `tools/build_es.py` rehace cada bloque con el guion intacto, lo vuelve a poner en su zona de cada disco y corrige las tablas 4156h y 424Ch.

## Menús y etiquetas

Las 199 etiquetas de los menús tienen su propia fuente de 12×12 y su propio formato: un byte de banderas, hasta 7 códigos y FFh. La traducción las comprime con otro BPE de 128 códigos. Una segunda rutina en 52D1h las deshace y centra el rótulo de las listas. Las letras se dibujan con 6 puntos de ancho para que quepan 18 letras en las órdenes y 23 en los lugares.

Las fichas de partida («0% F. 1») usan cifras ASCII. La rutina de etiquetas copia tal cual el primer byte de la ficha, que es una bandera y no un par BPE.

## Imágenes con texto

- **Pantallas de caras** («¿Quién mató a Edwards?», «¿A quién hay que investigar?»…): son imágenes de la tabla 431Eh, comprimidas con bits de control y máscaras, y luego con un delta XOR. `tools/caras.py` las descomprime y las vuelve a comprimir. `tools/caras_es.py` redibuja los rótulos con letras sacadas de las propias imágenes (`es/caras/glifos.json`). Ocupan un 10 % más, así que `build_es.py` las coloca en los huecos que deja el texto y corrige la tabla.
- **Estado de la pesquisa** (imagen F1h): `tools/estado_es.py` redibuja el título y las cinco etiquetas con la fuente de la propia imagen. Las letras b, p, q, g, E y ó se dibujaron a mano con el mismo trazo. Comprimida ocupa menos que la original y va en su mismo sitio.
- **Rótulos de la presentación** (disco 1, sectores 102-104, mismo formato que las caras): «I Love You… Forever…» y «But…» pasan a «Te amo… Eternamente… Pero…». Las letras se dibujaron una vez con la fuente Candara y están en `es/presenta/*.png`. Los puntos suspensivos se colocan a mano, como en el original. `tools/presenta_es.py` los comprime; ocupan menos que los originales y van en su mismo sitio. El rótulo «J.B.…» no cambia.
- **Entradilla de la pantalla de título** («Ah! Washington…»): es una imagen de 312×178 en el disco 1 (sector 153 + F6Eh), con el mismo formato. La presentación la carga en 9C70h y la hace subir. `tools/entradilla_es.py` saca las letras de la propia imagen: cuadra cada renglón con su texto inglés. Las letras á, é, í, ó, ú, q, j y z se dibujan a mano. La ventana solo enseña hasta la columna 272, así que ningún renglón pasa de ahí (en el original, dos renglones se cortaban). El texto está en `es/trad/entradilla.txt`.
- **Fichas de las personas:** nombre, edad, sexo, cargo y dirección. Van traducidas en `es/trad/fichas.txt` y se colocan en un hueco común de los discos 2 y 3.

## El cargador

El cargador de cada disco (disco 1, sectores 0-14 en 8000h) escribe sus mensajes con `KNJPRT` (SUBROM 01BDh), que usa la ROM de kanji. En un MSX2 sin ella, cada letra sale como un bloque. La v1.1 cambia la rutina de cada letra por `LD A,C` y `CALL GRPPRT` (BIOS 008Dh), y el color pasa de ATRBYT (F3F2h) a FORCLR (F3E9h). El bucle original lee dos bytes por letra; cada letra queda como el par 01h y su código ASCII. Los mensajes están en `es/trad/cargador.txt`.

## El desenlace

El desenlace es un programa aparte del disco 1 (sectores 1296-1331, cargado en 0100h). Tiene su propio texto: el diálogo en la tumba de Kennedy y un epílogo de 104 líneas. La rutina original lo escribía con `KNJPRT`.

`es/motor/dc_fin.asm` tiene dos partes:

- Un arranque en 13E0h hace la carga original y lee la rutina nueva de los sectores libres 1361-1364 del disco 1 en C500h.
- La rutina de C500h sustituye a la impresora original. Usa la fuente SCREEN0 con el mismo BPE y el mismo paso de línea que el original. El diálogo se ajusta a 56 columnas. El epílogo va centrado, con un máximo de 44 letras por línea.

## Comprobaciones

- Los discos generados son idénticos byte a byte a los de la Release.
- `tools/extrae_bloques.py` y `tools/build_es.py` se pueden ejecutar desde un árbol limpio con solo los tres discos originales y `SCREEN0.png`.
