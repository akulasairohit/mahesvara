// Self-checking Verilog-2001 Testbench for panini_tripadi_core
`timescale 1ns/1ps

module tb_panini_tripadi_core;
    reg  [9:0] left_in, right_in;
    wire [9:0] left_out, right_out;
    wire [3:0] stage_fired;

    panini_tripadi_core dut (
        .left_in(left_in), .right_in(right_in),
        .left_out(left_out), .right_out(right_out),
        .stage_fired(stage_fired)
    );

    task check_case;
        input [9:0] l_val, r_val;
        input [5:0] exp_b;
        begin
            left_in = l_val; right_in = r_val;
            #5;
            if (left_out[5:0] !== exp_b || right_out !== r_val) begin
                $display("FAIL: L=%d R=%d -> out=%d (exp %d)", l_val[5:0], r_val[5:0], left_out[5:0], exp_b);
                $finish;
            end
        end
    endtask

    initial begin
        // वाक् + ईशः: k(37, pad=1 -> 549) + ii(1, long -> 65) -> g(26)
        check_case(10'd549, 10'd65, 6'd26);
        // सत् + चित्: t(36, pad=1 -> 548) + c(34) -> c(34)
        check_case(10'd548, 10'd34, 6'd34);
        // तत् + टीका: t(36, pad=1 -> 548) + T(35) -> T(35)
        check_case(10'd548, 10'd35, 6'd35);
        // उद् + पन्नः: d(28, pad=1 -> 540) + p(38) -> t(36)
        check_case(10'd540, 10'd38, 6'd36);
        $display("ALL TRIPADI VERILOG TESTBENCH CHECKS PASSED.");
        $finish;
    end
endmodule
