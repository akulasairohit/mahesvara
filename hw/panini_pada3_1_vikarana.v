// ============================================================================
// Pada 3.1 Pure-Boolean 10-Gana Vikarana & Passive `yak` Selector (Verilog-2001)
// Implements 3.1.25, 3.1.67 (yak), 3.1.68 (sap), 3.1.69 (syan), 3.1.73 (snu),
// 3.1.77 (sa), 3.1.78 (snam), 3.1.79 (u), 3.1.81 (sna) + 2.4.72/75 (luk/slu).
// ============================================================================
`timescale 1ns/1ps

module panini_pada3_1_vikarana (
    input  wire [3:0] gana,        // 1..10 from Dhatupatha Root ROM
    input  wire       is_passive,  // 1 = Bhava/Karmani (3.1.67 yak)
    output reg  [3:0] vikarana_id  // 0=yak, 1..10=Gana 1..10 vikarana
);
    always @(*) begin
        if (is_passive) begin
            vikarana_id = 4'd0; // 3.1.67 yak
        end else begin
            case (gana)
                4'd2:    vikarana_id = 4'd2;  // 2.4.72 luk
                4'd3:    vikarana_id = 4'd3;  // 2.4.75 slu
                4'd4:    vikarana_id = 4'd4;  // 3.1.69 syan
                4'd5:    vikarana_id = 4'd5;  // 3.1.73 snu
                4'd6:    vikarana_id = 4'd6;  // 3.1.77 sa
                4'd7:    vikarana_id = 4'd7;  // 3.1.78 snam
                4'd8:    vikarana_id = 4'd8;  // 3.1.79 u
                4'd9:    vikarana_id = 4'd9;  // 3.1.81 sna
                4'd10:   vikarana_id = 4'd10; // 3.1.25 nic + 3.1.68 sap
                default: vikarana_id = 4'd1;  // 3.1.68 sap (Gana 1 Bhvadi)
            endcase
        end
    end
endmodule
