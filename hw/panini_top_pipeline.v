// ============================================================================
// Unified Top-Level Panini 3-Stage Boolean Hardware Pipeline
// Wires:
//   Stage 1: panini_sandhi_core   (Adhyaya 6.1 Svara-Sandhi, cyclic/1-cycle)
//   Stage 2: panini_tripadi_core  (Adhyaya 8.2-8.4 Tripadi, 1-way acyclic)
//   Stage 3: pingala_prosody_core (Pingala 1.1-1.14 Laghu/Guru scanner)
// All communicating over the shared Layer 0 10-bit Mahesvara Phoneme Bus.
// ============================================================================
`timescale 1ns/1ps

module panini_top_pipeline (
    input  wire [9:0] left_in,
    input  wire [9:0] right_in,
    input  wire [9:0] lookahead_in,
    // Stage 1 outputs (Svara-Sandhi)
    output wire       s1_fired,
    output wire [2:0] s1_rule_id,
    output wire [1:0] out_count,
    // Stage 2 outputs (Tripadi Hal-Sandhi)
    output wire [9:0] final_out0,
    output wire [9:0] final_out1,
    output wire [9:0] final_out2,
    output wire [3:0] s2_stage_fired,
    // Stage 3 outputs (Pingala Prosody on final_out0)
    output wire       s3_is_vowel,
    output wire       s3_is_guru
);
    wire [9:0] s1_out0, s1_out1, s1_out2;

    // Stage 1: Sapadasaptadhyayi Svara-Sandhi Core (6.1)
    panini_sandhi_core u_stage1_svara (
        .left_in(left_in),
        .right_in(right_in),
        .rule_fired(s1_fired),
        .rule_id(s1_rule_id),
        .out_count(out_count),
        .out0(s1_out0),
        .out1(s1_out1),
        .out2(s1_out2)
    );

    // Stage 2: Tripadi 1-Way Hal-Sandhi Pipeline (8.2.1 -> 8.2.39 -> 8.4.40 -> 8.4.41 -> 8.4.55)
    panini_tripadi_core u_stage2_tripadi (
        .left_in(s1_out0),
        .right_in(s1_out1),
        .left_out(final_out0),
        .right_out(final_out1),
        .stage_fired(s2_stage_fired)
    );

    assign final_out2 = s1_out2;

    // Stage 3: Pingala Prosody Co-Processor on final surface stream
    wire [9:0] p2_mux = (out_count == 2'd3) ? final_out2 : lookahead_in;
    pingala_prosody_core u_stage3_pingala (
        .p0(final_out0),
        .p1(final_out1),
        .p2(p2_mux),
        .is_vowel(s3_is_vowel),
        .is_guru(s3_is_guru)
    );
endmodule
