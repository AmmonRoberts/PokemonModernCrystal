; TM learnset randomizer (see wTMLearnRandMode in ram/wram.asm).
; When enabled, TM compatibility for each species is derived from the save's trainer and
; secret IDs (set at new game) instead of the base data. Each species gets one group
; (hash mod TM_LEARN_RAND_GROUPS) and learns every TM whose index mod TM_LEARN_RAND_GROUPS
; matches that group, so it always learns at least NUM_TMS / TM_LEARN_RAND_GROUPS TMs.
; Other TMs and tutor moves use the same group and extra-chance rules.

assert NUM_TMS % TM_LEARN_RAND_GROUPS == 0

TMLearnRandCanLearn:
; Input:  c = TM or tutor index in TMHMMoves, wCurSpecies = species
; Output: c = 1 if the species can learn the move, 0 otherwise
; Preserves de.
	push de
	ld b, c                    ; b = move index
	ld c, 0                    ; salt 0 draws the species group
	call .Hash
	call .ModGroups
	ld c, a                    ; c = species group
	ld a, b
	call .ModGroups            ; a = move group
	cp c
	jr z, .learnable
	ld a, b
	inc a                      ; salt = move index + 1, never 0
	ld c, a
	call .Hash
	and TM_LEARN_RAND_EXTRA_MASK
	jr z, .learnable
	ld c, 0
	jr .done
.learnable
	ld c, 1
.done
	pop de
	ret

.Hash:
; Input: c = salt. Output: a = TMLearnRandHash(trainer key, wCurSpecies, salt)
	ld a, [wPlayerID]
	ld l, a
	ld a, [wSecretID]
	xor l
	ld l, a
	ld a, [wPlayerID + 1]
	ld h, a
	ld a, [wSecretID + 1]
	xor h
	ld h, a
	jp TMLearnRandHash

.ModGroups:
; Input: a. Output: a = a mod TM_LEARN_RAND_GROUPS
	cp TM_LEARN_RAND_GROUPS
	ret c
	sub TM_LEARN_RAND_GROUPS
	jr .ModGroups

TMLearnRandHash:
; Input: hl = trainer key (wPlayerID ^ wSecretID), c = salt, wCurSpecies = species
; Output: a = 8-bit hash. Preserves bc and de.
; The key is mixed first, then the species goes into the low byte and the salt into the
; high byte, with a mix after each. This keeps neighboring species and TMs uncorrelated.
	call .Mix
	ld a, [wCurSpecies]
	xor l
	ld l, a
	call .Mix
	ld a, c
	xor h
	ld h, a
	call .Mix
	call .Mix
	ld a, h
	ret

.Mix:
; hl = hl * $9E37, hl ^= hl >> 8, hl = hl * $2C1B, hl ^= hl >> 8. Preserves bc and de.
	push bc
	push de
	ld de, $9E37
	call .Mul
	ld a, h
	xor l
	ld l, a
	ld de, $2C1B
	call .Mul
	ld a, h
	xor l
	ld l, a
	pop de
	pop bc
	ret

.Mul:
; hl = hl * de (mod 2^16). Clobbers a, bc, de.
	ld b, h
	ld c, l
	ld hl, 0
	ld a, 16
.mul_loop
	add hl, hl
	sla e
	rl d
	jr nc, .mul_skip
	add hl, bc
.mul_skip
	dec a
	jr nz, .mul_loop
	ret
