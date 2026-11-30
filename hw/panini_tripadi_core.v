// ============================================================================
// Stage 2: Panini Tripadi (8.2-8.4) Strictly Ordered 1-Way Hal-Sandhi Pipeline
// Enforces 8.2.1 (Purvatrasiddham) via 4 acyclic combinational stages:
//   8.2.39 (Jashtva) -> 8.4.40 (Scutva) -> 8.4.41 (Stutva) -> 8.4.55 (Cartva)
// ============================================================================
`timescale 1ns/1ps

module panini_tripadi_core (
    input  wire [9:0] left_in,
    input  wire [9:0] right_in,
    output wire [9:0] left_out,
    output wire [9:0] right_out,
    output wire [3:0] stage_fired // [0]=8.2.39, [1]=8.4.40, [2]=8.4.41, [3]=8.4.55
);
    wire [5:0] r_base = right_in[5:0];
    wire       l_pad  = left_in[9];

    // --- Stage 1: 8.2.39 jhalam jaso 'nte ---
    reg [5:0] b1;
    reg       f39;
    always @(*) begin
        b1  = left_in[5:0];
        f39 = 1'b0;
        if (l_pad) begin
            case (left_in[5:0])
                6'd37, 6'd29, 6'd26, 6'd21: begin b1 = 6'd26; f39 = 1'b1; end // -> ग
                6'd34, 6'd31, 6'd24, 6'd19: begin b1 = 6'd24; f39 = 1'b1; end // -> ज
                6'd35, 6'd32, 6'd27, 6'd22: begin b1 = 6'd27; f39 = 1'b1; end // -> ड
                6'd36, 6'd33, 6'd28, 6'd23: begin b1 = 6'd28; f39 = 1'b1; end // -> द
                6'd38, 6'd30, 6'd25, 6'd20: begin b1 = 6'd25; f39 = 1'b1; end // -> ब
                default: ;
            endcase
        end
    end

    // --- Stage 2: 8.4.40 stoh scuna scuh ---
    wire r_pal = (r_base == 6'd39) || (r_base == 6'd34) || (r_base == 6'd31) ||
                 (r_base == 6'd24) || (r_base == 6'd19) || (r_base == 6'd14);
    reg [5:0] b2;
    reg       f40;
    always @(*) begin
        b2  = b1;
        f40 = 1'b0;
        if (r_pal) begin
            case (b1)
                6'd41: begin b2 = 6'd39; f40 = 1'b1; end // स -> श
                6'd36: begin b2 = 6'd34; f40 = 1'b1; end // त -> च
                6'd33: begin b2 = 6'd31; f40 = 1'b1; end // थ -> छ
                6'd28: begin b2 = 6'd24; f40 = 1'b1; end // द -> ज
                6'd23: begin b2 = 6'd19; f40 = 1'b1; end // ध -> झ
                6'd18: begin b2 = 6'd14; f40 = 1'b1; end // न -> ञ
                default: ;
            endcase
        end
    end

    // --- Stage 3: 8.4.41 stuna stuh ---
    wire r_ret = (r_base == 6'd40) || (r_base == 6'd35) || (r_base == 6'd32) ||
                 (r_base == 6'd27) || (r_base == 6'd22) || (r_base == 6'd17);
    reg [5:0] b3;
    reg       f41;
    always @(*) begin
        b3  = b2;
        f41 = 1'b0;
        if (r_ret) begin
            case (b2)
                6'd41: begin b3 = 6'd40; f41 = 1'b1; end // स -> ष
                6'd36: begin b3 = 6'd35; f41 = 1'b1; end // त -> ट
                6'd33: begin b3 = 6'd32; f41 = 1'b1; end // थ -> ठ
                6'd28: begin b3 = 6'd27; f41 = 1'b1; end // द -> ड
                6'd23: begin b3 = 6'd22; f41 = 1'b1; end // ध -> ढ
                6'd18: begin b3 = 6'd17; f41 = 1'b1; end // न -> ण
                default: ;
            endcase
        end
    end

    // --- Stage 4: 8.4.55 khari ca ---
    wire r_khar = (r_base >= 6'd29) && (r_base <= 6'd41);
    reg [5:0] b4;
    reg       f55;
    always @(*) begin
        b4  = b3;
        f55 = 1'b0;
        if (r_khar) begin
            case (b3)
                6'd37, 6'd29, 6'd26, 6'd21: begin b4 = 6'd37; f55 = 1'b1; end // -> क
                6'd34, 6'd31, 6'd24, 6'd19: begin b4 = 6'd34; f55 = 1'b1; end // -> च
                6'd35, 6'd32, 6'd27, 6'd22: begin b4 = 6'd35; f55 = 1'b1; end // -> ट
                6'd36, 6'd33, 6'd28, 6'd23: begin b4 = 6'd36; f55 = 1'b1; end // -> त
                6'd38, 6'd30, 6'd25, 6'd20: begin b4 = 6'd38; f55 = 1'b1; end // -> प
                default: ;
            endcase
        end
    end

    assign left_out    = {left_in[9:6], b4};
    assign right_out   = right_in;
    assign stage_fired = {f55, f41, f40, f39};
endmodule
