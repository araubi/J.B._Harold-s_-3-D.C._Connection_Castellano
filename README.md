# J.B. Harold 3 – D.C. Connection (MSX2) en castellano

Traducción no oficial al castellano de **J.B. Harold 3 – D.C. Connection** (J.B.ハロルドの事件簿#3 D.C.コネクション, Riverhill Soft, 1989), la tercera aventura policiaca de J.B. Harold para MSX2.

El repositorio **no contiene ningún disco**, ni original ni traducido. Contiene tres parches IPS, uno por disco, para tu propia copia del juego japonés. También contiene una guía completa y las fuentes de la traducción.

## Capturas

Versión traducida (v1.0) en openMSX, con un Sony HB-F900.

| | |
|---|---|
| ![Presentación](capturas/01_titulo.png) | ![Nelson Melville](capturas/02_nelson.png) |
| Presentación (en inglés en el original) | Nelson Melville, en el Monumento a Lincoln |
| ![Mapa de Georgetown](capturas/03_mapa.png) | ![Estado de la pesquisa](capturas/04_estado.png) |
| Mapa de Georgetown | Estado de la pesquisa |
| ![Confesión final](capturas/05_final.png) | |
| Confesión final | |

## Los discos necesarios

Los parches parten de los tres discos japoneses de 720 KB (737.280 bytes) con estas sumas:

| Disco | SHA-1 del original | SHA-1 traducido |
|---|---|---|
| 1 de 3 | `9b2919c1c7725458305f8120975d94c2f6524d19` | `2c83a8c15e45e84c86b731d3a71b55a6ef1a8ddb` |
| 2 de 3 | `6a6e5caaf72d3f9285bf5adc11e90ab7242f22c7` | `55f750ce9383ae8fb591cf19d2c5e371546f5be7` |
| 3 de 3 | `c2bf5d6aff3b5b676fccdd010eedd67a4a2523ff` | `b465986a10a2c22031dc299ba588873f47894ff6` |

Hay otros volcados del juego con pistas cambiadas de sitio o con el arranque modificado. Esos no sirven: el disco 1 no arranca o faltan textos.

## Cómo aplicar los parches

1. Descarga los tres parches de la [Release v1.0](https://github.com/araubi/J.B._Harold-s_-3-D.C._Connection_Castellano/releases) o de la carpeta `parche/`.
2. Aplica `DCConnection_ES_Disco1.ips` al disco 1, `DCConnection_ES_Disco2.ips` al disco 2 y `DCConnection_ES_Disco3.ips` al disco 3. Sirven [Rom Patcher JS](https://www.marcrobledo.com/RomPatcher.js/), [Floating IPS](https://github.com/Alcaro/Flips) o el script incluido, que comprueba las sumas antes y después:

        python3 herramientas/aplica_ips.py disco1.dsk parche/DCConnection_ES_Disco1.ips DC_ES_1.dsk

El formato IPS no comprueba el disco de partida. Si usas otra herramienta, compara después la suma SHA-1 con la tabla anterior.

## Cómo jugar

- **Máquina:** MSX2 o superior, con disquetera y 128 KB de VRAM. Los diálogos ya no necesitan la ROM de kanji.
- **openMSX:** `openmsx -machine Sony_HB-F900 -diska DC_ES_1.dsk`. El juego pide los discos 2 y 3 cuando los necesita. Al final vuelve a pedir el disco 1.
- **Controles:** la versión traducida arranca con teclado o joystick (el original usaba el ratón).
  - Los cursores mueven el puntero y la opción del menú. La barra espaciadora elige.
  - La **M** cancela o cierra un menú. ESC y RETURN también.
- **Guardar:** en el hotel, «Descansar» → «Guardar partida». Hay 4 fichas. La partida se guarda en el disco que está en la unidad A.

## Qué está traducido

- Las 3.281 frases del juego: diálogos, narración, llamadas, seguimientos, informes, confesiones, el desenlace y el epílogo.
- Las 199 opciones de los menús y las listas: órdenes, barrios, lugares, personas, pruebas y temas.
- Las fichas de las personas: nombre, edad, sexo, cargo y dirección.
- Las cinco pantallas de caras («¿Quién mató a Edwards?», «¿A quién hay que investigar?»…) y la pantalla «Estado de la pesquisa».
- Los mensajes del sistema (cambio de disco, guardar y cargar) y los del cargador del disco 1.

La presentación y el mapa ya están en inglés en el original y no cambian.

## Guías

- [docs/solucion.pdf](docs/solucion.pdf): guía completa en castellano. Explica las órdenes y el recorrido en seis tramos, hasta la confesión final y la pantalla «END». Incluye cinco avisos para no dejar la partida sin salida.
- [docs/notas_tecnicas.md](docs/notas_tecnicas.md): estructura de los discos, formato del texto y método de la traducción.

## Pruebas

- Un jugador automático jugó la partida en openMSX (Sony HB-F900) con los discos traducidos, de principio a fin. Probó las opciones de cada lugar y de cada persona.
- El desenlace en la tumba de Kennedy, la confesión, el epílogo y la pantalla «END» se comprobaron dos veces.
- Se guardó y se cargó partida en las cuatro fichas. La partida cargada es idéntica a la guardada.

**Sin comprobar:** máquinas reales, MSX2 europeos sin ROM de kanji y MSX turbo R. Sin la ROM de kanji, los mensajes del cargador del disco 1 no salen, porque se siguen escribiendo con ella.

## Contenido

- `parche/DCConnection_ES_Disco{1,2,3}.ips`: los parches, del disco japonés al disco traducido.
- `herramientas/aplica_ips.py`: aplica un parche y comprueba las sumas.
- `herramientas/crea_ips.py`: crea un parche a partir del disco original y del traducido.
- `fuentes/es/trad/*.txt`: la traducción, con el formato `CLAVE|texto`. La clave es el registro y el elemento de la frase original en su bloque.
- `fuentes/es/motor/dc_es.asm`: la rutina de texto, que sustituye a la de kanji, y la de las etiquetas de los menús.
- `fuentes/es/motor/dc_fin.asm`: la rutina de texto del desenlace (disco 1).
- `fuentes/es/caras/glifos.json`: las letras de las pantallas de caras.
- `fuentes/tools/`: los programas que sacan el texto japonés y montan los discos traducidos.
- `docs/`: guía y notas técnicas.

## Cómo generar los discos

Necesitas Python 3, [Pillow](https://python-pillow.org/) y [sjasmplus](https://github.com/z00m128/sjasmplus). Si sjasmplus no está en el PATH, pon su ruta en la variable de entorno `SJASMPLUS`.

1. Copia los tres discos originales en `fuentes/orig/` con los nombres `F1.dsk`, `F2.dsk` y `F3.dsk`.
2. Descarga `SCREEN0.png` de [theNestruo/msxbios-tools](https://github.com/theNestruo/msxbios-tools) (`charset/custom/SCREEN0.png`) y cópialo en `fuentes/es/fuente/`.
3. Ejecuta:

        cd fuentes
        python3 tools/extrae_bloques.py
        python3 tools/build_es.py

`extrae_bloques.py` saca el texto japonés de los discos a `es/jp/`. `build_es.py` monta los discos traducidos en `es/discos/`. El resultado es idéntico byte a byte a los discos de la tabla anterior.

## Créditos

- **Juego original:** Riverhill Soft, 1989. Programa de Shoji Morishita y guion de Rika Suzuki (鈴木理華).
- **Traducción, rutinas, guía y herramientas:** araubi, con la ayuda de Claude (Anthropic).
- **Fuente del texto:** SCREEN0, de Néstor Sancho (theNestruo), del repositorio [theNestruo/msxbios-tools](https://github.com/theNestruo/msxbios-tools). Ese repositorio no indica licencia. Los derechos de la fuente son de su autor, y este repositorio no la incluye.
- **Ensamblador:** sjasmplus, de z00m128 y colaboradores.
- **Emulador de pruebas:** openMSX, del equipo de openMSX.
- Las otras entregas de la serie, también en castellano: [Murder Club](https://github.com/araubi/Murder_Club_Castellano), [Manhattan Requiem](https://github.com/araubi/Manhattan_Requiem_Angels_Flying_in_the_Dark_Castellano) y [Kiss of Murder](https://github.com/araubi/Kiss_of_Murder_Castellano).

## Licencias y avisos

- **Herramientas** (`herramientas/`, `fuentes/tools/`): [MIT](LICENSE).
- **Traducción, rutinas, parches y documentación** (este README, `docs/`, `capturas/`, `parche/`, `fuentes/es/trad/`, `fuentes/es/caras/`, `fuentes/es/motor/`): [CC BY-NC-SA 4.0](LICENSE-DOCS).
- **Juego original:** *J.B. Harold 3 – D.C. Connection* es obra de Riverhill Soft. Sus derechos pertenecen a sus titulares. Este proyecto no distribuye el juego, ni original ni modificado, y no reclama ningún derecho sobre él. Es un homenaje sin ánimo de lucro, sin relación con los titulares. Se retirará si ellos lo piden.
