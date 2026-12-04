.syntax unified
.arch armv3
.arm

// The retail AIF relocator runs before this replacement for its zero-init step.
.section .startup,"ax"
.global startup
startup:
    sub r0, lr, #12                 // Runtime image base, called from offset 8.
    ldr r1, =0x34400
    add r1, r0, r1
    ldr r2, =0x6995c
    add r2, r0, r2
    ldr r3, =0x2e98c
    add r0, r0, r3
    mov r3, #0x300
1:  ldr ip, [r1], #4
    str ip, [r2], #4
    subs r3, r3, #4
    bne 1b
    sub r2, r2, #0x300
    b clear_bss
.ltorg

.section .zero,"ax"
clear_bss:
2:  str r3, [r0], #4
    cmp r0, r2
    blo 2b
    mov pc, lr
.ltorg

.section .timer,"ax"
.global reset_clock, first_frame, toggle_pause, normal_exit, secret_exit, stop_level, draw_clock, clock_data
.equ randomize, 0x137c0
.equ pause_continue, 0xa224
.equ page_flip, 0x127d8
.equ timer_io_req, 0x15438
.equ stop_music, 0xa070
.equ draw_center, 0x49e0
.equ divide, 0x16c

reset_clock:
    adr r1, clock_data
    mov r0, #0
    str r0, [r1, #4]               // State: waiting.
    str r0, [r1, #8]               // Accumulated active seconds.
    str r0, [r1, #16]              // Fractional microseconds.
    b randomize

first_frame:
    adr r0, clock_data
    ldr r0, [r0, #4]
    cmp r0, #0
    bne page_flip
    stmfd sp!, {r4, lr}
    bl page_flip
    adr r4, clock_data
    // Open the timer only after the first flip, outside level and song setup.
    ldr r0, [r4]
    cmp r0, #0
    blle timer_io_req
    str r0, [r4]
    bl begin_segment
    ldmfd sp!, {r4, pc}

toggle_pause:
    strb r0, [r1, #12]             // Original store. Z from the original ANDS survives.
    stmfd sp!, {r0, r4, lr}
    adr r4, clock_data
    ldr r1, [r4, #4]
    beq resume_clock
    cmp r1, #1
    moveq r1, #2
    bleq end_segment
    b pause_done
resume_clock:
    cmp r1, #2
    bleq begin_segment
pause_done:
    ldmfd sp!, {r0, r4, lr}
    tst r0, r0                     // Restore the conditions for the original branches.
    b pause_continue

normal_exit:
    mov r1, #2
    b finish_clock
secret_exit:
    mov r1, #3
finish_clock:
    stmfd sp!, {r4, lr}
    ldr r0, =0x1a8cc - 0x6995c
    adr r4, reset_clock
    str r1, [r4, r0]               // Original gameaction store.
    adr r4, clock_data
    bl freeze_clock
    ldmfd sp!, {r4, pc}

stop_level:
    stmfd sp!, {r4, lr}
    ldr r0, =0x1a8cc - 0x6995c
    adr r4, reset_clock
    ldr r1, [r4, r0]
    sub r1, r1, #2
    cmp r1, #1
    adrls r4, clock_data
    blls freeze_clock              // Completion paths that bypass the explicit exit functions.
    ldmfd sp!, {r4, lr}
    b stop_music

freeze_clock:
    ldr r0, [r4, #4]
    cmp r0, #1
    moveq r1, #3
    beq end_segment
    cmp r0, #2
    moveq r0, #3
    streq r0, [r4, #4]
    mov pc, lr

begin_segment:
    stmfd sp!, {lr}
    bl sample_time
    cmp r0, #0
    strpl r0, [r4, #12]
    strpl r1, [r4, #20]
    movpl r0, #1
    movmi r0, #4
    str r0, [r4, #4]
    ldmfd sp!, {pc}

end_segment:
    stmfd sp!, {r5, lr}
    mov r5, r1
    bl sample_time
    cmp r0, #0
    movmi r5, #4
    bmi 1f
    ldr r2, [r4, #12]
    sub r0, r0, r2
    ldr r2, [r4, #20]
    sub r1, r1, r2
    ldr r2, [r4, #8]
    add r0, r0, r2
    ldr r2, [r4, #16]
    adds r1, r1, r2
    ldr r3, =1000000
    addmi r1, r1, r3
    submi r0, r0, #1
    cmp r1, r3
    subhs r1, r1, r3
    addhs r0, r0, #1
    str r0, [r4, #8]
    str r1, [r4, #16]
1:
    str r5, [r4, #4]
    ldmfd sp!, {r5, pc}

sample_time:
    ldr r0, [r4]
    cmp r0, #0
    mvnle r0, #0
    movle pc, lr
    stmfd sp!, {lr}
    sub sp, sp, #40
    mov r2, #0
    ldr r3, =0x01020100            // CMD_READ, IO_QUICK, TIMER_UNIT_USEC, Flags2.
    str r3, [sp, #0]
    str r2, [sp, #4]
    str r2, [sp, #8]
    str r2, [sp, #12]
    str r2, [sp, #16]
    str r2, [sp, #20]
    add r3, sp, #32
    str r3, [sp, #24]
    mov r3, #8
    str r3, [sp, #28]
    mov r1, sp
    swi 0x10025                   // DoIO(timer request, IOInfo).
    cmp r0, #0
    ldrpl r0, [sp, #32]
    ldrpl r1, [sp, #36]
    add sp, sp, #40
    ldmfd sp!, {pc}

draw_clock:
    stmfd sp!, {r4-r6, lr}
    adr r4, clock_data
    adr r5, display
    ldr r0, [r4, #4]
    cmp r0, #3
    bne no_display_time
    ldr r1, [r4, #16]
    ldr r0, =1000
    bl divide                     // APCS unsigned divide: r1 / r0, remainder in r1.
    mov r1, r0
    mov r0, #10
    add r6, r5, #14               // Last fractional digit.
1:  bl divide
    add r1, r1, #'0'
    strb r1, [r6], #-1
    mov r1, r0
    mov r0, #10
    sub r2, r6, r5
    cmp r2, #11
    bgt 1b
    sub r6, r6, #1                // Skip decimal point.
    ldr r1, [r4, #8]
2:  bl divide
    add r1, r1, #'0'
    strb r1, [r6], #-1
    mov r1, r0
    mov r0, #10
    sub r2, r6, r5
    cmp r2, #3
    bgt 2b
    add r6, r5, #4
3:  ldrb r0, [r6]
    cmp r0, #'0'
    bne show
    sub r0, r6, r5
    cmp r0, #10
    movlt r0, #' '
    strblt r0, [r6], #1
    blt 3b
    b show
no_display_time:
    adr r5, unavailable
show:
    mov r0, #160
    mov r1, #52
    mov r2, r5
    bl draw_center
    ldmfd sp!, {r4-r6, lr}
    b page_flip

.align 2
clock_data:
    .word 0, 0, 0, 0, 0, 0
display:
    .asciz "IGT 0000000.000 SEC"
unavailable:
    .asciz "IGT UNAVAILABLE"
.align 2
.ltorg
