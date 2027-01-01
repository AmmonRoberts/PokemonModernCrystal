; wScriptVar contains the original item and receives the selected item,
; or NO_ITEM when gifts are disabled.
RandomizeGiftItem::
	ld a, [wGiftItemRandMode]
	cp GIFT_ITEM_RAND_STANDARD
	ret z
	cp GIFT_ITEM_RAND_DISABLED
	jr z, .Disabled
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
.Disabled:
	xor a
	ld [wScriptVar], a
	ret

GiftItemsDisabledText::
	text "Gift items are"
	line "disabled."
	done
