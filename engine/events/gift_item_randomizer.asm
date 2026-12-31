; wScriptVar contains the original item and receives the selected item.
RandomizeGiftItem::
	ld a, [wGiftItemRandMode]
	and a
	ret z
.Roll:
	ld a, NUM_RANDOMIZABLE_ITEMS
	call RandomRange
	ld e, a
	ld d, 0
	ld hl, RandomizableItems
	add hl, de
	ld a, [hl]
	cp TM_HEADBUTT
	jr z, .Roll
	cp TM_ROCK_SMASH
	jr z, .Roll
	ld [wScriptVar], a
	ret
