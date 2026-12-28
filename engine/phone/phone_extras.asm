EnsurePhoneListFormat::
	ld a, [wPhoneListFormat]
	cp $50
	jr nz, .initialize
	ld a, [wPhoneListFormat + 1]
	cp $4c
	jr nz, .initialize
	ld a, [wPhoneListFormat + 2]
	cp $33
	jr nz, .initialize
	ld a, [wPhoneListFormat + 3]
	cp $32
	ret z
.initialize
	ld hl, wPhoneList + OLD_CONTACT_LIST_SIZE
	ld bc, CONTACT_LIST_SIZE + 1 - OLD_CONTACT_LIST_SIZE
	xor a
	call ByteFill
	ld a, $50
	ld [wPhoneListFormat], a
	ld a, $4c
	ld [wPhoneListFormat + 1], a
	ld a, $33
	ld [wPhoneListFormat + 2], a
	ld a, $32
	ld [wPhoneListFormat + 3], a
	ret

SkipQuietPhoneText::
	; Rematch and swarm scripts announce themselves before displaying text.
	ld a, [wQuietPhoneCall]
	cp 1
	jr nz, .normal
	xor a
	ld [wScriptStackSize], a
	ld a, BANK(Script_QuietPhoneCallEnd)
	ld [wScriptBank], a
	ld a, LOW(Script_QuietPhoneCallEnd)
	ld [wScriptPos], a
	ld a, HIGH(Script_QuietPhoneCallEnd)
	ld [wScriptPos + 1], a
	scf
	ret
.normal
	and a
	ret

Script_QuietPhoneCall::
	memcall wCallerContact + PHONE_CONTACT_SCRIPT2_BANK
	readmem wQuietPhoneCall
	ifequal 2, QuietPhoneCallNotified
Script_QuietPhoneCallEnd::
	callasm FinishQuietPhoneCall
	end

QuietPhoneCallNotified:
	waitbutton
	callasm HangUp
	closetext
	sjump Script_QuietPhoneCallEnd

FinishQuietPhoneCall:
	xor a
	ld [wQuietPhoneCall], a
	farcall InitCallReceiveDelay
	ret

CheckQuietPhoneCall::
	ld a, [wQuietPhoneCall]
	cp 1
	ld a, 0
	jr nz, .done
	inc a
.done
	ld [wScriptVar], a
	ret

QuietPhoneNotify::
	ld a, [wQuietPhoneCall]
	cp 1
	ret nz
	inc a
	ld [wQuietPhoneCall], a
	call ReanchorMap
	farcall RingTwice_StartCall
	ret
