// ============================================================================
// Pingala Pure-Boolean Prosody Co-Processor (Synthesizable Verilog-2001)
// Reads directly from the Layer 0 10-bit Mahesvara Phoneme Bus
// Grounded in pingala/1.txt (1.1-1.14) and mahesvara_sutrani.txt
// ============================================================================
`timescale 1ns/1ps

module pingala_prosody_core (
    input  wire [9:0] p0,        // Current 10-bit Mahesvara phoneme
    input  wire [9:0] p1,        // Lookahead +1 phoneme
    input  wire [9:0] p2,        // Lookahead +2 phoneme
    output wire       is_vowel,  // 1 if p0 is a syllable nucleus (ac)
    output wire       is_guru    // 1 = Guru (Heavy), 0 = Laghu (Light)
);
    wire [5:0] b0   = p0[5:0];
    wire [1:0] len0 = p0[7:6];
    wire [5:0] b1   = p1[5:0];
    wire [5:0] b2   = p2[5:0];

    // Layer 0 Pratyahara range comparators
    wire p0_is_ac        = (b0 <= 6'd8);
    wire p0_is_diphthong = (b0 >= 6'd5) && (b0 <= 6'd8);
    wire p0_long         = (len0 == 2'd1) || (len0 == 2'd2) || p0_is_diphthong;

    wire p1_is_anu_vis   = (b1 == 6'd43) || (b1 == 6'd44);
    wire p1_is_hal       = ((b1 >= 6'd9) && (b1 <= 6'd42)) || (b1 == 6'd49);
    wire p2_is_hal       = ((b2 >= 6'd9) && (b2 <= 6'd42)) || (b2 == 6'd49);
    wire p2_is_null      = (b2 == 6'd46);

    // Guru if long vowel, followed by anusvara/visarga, or closed by conjunct/final hal
    assign is_vowel = p0_is_ac;
    assign is_guru  = p0_is_ac && (p0_long || p1_is_anu_vis || (p1_is_hal && (p2_is_hal || p2_is_null)));
endmodule
