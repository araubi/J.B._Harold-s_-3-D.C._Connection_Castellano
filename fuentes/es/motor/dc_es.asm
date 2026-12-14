; D.C. Connection en castellano: rutina de texto nueva (araubi con Claude, 1-12-2026). sjasmplus.
; Sustituye a IMPRIME_CADENA (52CEh), que dibujaba con KNJPRT y la ROM de kanji.
; Va en 24E4h-285Eh, donde estaba el diccionario japonés (solo lo usaba IMPRIME_CAR).
; Texto: 00 fin, 01 esperar tecla al final (antes 21h 73h), 02 salto de línea (lo pone el montaje),
; 03h-7Eh letra (= hueco de la fuente de 12x12 en VRAM 1E600h, 18 bytes, bits invertidos),
; 7Fh-FFh par BPE (tabla TABLA, 2 bytes por código, recursivo). Nunca aparecen F9h ni FEh.

VRAM_ESCRIBE    equ 5CC7h       ; HL = dirección (página 0), deja C = puerto de datos
VRAM_LEE        equ 5CEBh       ; HL = dirección con A16=1, deja C = puerto de datos
ESPERA_TECLA    equ 17A5h
POSX            equ 6571h       ; columna en bytes (2 puntos)
POSY            equ 6572h
COLOR           equ 65A3h
F_ESPERA        equ 5436h
FUENTE          equ 0E600h      ; + A16 = 1E600h
ESPERA_VDP      equ 5C7Ch       ; espera a que acabe el comando del VDP (p. ej. el borrado de la ventana)

        output "dc_es.bin"
        org 24E4h

IMPRIME:                        ; HL = texto
        ld a,(hl)
        cp 0F9h
        jr nz,.i1
        inc hl
.i1:    ld (PTR),hl
        xor a
        ld (PILA_N),a
        ld a,(COLOR)
        and 0Fh
        ld b,a
        rlca
        rlca
        rlca
        rlca
        or b
        ld (MASCARA),a
        ld a,(POSX)
        ld (CURX),a
.bucle: call SIGUIENTE
        or a
        jr z,.fin
        cp 1
        jr z,.espera
        cp 2
        jr z,.salto
        call GLIFO
        ld a,(CURX)
        add a,3
        ld (CURX),a
        jr .bucle
.espera:
        ld a,1
        ld (F_ESPERA),a
        jr .bucle
.salto: call BAJA
        ld a,(POSX)
        ld (CURX),a
        jr .bucle
.fin:   call BAJA
        ld a,(F_ESPERA)
        or a
        call nz,ESPERA_TECLA
        ret

BAJA:   ld a,(POSY)
        add a,0Ch
        cp 0D0h
        jr c,.b1
        sub 0Ch
.b1:    ld (POSY),a
        ret

; Devuelve en A el siguiente código de letra (deshace los pares BPE). A = 0 al final.
SIGUIENTE:
        ld a,(PILA_N)
        or a
        jr z,.lee
        dec a
        ld (PILA_N),a
        ld e,a
        ld d,0
        ld hl,PILA
        add hl,de
        ld a,(hl)
        jr .expande
.lee:   ld hl,(PTR)
        ld a,(hl)
        or a
        ret z
        inc hl
        ld (PTR),hl
.expande:
        cp 7Fh
        jr nc,.par
        cp 14h                  ; 14h-1Fh: palabra del diccionario PALABRAS
        ret c
        cp 20h
        ret nc
        sub 14h
        ld b,a
        ld hl,PALABRAS
.salta: ld a,b
        or a
        jr z,.esta
.z:     ld a,(hl)
        inc hl
        or a
        jr nz,.z
        dec b
        jr .salta
.esta:  ld d,h
        ld e,l                  ; DE = principio
.fin:   ld a,(hl)
        or a
        jr z,.mete
        inc hl
        jr .fin
.mete:  dec hl                  ; mete las letras al revés en la pila
        ld a,(hl)
        call METE
        or a
        sbc hl,de
        add hl,de
        jr nz,.mete
        jr SIGUIENTE
.par:   sub 7Fh
        ld l,a
        ld h,0
        add hl,hl
        ld de,TABLA
        add hl,de
        ld b,(hl)               ; primero
        inc hl
        ld a,(hl)               ; segundo, a la pila
        call METE
        ld a,b
        jr .expande

