// ============================================================================
// Adhyaya 8.3.59 Pure-Boolean Satva Retroflexion Core (Verilog-2001)
// Transforms स (41) -> ष (40) when preceded by `in-ku` (1..12 or velars 16,21,26,29,37).
// ============================================================================
`timescale 1ns/1ps

module panini_satva_core (
    input  wire [5:0] prev_base,
    input  wire [5:0] target_base,
    input  wire       is_pratyaya_adesa,
    output wire [5:0] out_base,
    output wire       satva_fired
);
    wire in_trigger = (prev_base >= 6'd1) && (prev_base <= 6'd12);
    wire ku_trigger = (prev_base == 6'd16) || (prev_base == 6'd21) ||
                      (prev_base == 6'd26) || (prev_base == 6'd29) || (prev_base == 6'd37);
    assign satva_fired = is_pratyaya_adesa && (target_base == 6'd41) && (in_trigger || ku_trigger);
    assign out_base    = satva_fired ? 6'd40 : target_base;
endmodule
