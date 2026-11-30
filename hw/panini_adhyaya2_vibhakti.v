// ============================================================================
// Adhyaya 2.3 Pure-Boolean Karaka -> Vibhakti Hardware Unit (Verilog-2001)
// Implements 2.3.1 (anabhihite), 2.3.2, 2.3.13, 2.3.18, 2.3.28, 2.3.36, 2.3.46, 2.3.50.
// ============================================================================
`timescale 1ns/1ps

module panini_adhyaya2_vibhakti (
    input  wire [2:0] karaka,     // 0=Kartr,1=Karma,2=Karana,3=Sampradana,4=Apadana,5=Adhikarana,6=Sesa,7=Base
    input  wire       abhihita,   // 1 if already expressed by verb/krt (2.3.1 anabhihite gate)
    output reg  [2:0] vibhakti    // 1=Prathama .. 7=Saptami
);
    always @(*) begin
        if (abhihita) begin
            vibhakti = 3'd1; // 2.3.46 Prathama
        end else begin
            case (karaka)
                3'd0:    vibhakti = 3'd3; // 2.3.18 Kartr -> Trtiya (Passive)
                3'd1:    vibhakti = 3'd2; // 2.3.2  Karma -> Dvitiya (Active)
                3'd2:    vibhakti = 3'd3; // 2.3.18 Karana -> Trtiya
                3'd3:    vibhakti = 3'd4; // 2.3.13 Sampradana -> Caturthi
                3'd4:    vibhakti = 3'd5; // 2.3.28 Apadana -> Pancami
                3'd5:    vibhakti = 3'd7; // 2.3.36 Adhikarana -> Saptami
                3'd6:    vibhakti = 3'd6; // 2.3.50 Sesa -> Sasthi
                default: vibhakti = 3'd1; // 2.3.46 Pratipadikartha -> Prathama
            endcase
        end
    end
endmodule