METE:   push hl                 ; A -> pila de códigos pendientes
        push de
        push af
        ld a,(PILA_N)
        ld e,a
        ld d,0
        inc a
        ld (PILA_N),a
        ld hl,PILA
        add hl,de
        pop af
        ld (hl),a
        pop de
        pop hl
        ret

; Dibuja la letra A (6 puntos de ancho, 12 de alto) en (CURX, POSY) de la página 0
GLIFO:  push af
        call ESPERA_VDP
        pop af
        ld l,a
        ld h,0
        add hl,hl
        ld e,l
        ld d,h                  ; 2a
        add hl,hl
        add hl,hl
        add hl,hl               ; 16a
        add hl,de               ; 18a
        ld de,FUENTE
        add hl,de
        call VRAM_LEE
        ld hl,BUF
        ld b,18
        inir
        ei
        ld hl,BUF
        ld a,(POSY)
        ld d,a                  ; fila de pantalla
        ld e,6                  ; 6 parejas de filas
.par:   ld a,(hl)               ; fila par = byte 0
        call FILA
        inc hl
        inc hl
        ld a,(hl)               ; fila impar = byte 2
        call FILA
        inc hl
        dec e
        jr nz,.par
        ret

FILA:   push hl
        push de
        cpl                     ; la fuente guarda los puntos en 0
        ld b,a
        ld h,d
        ld a,(CURX)
        ld l,a
        push bc
        call VRAM_ESCRIBE       ; C = puerto
        pop af                  ; A = byte del glifo (de B)
        ld h,a
        ld b,3
.pt:    ld a,h
        and 88h
        ld l,a
        rrca
        or l
        rrca
        or l
        rrca
        or l
        ld l,a
        ld a,(MASCARA)
        and l
        out (c),a
        rlc h
        djnz .pt
        ei
        pop de
        inc d
        pop hl
        ret

PTR:    dw 0
CURX:   db 0
MASCARA: db 0
PILA_N: db 0
PILA:   ds 40
BUF:    ds 18
TABLA:                          ; 129 pares (7Fh-FFh) que pone el montaje
        ds 129*2
PALABRAS:                       ; palabras 14h-1Fh (acabadas en 0) que pone el montaje
        ds 285Fh-$
FIN:
        assert FIN <= 285Fh

; ---- Segunda parte: hueco de la rutina japonesa (52D1h-5431h; 5432h-5436h siguen siendo variables) ----
        output "dc_es2.bin"
        org 52D1h
; Copia una etiqueta de menú de la VRAM (puerto C) a (HL) deshaciendo los pares BPE, hasta FFh incluido.
; Sustituye al bucle de 4A8Dh. Las etiquetas comprimidas nunca usan el código FFh.
ETIQUETA:
        in a,(c)                ; banderas: tal cual (las fichas de partida llevan 80h, que no es un par)
        ld (hl),a
        cp 0FFh
        ret z
        inc hl
.sig:   in a,(c)
        cp 0FFh
        jr z,.fin
        call .pon
        jr .sig
.fin:   ld (hl),a
        ret
.pon:   cp 7Fh
        jr nc,.par
        ld (hl),a
        inc hl
        ret
.par:   push de
        sub 7Fh
        ld e,a
        ld d,0
        push hl
        ld hl,TABLA2
        add hl,de
        add hl,de
        ld e,(hl)
        inc hl
        ld d,(hl)
        pop hl
        ld a,e
        push de
        call .pon
        pop de
        ld a,d
        call .pon
        pop de
        ret

; Centra el rótulo de las listas con cabecera (4DCEh; la cabecera va rayada, al estilo de las ventanas de Mac):
; HL = etiqueta ya desplegada (banderas, letras, FFh). Hueco útil: bytes 3-65 de la fila (63 bytes, 3 por letra).
CENTRA:
        push hl
        inc hl
        ld a,63
.cuenta:
        ld c,(hl)
        inc c
        jr z,.fin
        sub 3
        inc hl
        jr .cuenta
.fin:   bit 7,a
        jr z,.pos
        xor a
.pos:   srl a
        add a,3
        ld (6571h),a
        pop hl
        jp 5437h                ; MENU_LINEA

TABLA2:                         ; 128 pares (7Fh-FEh) solo para las etiquetas de menú
        ds 128*2
FIN2:
        assert FIN2 <= 5432h
