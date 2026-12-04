SECTIONS {
    .startup 0x34380 : { *(.startup) }
    .zero 0xc0 : { *(.zero) }
    .timer 0x6995c : { *(.timer) }
}
