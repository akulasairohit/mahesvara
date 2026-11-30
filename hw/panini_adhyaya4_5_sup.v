// ============================================================================
// Adhyaya 4-7 Pure-Boolean 21-SuP, Stem-Grade Partition & Sarvanaman Gate
// Grounded in ashtadhyayi/4.1.txt (4.1.2/4/5), 1.1.43, 1.4.17-18, 6.4.134/137, 7.1.14-52
// ============================================================================
`timescale 1ns/1ps

module panini_adhyaya4_5_sup (
    input  wire [2:0] vibhakti_0,    // 0=Prathama .. 6=Saptami
    input  wire [1:0] vacana,        // 0=Eka, 1=Dvi, 2=Bahu
    input  wire [5:0] stem_final,    // 6-bit Mahesvara base of stem-final phoneme
    input  wire [5:0] penult_base,   // 6-bit Mahesvara base before -an (for 6.4.137)
    input  wire       has_cluster,   // 1 if consonant cluster precedes -an (6.4.137)
    input  wire       is_fem,        // 1 if feminine derivation (4.1.3 striyam)
    input  wire       is_sarvanama,  // 1 if stem is in Ganapatha 1.1.27 sarvadi
    output wire [4:0] sup_slot_id,   // 0..20 exact slot in 4.1.2 21-SuP matrix
    output wire [1:0] fem_affix,     // 0=none, 1=4.1.4 tap (आ), 2=4.1.5 nip (ई)
    output wire       is_sarvanamasthana, // 1.1.43 strong stem (slots 0..4: राजा/राजानौ/राजानः)
    output wire       is_pada_stem,  // 1.4.17 pada stem before bhyam/bhis/bhyas/su (राजभिः)
    output wire       is_bha_stem,   // 1.4.18 bha weak stem before vowel suP (राज्ञा)
    output wire       allopa_6_4_134,// 1 -> delete 'अ' of -अन् unless blocked by 6.4.137
    output wire       pron_smai_smat_smin // 7.1.14-15 APAVADA blocks 7.1.12-13
);
    assign sup_slot_id = ({2'd0, vibhakti_0} * 5'd3) + {3'd0, vacana};

    // 4.1.5 rnnebhyo nip (final ऋ=3 or न्=18) blocks 4.1.4 tap (final अ=0)
    wire is_nip = is_fem && ((stem_final == 6'd3) || (stem_final == 6'd18));
    wire is_tap = is_fem && (stem_final == 6'd0) && !is_nip;
    assign fem_affix = is_nip ? 2'd2 : (is_tap ? 2'd1 : 2'd0);

    // Exact 3-way stem-grade partition of 21 non-neuter suP slots:
    //   1.1.43 suḍ anapuṃsakasya: slots 0..4 (1.sg/du/pl, 2.sg/du)
    //   1.4.17 pada before hal-initial oblique suP: bhyām/bhis/bhyas (vib 2..4, vac 1..2) & su (slot 20)
    //   1.4.18 yaci bham: remaining vowel-initial weak slots
    assign is_sarvanamasthana = (sup_slot_id <= 5'd4);
    assign is_pada_stem       = (!is_sarvanamasthana) && (
        ((vibhakti_0 >= 3'd2) && (vibhakti_0 <= 3'd4) && (vacana >= 2'd1)) ||
        (sup_slot_id == 5'd20)
    );
    assign is_bha_stem        = (!is_sarvanamasthana) && (!is_pada_stem);

    // 6.4.137 na samyogad vamantat blocks 6.4.134 allopo 'nah (आत्मना vs राज्ञा)
    wire block_6_4_137 = has_cluster && ((penult_base == 6'd11) || (penult_base == 6'd15));
    assign allopa_6_4_134 = is_bha_stem && (stem_final == 6'd18) && !block_6_4_137;

    // 7.1.14-15 Sarvanaman singular dative/ablative/locative override (तस्मै/तस्मात्/तस्मिन्)
    assign pron_smai_smat_smin = is_sarvanama && (vacana == 2'd0) &&
        ((vibhakti_0 == 3'd3) || (vibhakti_0 == 3'd4) || (vibhakti_0 == 3'd6));
endmodule
