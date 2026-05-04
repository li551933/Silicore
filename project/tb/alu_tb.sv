module alu_tb;
    logic [7:0] a;
    logic [7:0] b;
    logic [1:0] op;
    logic [7:0] y;

    alu dut (.a(a), .b(b), .op(op), .y(y));

    initial begin
        a = 8'h12;
        b = 8'h03;
        op = 2'b00;
        #1;
        assert (y == 8'h15);
    end
endmodule

