// Self-checking Verilog-2001 Testbench for panini_sandhi_core
// Simulate with: iverilog -o sim hw/panini_sandhi_core.v hw/tb_panini_sandhi_core.v && vvp sim
`timescale 1ns/1ps

module tb_panini_sandhi_core;
    reg  [9:0] left_in;
    reg  [9:0] right_in;
    wire       rule_fired;
    wire [2:0] rule_id;
    wire [1:0] out_count;
    wire [9:0] out0, out1, out2;

    panini_sandhi_core dut (
        .left_in(left_in),
        .right_in(right_in),
        .rule_fired(rule_fired),
        .rule_id(rule_id),
        .out_count(out_count),
        .out0(out0),
        .out1(out1),
        .out2(out2)
    );

    task check_case;
        input [9:0] l_val;
        input [9:0] r_val;
        input [2:0] exp_rule;
        input [1:0] exp_cnt;
        input [9:0] exp_o0;
        input [9:0] exp_o1;
        begin
            left_in  = l_val;
            right_in = r_val;
            #5;
            if (rule_id !== exp_rule || out_count !== exp_cnt || out0 !== exp_o0 || out1 !== exp_o1) begin
                $display("FAIL: L=%d R=%d -> rule=%d cnt=%d o0=%d o1=%d (exp rule=%d cnt=%d o0=%d o1=%d)",
                    l_val, r_val, rule_id, out_count, out0, out1, exp_rule, exp_cnt, exp_o0, exp_o1);
                $finish;
            end
        end
    endtask

    initial begin
        // 6.1.101: a(0, short, pad=1) + aa(0, long) -> aa(0, long), cnt=1
        check_case(10'd512, 10'd64, 3'd1, 2'd1, 10'd64, 10'd46);
        // 6.1.87: a(0, short, pad=1) + u(2, short) -> o(6, long), cnt=1
        check_case(10'd512, 10'd2,  3'd3, 2'd1, 10'd70, 10'd46);
        // 6.1.88: a(0, short, pad=1) + e(5, long) -> ai(7, long), cnt=1
        check_case(10'd512, 10'd69, 3'd2, 2'd1, 10'd71, 10'd46);
        // 6.1.77: i(1, short, pad=1) + aa(0, long) -> ya(10, short) + aa(0, long), cnt=2
        check_case(10'd513, 10'd64, 3'd4, 2'd2, 10'd10, 10'd64);
        // 6.1.109: e(5, long, pad=1) + a(0, short) -> e(5, long) + avagraha(45), cnt=2
        check_case(10'd581, 10'd0,  3'd5, 2'd2, 10'd69, 10'd45);
        // 6.1.78: e(5, long, pad=0) + a(0, short) -> a(0, short) + ya(10, short) + a(0, short), cnt=3
        check_case(10'd69,  10'd0,  3'd6, 2'd3, 10'd0,  10'd10);

        $display("ALL VERILOG TESTBENCH CHECKS PASSED.");
        $finish;
    end
endmodule
