// ============================================================================
// Adhyaya 1 Global Type-System & It-Lopa Boolean Header Core (Verilog-2001)
// Grounded in ashtadhyayi/1.1.txt, 1.3.txt, 1.4.txt & mahesvara_sutrani.txt
// ============================================================================
`timescale 1ns/1ps

module panini_adhyaya1_header (
    input  wire [9:0] p0,
    input  wire [9:0] p1,
    input  wire       is_vibhakti, // 1 if p0 is final consonant of a vibhakti suffix
    output wire       is_vrddhi,   // 1.1.1 vrddhir adaic
    output wire       is_guna,     // 1.1.2 adeng gunah
    output wire       is_samyoga,  // 1.1.7 halo 'nantarah samyogah
    output wire       is_anunasika,// 1.1.8 anunasika
    output wire       is_savarna_v,// 1.1.9 + 1.1.10 savarna vowel pair
    output wire       it_1_3_2,    // 1.3.2 upadese 'janunasika it
    output wire       it_1_3_3,    // 1.3.3 halantyam (gated by 1.3.4)
    output wire       is_laghu,    // 1.4.10 hrasvam laghu
    output wire       is_guru      // 1.4.12 dirgham ca
);
    wire [5:0] b0 = p0[5:0]; wire [1:0] l0 = p0[7:6]; wire n0 = p0[8];
    wire [5:0] b1 = p1[5:0];

    wire p0_ac  = (b0 <= 6'd8);
    wire p1_ac  = (b1 <= 6'd8);
    wire p0_hal = (b0 >= 6'd9) && (b0 <= 6'd42);
    wire p1_hal = (b1 >= 6'd9) && (b1 <= 6'd42);

    assign is_vrddhi    = ((b0 == 6'd0) && (l0 == 2'd1)) || ((b0 >= 6'd7) && (b0 <= 6'd8));
    assign is_guna      = ((b0 == 6'd0) && (l0 == 2'd0)) || ((b0 >= 6'd5) && (b0 <= 6'd6));
    assign is_samyoga   = p0_hal && p1_hal;
    assign is_anunasika = n0;
    assign is_savarna_v = p0_ac && p1_ac && (b0 == b1);

    wire is_tusma       = (b0 == 6'd36) || (b0 == 6'd33) || (b0 == 6'd28) ||
                          (b0 == 6'd23) || (b0 == 6'd18) || (b0 == 6'd41) || (b0 == 6'd15);
    assign it_1_3_2     = p0_ac && n0;
    assign it_1_3_3     = p0_hal && !(is_vibhakti && is_tusma);

    wire long_or_diph   = (l0 == 2'd1) || (l0 == 2'd2) || ((b0 >= 6'd5) && (b0 <= 6'd8));
    assign is_guru      = p0_ac && long_or_diph;
    assign is_laghu     = p0_ac && !long_or_diph;
endmodule
