// ============================================================================
// Padas 3.3 & 3.4 Boolean Hardware Unit (18-Tin, Krt Lyap/Tuk & Abhyasa Mapper)
// Grounded in ashtadhyayi/3.4.txt (3.4.21/78/113-114), 6.1.71, 7.1.37, 7.4.62, 8.4.54
// ============================================================================
`timescale 1ns/1ps

module panini_pada3_3_4_core (
    input  wire       voice,         // 0=Parasmaipada, 1=Atmanepada
    input  wire [1:0] purusa,        // 0=Prathama, 1=Madhyama, 2=Uttama
    input  wire [1:0] vacana,        // 0=Eka, 1=Dvi, 2=Bahu
    input  wire       is_tin,        // 1 if suffix is one of the 18 tin endings
    input  wire       is_sit,        // 1 if suffix has it-marker 'ś'
    input  wire       req_gerund,    // 1 if absolutive requested (3.4.21 pūrvakāle)
    input  wire       has_upasarga,  // 1 if root has preverb (7.1.37 samāse 'nañpūrve)
    input  wire [5:0] root_end_base, // 6-bit Mahesvara base of root-final phoneme
    input  wire [1:0] root_end_len,  // 2-bit vowel length (0=short)
    input  wire [5:0] abhyasa_in,    // 6-bit initial root consonant for Liṭ/San reduplication
    output wire [4:0] tin_slot_id,   // 0..17 exact slot in 3.4.78 matrix
    output wire       is_sarvadhatuka, // 3.4.113
    output wire       is_ardhadhatuka, // 3.4.114
    output wire       win_ktva,      // 3.4.21 ktvā (blocked by 7.1.37)
    output wire       win_lyap,      // 7.1.37 lyap APAVADA
    output wire       insert_tuk,    // 6.1.71 hrasvasya piti kṛti tuk (प्रकृत्य vs प्रस्थाय)
    output reg  [5:0] abhyasa_out    // 7.4.62 kuhoś cuḥ + 8.4.54 abhyāse car ca
);
    assign tin_slot_id     = (voice ? 5'd9 : 5'd0) + ({3'd0, purusa} * 5'd3) + {3'd0, vacana};
    assign is_sarvadhatuka = is_tin | is_sit;
    assign is_ardhadhatuka = ~is_sarvadhatuka;

    // 7.1.37 samase 'nanpurve ktvo lyap APAVADA-blocks 3.4.21 ktva
    assign win_lyap   = req_gerund && has_upasarga;
    assign win_ktva   = req_gerund && !win_lyap;
    assign insert_tuk = win_lyap && (root_end_base <= 6'd8) && (root_end_len == 2'd0);

    // Pure combinational Abhyasa consonant reducer (7.4.62 + 8.4.54)
    always @(*) begin
        case (abhyasa_in)
            6'd37, 6'd29, 6'd34, 6'd31: abhyasa_out = 6'd34; // क,ख,च,छ -> च
            6'd26, 6'd21, 6'd9,  6'd24, 6'd19: abhyasa_out = 6'd24; // ग,घ,ह,ज,झ -> ज
            6'd35, 6'd32: abhyasa_out = 6'd35; // ट,ठ -> ट
            6'd27, 6'd22: abhyasa_out = 6'd27; // ड,ढ -> ड
            6'd36, 6'd33: abhyasa_out = 6'd36; // त,थ -> त
            6'd28, 6'd23: abhyasa_out = 6'd28; // द,ध -> द
            6'd38, 6'd30: abhyasa_out = 6'd38; // प,फ -> प
            6'd25, 6'd20: abhyasa_out = 6'd25; // ब,भ -> ब
            default:      abhyasa_out = abhyasa_in;
        endcase
    end
endmodule
