; D.C. Connection en castellano: texto del final (tumba de Kennedy y epílogo), disco 1. araubi con Claude, 12-12-2026. sjasmplus.
; El programa del final (disco 1, sectores 1296-1331, en 0100h) imprimía cada registro con L121A: hiragana,
; pares JIS y un diccionario (13E0h), dibujados con KNJPRT (16x16) en la página 1, filas 0-15, y copiados a la
; ventana por L12D8 (16 filas de origen -> 11 de destino, con OR en las filas e2, e5, e8, e11 y e14).
; Esta rutina sustituye a L121A (allí se pone JP IMPRIME). Va en C500h, que el final no usa; la carga ARRANQUE
; (en 13E0h, donde estaba el diccionario japonés), llamado desde 0121h.
; Texto: 00 fin, 02 salto de línea (lo pone el montaje), 03h-7Eh letra (fuente FUENTE, 8 bytes por letra,
; letra SCREEN0 de theNestruo, 6 puntos), 7Fh-FFh par BPE (TABLA, 2 bytes por código, recursivo).
; SCREEN 7: 2 puntos por byte; la página 1 empieza en 10000h (fila y -> y*256).

BDOS            equ 0F37Dh
L0AB8           equ 0AB8h       ; carga la entrada A de la tabla 0999h en 8500h
L08B8           equ 08B8h       ; desplazamiento suave de la ventana (se llama en cada letra)
L12D8           equ 12D8h       ; copia la línea de trabajo (C = ancho en celdas de 16 puntos) a la fila (136Ah)
FILA_V          equ 136Ah
COLOR_V         equ 1364h
ESPERA_SCR      equ 0946h
CUENTA_SCR      equ 0947h
SECTOR          equ 1361        ; sectores libres (E5h) del disco 1
NSECT           equ 4
ANCHO           equ 56          ; letras por línea (21 celdas de 16 puntos = 336 = 56 * 6)

; ---------------------------------------------------------------- en el programa del final
        output "dc_fin_a.bin"
        org 13E0h
ARRANQUE:                       ; sustituye a 0121h-012Fh (xor a / call L0AB8 / ldir 8500h->2A69h, 1200h)
        xor a
        call L0AB8
        ld hl,8500h
        ld de,2A69h
        ld bc,1200h
        ldir
        ld de,0C500h
        ld c,1Ah
        call BDOS
        ld de,SECTOR
        ld hl,NSECT*256         ; H = sectores, L = unidad A
        ld c,2Fh
        call BDOS
        ret
FIN_ARRANQUE:

; ---------------------------------------------------------------- en C500h
        output "dc_fin_c.bin"
        org 0C500h
IMPRIME:                        ; HL = registro (lo busca L136B en 2A69h)
        ld (PTR),hl
        xor a
        ld (PILA_N),a
        ld (COL),a
        ld a,(COLOR_V)
        and 0Fh
        ld (TINTA),a
        call LIMPIA
.bucle: call L08B8
        call SIGUIENTE
        or a
        jr z,.fin
        cp 2
        jr z,.salto
        call GLIFO
        ld hl,COL
        inc (hl)                ; el montaje parte las líneas (ANCHO letras como mucho)
        jr .bucle
.salto: call VUELCA             ; como L125D
        ld a,(FILA_V)
        add a,0Dh
        cp 0D0h
        jr c,.s1
        sub 0Ch
.s1:    ld (FILA_V),a
        xor a
        ld (COL),a
        call LIMPIA
        jr .bucle
.fin:   ld a,(ESPERA_SCR)       ; como L12B2
        or a
        jr z,.f2
.f1:    call L08B8
        ld a,(CUENTA_SCR)
        dec a
        jr nz,.f1
        ld a,0Eh
        ld (CUENTA_SCR),a
.f2:    call VUELCA
        ld a,(FILA_V)
        add a,0Dh
        ld (FILA_V),a
        ret

VUELCA: ld c,21
        call L12D8
        jp ESPERA_VDP

; Borra las filas 0-15 de la página 1 (168 bytes = 336 puntos)
LIMPIA: call ESPERA_VDP
        ld h,0
.f:     ld l,0
        call PON_VRAM
        ld b,168
        xor a
.b:     out (98h),a
        nop
        djnz .b
        inc h
        ld a,h
        cp 16
        jr c,.f
        ei
        ret

; H = fila de la página 1, L = byte. Deja el VDP listo para escribir (con DI).
PON_VRAM:
        ld a,h
        rlca
        rlca
        and 3
        or 4
        di
        out (99h),a
        ld a,8Eh
        out (99h),a
        ld a,l
        out (99h),a
        ld a,h
        and 3Fh
        or 40h
        out (99h),a
        ret

; Espera a que acabe el comando del VDP (S#2 bit 0)
ESPERA_VDP:
        di
        ld a,2
        out (99h),a
        ld a,8Fh
        out (99h),a
.e:     in a,(99h)
        rrca
        jr c,.e
        xor a
        out (99h),a
        ld a,8Fh
        out (99h),a
        ei
        ret

; Dibuja la letra A en la columna COL
GLIFO:  ld l,a
        ld h,0
        add hl,hl
        add hl,hl
        add hl,hl
        ld de,FUENTE-3*8
        add hl,de               ; HL = 8 filas de la letra
        ld a,(COL)
        ld b,a
        add a,a
        add a,b
        ld (XB),a
        ld de,FILAS
        ld b,8
.f:     push bc
        ld a,(de)
        inc de
        push de
        ld c,(hl)               ; puntos de la fila (bit 7 = izquierda)
        inc hl
        push hl
        ld h,a
        ld a,(XB)
        ld l,a
        call PON_VRAM
        ld a,(TINTA)
        ld d,a                  ; tinta en el nibble bajo
        rlca
        rlca
        rlca
        rlca
        ld e,a                  ; tinta en el nibble alto
        ld b,3
.p:     xor a
        sla c
        jr nc,.p1
        or e
.p1:    sla c
        jr nc,.p2
        or d
.p2:    out (98h),a
        djnz .p
        ei
        pop hl
        pop de
        pop bc
        djnz .f
        ret

; Filas de origen que L12D8 copia sin mezclar a las filas 2-9 de la línea
FILAS:  db 3,4,6,7,9,10,12,13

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
        ret c
        sub 7Fh
        ld l,a
        ld h,0
        add hl,hl
        ld de,TABLA
        add hl,de
        ld b,(hl)               ; primero
        inc hl
        ld a,(hl)               ; segundo, a la pila
        push bc
        ld c,a
        ld a,(PILA_N)
        ld e,a
        ld d,0
        inc a
        ld (PILA_N),a
        ld hl,PILA
        add hl,de
        ld (hl),c
        pop bc
        ld a,b
        jr .expande

PTR:    dw 0
COL:    db 0
XB:     db 0
TINTA:  db 0
PILA_N: db 0
PILA:   ds 20
TABLA:  ds 129*2                ; la rellena el montaje (build_es.py)
FUENTE:                         ; 124 letras (03h-7Eh) x 8 bytes, las pone el montaje
        ds 124*8
FIN_C500:
        assert FIN_C500 - 0C500h <= NSECT*512
        assert FIN_ARRANQUE <= 175Ch
