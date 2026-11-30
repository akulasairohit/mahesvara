// ============================================================================
// Pure-Boolean Visarga-Sandhi Core (6.1.113-114, 8.2.66, 8.3.15-34, 8.4.40-41)
// Strictly one-hot combinational core (pairwise disjointness Lean 4 verified).
// ============================================================================
`timescale 1ns/1ps

module panini_visarga_core (
    input  wire [9:0] prev_v,
    input  wire [9:0] vis_in,
    input  wire [9:0] right_in,
    output wire [2:0] rule_id,
    output reg  [1:0] out_count,
    output reg  [9:0] out0,
    output reg  [9:0] out1,
    output reg  [9:0] out2
);
    wire [5:0] pb = prev_v[5:0];   wire [1:0] plen = prev_v[7:6];
    wire [5:0] vb = vis_in[5:0];
    wire [5:0] rb = right_in[5:0]; wire [1:0] rlen = right_in[7:6];

    wire is_vis        = (vb == 6'd44);
    wire p_is_v        = (pb <= 6'd8);
    wire p_a_short     = (pb == 6'd0) && (plen == 2'd0);
    wire p_a_long      = (pb == 6'd0) && (plen == 2'd1);
    wire p_other_v     = p_is_v && (pb != 6'd0);

    wire r_a_short     = (rb == 6'd0) && (rlen == 2'd0);
    wire r_in_ac       = (rb <= 6'd8);
    wire r_in_has      = (rb >= 6'd9) && (rb <= 6'd28);
    wire r_voiced_or_v = r_in_ac || r_in_has;

    wire r_pal_unv     = (rb == 6'd34) || (rb == 6'd31);
    wire r_ret_unv     = (rb == 6'd35) || (rb == 6'd32);
    wire r_den_unv     = (rb == 6'd36) || (rb == 6'd33);

    wire w1 = is_vis && p_a_short && r_a_short;
    wire w2 = is_vis && p_a_short && r_in_has;
    wire w3 = is_vis && p_a_long  && r_voiced_or_v;
    wire w4 = is_vis && p_other_v && r_voiced_or_v;
    wire w5 = is_vis && p_is_v    && r_pal_unv;
    wire w6 = is_vis && p_is_v    && r_ret_unv;
    wire w7 = is_vis && p_is_v    && r_den_unv;

    assign rule_id[0] = w1 | w3 | w5 | w7;
    assign rule_id[1] = w2 | w3 | w6 | w7;
    assign rule_id[2] = w4 | w5 | w6 | w7;

    always @(*) begin
        out_count = 2'd3; out0 = prev_v; out1 = vis_in; out2 = right_in;
        if      (w1) begin out_count = 2'd2; out0 = 10'd70; out1 = 10'd45; out2 = 10'd46; end
        else if (w2) begin out_count = 2'd2; out0 = 10'd70; out1 = right_in; out2 = 10'd46; end
        else if (w3) begin out_count = 2'd2; out0 = prev_v; out1 = right_in; out2 = 10'd46; end
        else if (w4) begin out1 = 10'd12; end
        else if (w5) begin out1 = 10'd39; end
        else if (w6) begin out1 = 10'd40; end
        else if (w7) begin out1 = 10'd41; end
    end
endmodule
