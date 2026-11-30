// ============================================================================
// Pada 3.2 Pure-Boolean Past/Present Lakara Selector (Verilog-2001)
// Implements 3.2.110 (Lun), 3.2.111 (Lan), 3.2.115 (Lit), 3.2.123 (Lat)
// with explicit Apavada inhibitory gates (strictly one-hot, Lean 4 verified).
// ============================================================================
`timescale 1ns/1ps

module panini_pada3_2_tense (
    input  wire       is_past,       // 1 = bhute (3.2.84), 0 = vartamane (3.2.123)
    input  wire       is_anadyatana, // 1 = not today (3.2.111)
    input  wire       is_paroksa,    // 1 = remote / unwitnessed (3.2.115)
    output wire [1:0] lakara_id      // 0=Lat, 1=Lun, 2=Lan, 3=Lit
);
    wire raw_lat = !is_past;
    wire raw_lun =  is_past;
    wire raw_lan =  is_past && is_anadyatana;
    wire raw_lit =  is_past && is_anadyatana && is_paroksa;

    wire win_lit = raw_lit;
    wire win_lan = raw_lan && !win_lit;
    wire win_lun = raw_lun && !win_lan && !win_lit;
    wire win_lat = raw_lat;

    assign lakara_id[0] = win_lun | win_lit;
    assign lakara_id[1] = win_lan | win_lit;
endmodule
