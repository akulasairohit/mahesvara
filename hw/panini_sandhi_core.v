// ============================================================================
// Panini Deterministic Boolean Svara-Sandhi Core (Synthesizable Verilog-2001)
// Auto-generated from mahesvara_sutrani.txt and ashtadhyayi/6.1.txt
//
// 10-bit Phoneme Register Format:
//   [5:0] base    (0..41 Mahesvara ISA index, 44=avagraha, 45=NULL)
//   [7:6] len     (0=short, 1=long, 2=pluta)
//   [8]   nasal   (1=anunasika)
//   [9]   padanta (1=word boundary)
// ============================================================================
`timescale 1ns/1ps

module panini_sandhi_core (
    input  wire [9:0] left_in,
    input  wire [9:0] right_in,
    output wire       rule_fired,
    output wire [2:0] rule_id,
    output reg  [1:0] out_count,
    output reg  [9:0] out0,
    output reg  [9:0] out1,
    output reg  [9:0] out2
);
    // Unpack 10-bit Mahesvara ISA registers
    wire [5:0] l_base    = left_in[5:0];
    wire       l_padanta = left_in[9];
    wire [5:0] r_base    = right_in[5:0];
    wire [1:0] r_len     = right_in[7:6];
    wire       r_padanta = right_in[9];

    // Constants (10-bit packed phonemes)
    localparam [9:0] PH_NULL     = 10'd46;
    localparam [9:0] PH_AVAGRAHA = 10'd45;
    localparam [9:0] PH_A_SHORT  = 10'd0;
    localparam [9:0] PH_A_LONG   = 10'd64;
    localparam [9:0] PH_E        = 10'd69;
    localparam [9:0] PH_O        = 10'd70;
    localparam [9:0] PH_AI       = 10'd71;
    localparam [9:0] PH_AU       = 10'd72;
    localparam [9:0] PH_YA       = 10'd10;
    localparam [9:0] PH_VA       = 10'd11;
    localparam [9:0] PH_RA       = 10'd12;
    localparam [9:0] PH_LA       = 10'd13;

    // Stage 1: Pratyahara range comparators (compiled from mahesvara_sutrani.txt)
    wire l_in_ak  = (l_base <= 6'd4);
    wire r_in_ak  = (r_base <= 6'd4);
    wire l_in_ik  = (l_base >= 6'd1) && (l_base <= 6'd4);
    wire r_in_ac  = (r_base <= 6'd8);
    wire l_in_ec  = (l_base >= 6'd5) && (l_base <= 6'd8);
    wire r_in_ec  = (r_base >= 6'd5) && (r_base <= 6'd8);
    wire l_in_eng = (l_base >= 6'd5) && (l_base <= 6'd6);

    // Stage 2: Raw Sutra match wires
    wire raw_101 = l_in_ak && r_in_ak && (l_base == r_base);              // 6.1.101
    wire raw_88  = (l_base == 6'd0) && r_in_ec;                           // 6.1.88
    wire raw_87  = (l_base == 6'd0) && r_in_ac;                           // 6.1.87
    wire raw_77  = l_in_ik && r_in_ac;                                    // 6.1.77
    wire raw_109 = l_in_eng && l_padanta && (r_base == 6'd0) && (r_len == 2'd0); // 6.1.109
    wire raw_78  = l_in_ec && r_in_ac;                                    // 6.1.78

    // Stage 3: Explicit Apavada inhibitory blocking gates (strictly one-hot)
    wire win_101 = raw_101;
    wire win_88  = raw_88;
    wire win_87  = raw_87 && !win_101 && !win_88;
    wire win_77  = raw_77 && !win_101;
    wire win_109 = raw_109;
    wire win_78  = raw_78 && !win_109;

    assign rule_fired = win_101 | win_88 | win_87 | win_77 | win_109 | win_78;
    assign rule_id[0] = win_101 | win_87 | win_109;
    assign rule_id[1] = win_88  | win_87 | win_78;
    assign rule_id[2] = win_77  | win_109 | win_78;

    // Stage 4: Combinational rewrite multiplexers
    always @(*) begin
        // Default pass-through
        out_count = 2'd2;
        out0      = left_in;
        out1      = right_in;
        out2      = PH_NULL;

        if (win_101) begin
            out_count = 2'd1;
            out0      = {r_padanta, 1'b0, 2'd1, l_base};
            out1      = PH_NULL;
        end else if (win_88) begin
            out_count = 2'd1;
            out0      = ((r_base == 6'd6) || (r_base == 6'd8)) ? PH_AU : PH_AI;
            out1      = PH_NULL;
        end else if (win_87) begin
            if ((r_base == 6'd3) || (r_base == 6'd4)) begin
                out_count = 2'd2;
                out0      = PH_A_SHORT;
                out1      = (r_base == 6'd4) ? PH_LA : PH_RA;
            end else begin
                out_count = 2'd1;
                out0      = (r_base == 6'd2) ? PH_O : PH_E;
                out1      = PH_NULL;
            end
        end else if (win_77) begin
            out_count = 2'd2;
            case (l_base)
                6'd1:    out0 = PH_YA;
                6'd2:    out0 = PH_VA;
                6'd3:    out0 = PH_RA;
                default: out0 = PH_LA;
            endcase
            out1 = right_in;
        end else if (win_109) begin
            out_count = 2'd2;
            out0      = {1'b0, left_in[8:0]};
            out1      = PH_AVAGRAHA;
        end else if (win_78) begin
            out_count = 2'd3;
            out0      = ((l_base == 6'd7) || (l_base == 6'd8)) ? PH_A_LONG : PH_A_SHORT;
            out1      = ((l_base == 6'd6) || (l_base == 6'd8)) ? PH_VA : PH_YA;
            out2      = right_in;
        end
    end
endmodule
