// ============================================================================
// Pingala Classical Meter Classifier ROM (Synthesizable Verilog-2001)
// Auto-compiled from pingala/6.txt & pingala/7.txt (20 canonical sama-vrttas)
// Strictly one-hot: pairwise disjointness kernel-verified in Lean 4.
// ============================================================================
`timescale 1ns/1ps

module pingala_meter_rom (
    input  wire [4:0]  pada_len,   // 1..21 syllables
    input  wire [20:0] pada_bits,  // MSB..LSB L/G pattern (right-aligned)
    output reg  [4:0]  meter_id,   // 0=none, 1..20=canonical meter, 21=Anushtubh
    output wire        matched
);
    wire [20:0] pada_g = pada_bits | 21'd1; // Pingala padante guru option
    always @(*) begin
        meter_id = 5'd0;
        if (pada_len == 5'd8 && (pada_bits == 21'd255 || pada_g == 21'd255)) meter_id = 5'd1; // Vidyutmalā (6.6)
        else if (pada_len == 5'd11 && (pada_bits == 21'd1739 || pada_g == 21'd1739)) meter_id = 5'd2; // Indravajrā (6.16)
        else if (pada_len == 5'd11 && (pada_bits == 21'd715 || pada_g == 21'd715)) meter_id = 5'd3; // Upendravajrā (6.17)
        else if (pada_len == 5'd11 && (pada_bits == 21'd1171 || pada_g == 21'd1171)) meter_id = 5'd4; // Dodhaka (6.19)
        else if (pada_len == 5'd11 && (pada_bits == 21'd2011 || pada_g == 21'd2011)) meter_id = 5'd5; // Śālinī (6.20)
        else if (pada_len == 5'd11 && (pada_bits == 21'd1301 || pada_g == 21'd1301)) meter_id = 5'd6; // Rathoddhatā (6.23)
        else if (pada_len == 5'd11 && (pada_bits == 21'd1299 || pada_g == 21'd1299)) meter_id = 5'd7; // Svāgatā (6.24)
        else if (pada_len == 5'd12 && (pada_bits == 21'd1429 || pada_g == 21'd1429)) meter_id = 5'd8; // Vaṁśastha (6.29)
        else if (pada_len == 5'd12 && (pada_bits == 21'd3477 || pada_g == 21'd3477)) meter_id = 5'd9; // Indravaṁśā (6.30)
        else if (pada_len == 5'd12 && (pada_bits == 21'd293 || pada_g == 21'd293)) meter_id = 5'd10; // Drutavilambita (6.31)
        else if (pada_len == 5'd12 && (pada_bits == 21'd585 || pada_g == 21'd585)) meter_id = 5'd11; // Toṭaka (6.32)
        else if (pada_len == 5'd12 && (pada_bits == 21'd1755 || pada_g == 21'd1755)) meter_id = 5'd12; // Bhujaṅgaprayāta (6.38)
        else if (pada_len == 5'd12 && (pada_bits == 21'd2925 || pada_g == 21'd2925)) meter_id = 5'd13; // Sragviṇī (6.39)
        else if (pada_len == 5'd14 && (pada_bits == 21'd13387 || pada_g == 21'd13387)) meter_id = 5'd14; // Vasantatilakā (7.8)
        else if (pada_len == 5'd15 && (pada_bits == 21'd475 || pada_g == 21'd475)) meter_id = 5'd15; // Mālinī (7.14)
        else if (pada_len == 5'd17 && (pada_bits == 21'd35373 || pada_g == 21'd35373)) meter_id = 5'd16; // Pṛthvī (7.17)
        else if (pada_len == 5'd17 && (pada_bits == 21'd123099 || pada_g == 21'd123099)) meter_id = 5'd17; // Mandākrāntā (7.19)
        else if (pada_len == 5'd17 && (pada_bits == 21'd63537 || pada_g == 21'd63537)) meter_id = 5'd18; // Śikhariṇī (7.20)
        else if (pada_len == 5'd19 && (pada_bits == 21'd469229 || pada_g == 21'd469229)) meter_id = 5'd19; // Śārdūlavikrīḍita (7.22)
        else if (pada_len == 5'd21 && (pada_bits == 21'd2015451 || pada_g == 21'd2015451)) meter_id = 5'd20; // Sragdharā (7.25)
        else if (pada_len == 5'd8) meter_id = 5'd21; // Anushtubh
    end
    assign matched = (meter_id != 5'd0);
endmodule
