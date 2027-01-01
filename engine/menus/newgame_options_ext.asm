; Overflow handlers for new-game option toggles.
; Resides in "Crystal Features 1 Ext" (bank $21) because "Crystal Features 1"
; (bank $12) is full.  All routines here are called via farcall from CF1.

BerryRandomizationOptionHandler::
	ldh a, [hJoyPressed]
	bit B_PAD_LEFT, a
	jr nz, .Toggle
	bit B_PAD_RIGHT, a
	jr z, .NonePressed
.Toggle:
	ld hl, wRandoFlags
	ld a, [hl]
	xor 1 << RANDFLAG_BERRY_RAND_F
	ld [hl], a
.NonePressed:
	ld a, [wRandoFlags]
	bit RANDFLAG_BERRY_RAND_F, a
	jr nz, .Randomized
	ld de, .Standard
	jr .Display
.Randomized:
	ld de, .Randomized_str
.Display:
	hlcoord 8, 12
	call PlaceString
	ret
.Standard:       db "STANDARD  @"
.Randomized_str: db "RANDOMIZED@"

GiftItemRandOptionHandler::
	ldh a, [hJoyPressed]
	bit B_PAD_RIGHT, a
	jr nz, .Right
	bit B_PAD_LEFT, a
	jr z, .Display
.Left
	ld a, [wGiftItemRandMode]
	and a
	jr z, .WrapLeft
	dec a
	jr .Set
.WrapLeft
	ld a, NUM_GIFT_ITEM_RAND_MODES - 1
	jr .Set
.Right
	ld a, [wGiftItemRandMode]
	inc a
	cp NUM_GIFT_ITEM_RAND_MODES
	jr c, .Set
	xor a
.Set
	ld [wGiftItemRandMode], a
.Display
	ld a, [wGiftItemRandMode]
	ld e, a
	ld d, 0
	ld hl, .Strings
	add hl, de
	add hl, de
	ld a, [hli]
	ld d, [hl]
	ld e, a
	hlcoord 8, 6
	call PlaceString
	ret
.Strings:
	dw .Standard
	dw .Randomized
	dw .Disabled
.Standard:   db "STANDARD  @"
.Randomized: db "RANDOMIZED@"
.Disabled:   db "DISABLED  @"

TMVendorOptionHandler::
	ldh a, [hJoyPressed]
	and PAD_LEFT | PAD_RIGHT
	jr z, .Display
	ld hl, wModFlags
	ld a, [hl]
	xor 1 << MODFLAG_TM_VENDOR_F
	ld [hl], a
.Display
	ld a, [wModFlags]
	bit MODFLAG_TM_VENDOR_F, a
	ld de, .Disabled
	jr z, .Place
	ld de, .Enabled
.Place
	hlcoord 8, 4
	call PlaceString
	ret
.Disabled: db "DISABLED@"
.Enabled:  db "ENABLED @"

PhoneCallsOptionHandler::
	ldh a, [hJoyPressed]
	and PAD_LEFT | PAD_RIGHT
	jr z, .Display
	ld hl, wOptions2
	ld a, [hl]
	xor 1 << PHONE_QUIET
	ld [hl], a
.Display
	ld a, [wOptions2]
	bit PHONE_QUIET, a
	ld de, .All
	jr z, .Place
	ld de, .Events
.Place
	hlcoord 8, 12
	call PlaceString
	ret
.All:    db "ALL   @"
.Events: db "EVENTS@"

WildItemDropOptionHandler::
; Toggles wModFlags MODFLAG_WILD_ITEM_DROP_F.
	ldh a, [hJoyPressed]
	bit B_PAD_LEFT, a
	jr nz, .Toggle
	bit B_PAD_RIGHT, a
	jr z, .NonePressed
.Toggle:
	ld hl, wModFlags
	ld a, [hl]
	xor 1 << MODFLAG_WILD_ITEM_DROP_F
	ld [hl], a
.NonePressed:
	ld a, [wModFlags]
	bit MODFLAG_WILD_ITEM_DROP_F, a
	jr nz, .Enabled
	ld de, .Disabled
	jr .Display
.Enabled:
	ld de, .Enabled_str
.Display:
	hlcoord 8, 14
	call PlaceString
	ret
.Disabled:    db "DISABLED@"
.Enabled_str: db "ENABLED @"

EnemyDamageMultiplierOptionHandler::
; Cycles wEnemyDamageMultiplier: x0.50 / x0.75 / x1.00 / x1.25 / x1.50 / x2.00
	ldh a, [hJoyPressed]
	bit B_PAD_RIGHT, a
	jr nz, .Right
	bit B_PAD_LEFT, a
	jr nz, .Left
	jr .Display
.Right:
	ld a, [wEnemyDamageMultiplier]
	cp 5
	jr z, .WrapToMin
	inc a
	ld [wEnemyDamageMultiplier], a
	jr .Display
.WrapToMin:
	xor a
	ld [wEnemyDamageMultiplier], a
	jr .Display
