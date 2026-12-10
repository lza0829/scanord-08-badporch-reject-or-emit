`include "timing_params.vh"

// Two cores side-by-side with different mid-fire lines; ledgers must not collide.
module tb_neighbor_dual;
    reg clk = 0;
    always #5 clk = ~clk;

    reg rst_n = 0;
    reg mid_arm_a = 0;
    reg mid_arm_b = 0;
    reg porch_load = 0;
    reg [3:0] hb = 3, hf = 2, vb = 2, vf = 1;

    wire hsync_a, vsync_a, de_a, frame_end_a, mid_fire_a;
    wire hsync_b, vsync_b, de_b, frame_end_b, mid_fire_b;
    wire [`X_W-1:0] x_a, x_b;
    wire [`Y_W-1:0] y_a, y_b;
    wire [7:0] fid_a, fid_b;
    wire [3:0] hbo_a, hfo_a, vbo_a, vfo_a;
    wire [3:0] hbo_b, hfo_b, vbo_b, vfo_b;
    wire bad_a, bad_b;

    scan_core core_a (
        .clk(clk), .rst_n(rst_n),
        .pol_h_low(1'b1), .pol_v_low(1'b1),
        .mid_arm(mid_arm_a), .mid_line(8'd4),
        .porch_load(porch_load),
        .h_back_i(hb), .h_front_i(hf), .v_back_i(vb), .v_front_i(vf),
        .hsync(hsync_a), .vsync(vsync_a), .de(de_a),
        .pix_x(x_a), .pix_y(y_a),
        .frame_end(frame_end_a), .frame_id(fid_a), .mid_fire(mid_fire_a),
        .h_back_o(hbo_a), .h_front_o(hfo_a), .v_back_o(vbo_a), .v_front_o(vfo_a),
        .shoulder_bad(bad_a)
    );

    scan_core core_b (
        .clk(clk), .rst_n(rst_n),
        .pol_h_low(1'b1), .pol_v_low(1'b1),
        .mid_arm(mid_arm_b), .mid_line(8'd6),
        .porch_load(porch_load),
        .h_back_i(hb), .h_front_i(hf), .v_back_i(vb), .v_front_i(vf),
        .hsync(hsync_b), .vsync(vsync_b), .de(de_b),
        .pix_x(x_b), .pix_y(y_b),
        .frame_end(frame_end_b), .frame_id(fid_b), .mid_fire(mid_fire_b),
        .h_back_o(hbo_b), .h_front_o(hfo_b), .v_back_o(vbo_b), .v_front_o(vfo_b),
        .shoulder_bad(bad_b)
    );

    integer cycles;
    integer fire_a;
    integer fire_b;
    initial begin
        fire_a = 0;
        fire_b = 0;
        rst_n = 0;
        repeat (4) @(posedge clk);
        rst_n = 1;
        mid_arm_a = 1;
        mid_arm_b = 1;
        @(posedge clk);
        mid_arm_a = 0;
        mid_arm_b = 0;
        for (cycles = 0; cycles < 4000; cycles = cycles + 1) begin
            @(posedge clk);
            if (mid_fire_a) fire_a = fire_a + 1;
            if (mid_fire_b) fire_b = fire_b + 1;
        end
        // Neighbor isolation: both may fire, but not forced to same count line.
        if (fire_a >= 1 && fire_b >= 1) begin
            $display("NEIGHBOR_PASS fire_a=%0d fire_b=%0d", fire_a, fire_b);
            $finish;
        end
        $display("NEIGHBOR_FAIL fire_a=%0d fire_b=%0d", fire_a, fire_b);
        $finish;
    end

    // 独立合法邻核 core_c：输入始终合法，与装载非法肩的甲/乙路并排，
    // 其成品灯不得被邻路非法肩连累（两种交付口径下都要保持绿灯、节拍照常）。
    wire hsync_c, vsync_c, de_c, frame_end_c, mid_fire_c, bad_c;
    wire [`X_W-1:0] x_c;
    wire [`Y_W-1:0] y_c;
    wire [7:0] fid_c;
    wire [3:0] hbo_c, hfo_c, vbo_c, vfo_c;
    scan_core core_c (
        .clk(clk), .rst_n(rst_n),
        .pol_h_low(1'b1), .pol_v_low(1'b1),
        .mid_arm(1'b0), .mid_line(8'd0),
        .porch_load(1'b0),
        .h_back_i(4'd3), .h_front_i(4'd2), .v_back_i(4'd2), .v_front_i(4'd1),
        .hsync(hsync_c), .vsync(vsync_c), .de(de_c),
        .pix_x(x_c), .pix_y(y_c),
        .frame_end(frame_end_c), .frame_id(fid_c), .mid_fire(mid_fire_c),
        .h_back_o(hbo_c), .h_front_o(hfo_c), .v_back_o(vbo_c), .v_front_o(vfo_c),
        .shoulder_bad(bad_c)
    );

    integer de_c_seen;
    initial begin
        de_c_seen = 0;
        @(posedge rst_n);
        repeat (4) @(posedge clk);
        // 给甲/乙路装载非法肩（共用总线 h_back=0），与合法 core_c 形成对照
        hb = 0; hf = 2; vb = 2; vf = 1;
        porch_load = 1;
        @(posedge clk);
        porch_load = 0;
        repeat (`H_TOTAL * `V_TOTAL + 8) begin
            @(posedge clk);
            if (de_c) de_c_seen = de_c_seen + 1;
        end
        // 合法邻核：提示始终合法，整帧 16*8=128 个成品节拍一个不少，
        // 拒收/仍交两种口径下都不被邻路非法肩连累。
        if (bad_c === 1'b0 && de_c_seen == (`H_ACTIVE_W * `V_ACTIVE_W))
            $display("NEIGHBOR_SHOULDER_PASS de_c=%0d bad_c=%0d", de_c_seen, bad_c);
        else
            $display("NEIGHBOR_SHOULDER_FAIL de_c=%0d bad_c=%0d", de_c_seen, bad_c);
    end
endmodule
