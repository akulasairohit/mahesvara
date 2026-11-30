// ============================================================================
// Adhyaya 7.2.35 Pure-Boolean iT-Augment (Set vs Anit) Gate (Verilog-2001)
// Fires iff suffix is Ardhadhatuka (3.4.114), begins with val [11..42 | 9],
// and root is NOT marked Anit (7.2.10).
// ============================================================================
`timescale 1ns/1ps

module panini_adhyaya6_7_it (
    input  wire       is_ardhadhatuka, // from Pada 3.4 (3.4.114)
    input  wire [5:0] suffix_init,     // 6-bit Mahesvara base of suffix-initial phoneme
    input  wire       root_is_anit,    // 1 if root is Anit (7.2.10)
    output wire       insert_it        // 1 -> insert 'इ' augment (7.2.35)
);
    // Pratyahara `val` = all consonants except य (10): [11..42] OR ह (9)
    wire is_val = ((suffix_init >= 6'd11) && (suffix_init <= 6'd42)) || (suffix_init == 6'd9);
    assign insert_it = is_ardhadhatuka && is_val && !root_is_anit;
endmodule