.Left:
	ld a, [wEnemyDamageMultiplier]
	and a
	jr z, .WrapToMax
	dec a
	ld [wEnemyDamageMultiplier], a
	jr .Display
.WrapToMax:
	ld a, 5
	ld [wEnemyDamageMultiplier], a
.Display:
	ld a, [wEnemyDamageMultiplier]
	ld e, a
	ld d, 0
	ld hl, .Strings
	add hl, de
	add hl, de
	ld a, [hli]
	ld d, [hl]
	ld e, a
	hlcoord 8, 10
	call PlaceString
	ret
.Strings:
	dw .str_050
	dw .str_075
	dw .str_100
	dw .str_125
	dw .str_150
	dw .str_200
.str_050: db "x0.50@"
.str_075: db "x0.75@"
.str_100: db "x1.00@"
.str_125: db "x1.25@"
.str_150: db "x1.50@"
.str_200: db "x2.00@"

StaticRandOptionHandler::
; Toggles wStaticRandMode between STATIC_RAND_STANDARD and STATIC_RAND_RANDOMIZED.
	ldh a, [hJoyPressed]
	bit B_PAD_RIGHT, a
	jr nz, .Toggle
	bit B_PAD_LEFT, a
	jr z, .Display
.Toggle
	ld a, [wStaticRandMode]
	xor 1                      ; toggle between 0 (STANDARD) and 1 (RANDOMIZED)
	ld [wStaticRandMode], a
.Display
	ld a, [wStaticRandMode]
	and a
	ld de, .Standard
	jr z, .PlaceStr
	ld de, .Randomized
.PlaceStr
	hlcoord 8, 12
	call PlaceString
	ret
.Standard:   db "STANDARD  @"
.Randomized: db "RANDOMIZED@"

TMLearnRandOptionHandler::
; Toggles wTMLearnRandMode between TM_LEARN_RAND_STANDARD and TM_LEARN_RAND_RANDOMIZED.
	ldh a, [hJoyPressed]
	bit B_PAD_RIGHT, a
	jr nz, .Toggle
	bit B_PAD_LEFT, a
	jr z, .Display
.Toggle
	ld a, [wTMLearnRandMode]
	xor 1                      ; toggle between 0 (STANDARD) and 1 (RANDOMIZED)
	ld [wTMLearnRandMode], a
.Display
	ld a, [wTMLearnRandMode]
	and a
	ld de, .Standard
	jr z, .PlaceStr
	ld de, .Randomized
.PlaceStr
	hlcoord 8, 14
	call PlaceString
	ret
.Standard:   db "STANDARD  @"
.Randomized: db "RANDOMIZED@"

LevelMoveRandOptionHandler::
	ldh a, [hJoyPressed]
	and PAD_LEFT | PAD_RIGHT
	jr z, .Display
	ld a, [wLevelMoveRandMode]
	xor 1
	ld [wLevelMoveRandMode], a
.Display
	ld a, [wLevelMoveRandMode]
	and a
	ld de, .Standard
	jr z, .PlaceStr
	ld de, .Randomized
.PlaceStr
	hlcoord 8, 4
	call PlaceString
	ret
.Standard:   db "STANDARD  @"
.Randomized: db "RANDOMIZED@"

KantoChallengeOptionHandler::
; Cycles wKantoChallengeLevel through OFF, 1 .. 7 levels per badge (right / left in reverse).
; Nonzero values scale Kanto gym trainer levels by badges owned and add
; extra Pokemon to each gym leader's team.
	ldh a, [hJoyPressed]
	bit B_PAD_RIGHT, a
	jr nz, .Right
	bit B_PAD_LEFT, a
	jr nz, .Left
	jr .Display
.Right:
	ld a, [wKantoChallengeLevel]
	inc a
	cp NUM_KANTO_CHALLENGE_LEVELS
	jr c, .set
	xor a
	jr .set
.Left:
	ld a, [wKantoChallengeLevel]
	and a
	jr z, .WrapLeft
	dec a
	jr .set
.WrapLeft:
	ld a, NUM_KANTO_CHALLENGE_LEVELS - 1
.set:
	ld [wKantoChallengeLevel], a
.Display:
	ld a, [wKantoChallengeLevel]
	ld e, a
	ld d, 0
	ld hl, .Strings
	add hl, de
	add hl, de
	ld a, [hli]
	ld d, [hl]
	ld e, a
	hlcoord 8, 4
	call PlaceString
	ret
.Strings:
	dw .str_off
	dw .str_1
	dw .str_2
	dw .str_3
	dw .str_4
	dw .str_5
	dw .str_6
	dw .str_7
.str_off: db "OFF        @"
.str_1:   db "1 PER BADGE@"
.str_2:   db "2 PER BADGE@"
.str_3:   db "3 PER BADGE@"
.str_4:   db "4 PER BADGE@"
.str_5:   db "5 PER BADGE@"
.str_6:   db "6 PER BADGE@"
.str_7:   db "7 PER BADGE@"
