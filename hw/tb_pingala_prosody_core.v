// Self-checking Verilog-2001 Testbench for pingala_prosody_core
// Simulate with: iverilog -o sim_p hw/pingala_prosody_core.v hw/tb_pingala_prosody_core.v && vvp sim_p
`timescale 1ns/1ps

module tb_pingala_prosody_core;
    reg  [9:0] p0, p1, p2;
    wire       is_vowel, is_guru;

    pingala_prosody_core dut (
        .p0(p0), .p1(p1), .p2(p2),
        .is_vowel(is_vowel), .is_guru(is_guru)
    );

    task check_case;
        input [9:0] w0, w1, w2;
        input       exp_v, exp_g;
        begin
            p0 = w0; p1 = w1; p2 = w2;
            #5;
            if (is_vowel !== exp_v || is_guru !== exp_g) begin
                $display("FAIL: p0=%d p1=%d p2=%d -> v=%b g=%b (exp v=%b g=%b)",
                    w0, w1, w2, is_vowel, is_guru, exp_v, exp_g);
                $finish;
            end
        end
    endtask

    initial begin
        // Short 'a'(0) followed by consonant 'r'(12) + vowel 'a'(0) -> Laghu (0)
        check_case(10'd0,  10'd12, 10'd0,  1'b1, 1'b0);
        // Long 'aa'(64) followed by consonant 'm'(15) + vowel 'a'(0) -> Guru (1)
        check_case(10'd64, 10'd15, 10'd0,  1'b1, 1'b1);
        // Short 'u'(2) followed by conjunct 'k'(37) + 'l'(13) -> Guru (1) (as in शुक्लाम्)
        check_case(10'd2,  10'd37, 10'd13, 1'b1, 1'b1);
        // Short 'a'(0) followed by anusvara(43) -> Guru (1)
        check_case(10'd0,  10'd43, 10'd46, 1'b1, 1'b1);
        // Consonant 'k'(37) -> not a vowel
        check_case(10'd37, 10'd0,  10'd12, 1'b0, 1'b0);

        $display("ALL PINGALA VERILOG TESTBENCH CHECKS PASSED.");
        $finish;
    end
endmodule
