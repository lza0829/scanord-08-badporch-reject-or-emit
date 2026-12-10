`timescale 1ns/1ps
`include "timing_params.vh"
`include "porch_policy.vh"

// 肩宽非法交付口径激励：
//   - 三组非法样本（基准零肩 / 全零更重 / 边界零路肩）在两种口径下都点亮非法肩提示
//   - 拒收口径(PORCH_POLICY_REJECT=1)：非法样本成品节拍必须为 0
//   - 仍交口径(PORCH_POLICY_REJECT=0)：非法样本成品节拍必须照常整帧产出
//   - 边界合法样本（最小非零肩）两种口径下都绿灯且整帧成品节拍
// 同一份非法样本在两套口径下的成品节拍产出必须互斥相反。
module tb_shoulder_policy;
    reg clk;
    reg rst_n;
    reg porch_load;
    reg [3:0] hb, hf, vb, vf;
    wire hsync, vsync, de, frame_end, mid_fire, shoulder_bad;
    wire [`X_W-1:0] pix_x;
    wire [`Y_W-1:0] pix_y;
    wire [7:0] frame_id;
    wire [3:0] h_back_o, h_front_o, v_back_o, v_front_o;

    integer fail;
    integer de_seen;

    scan_core dut (
        .clk         (clk),
        .rst_n       (rst_n),
        .pol_h_low   (1'b1),
        .pol_v_low   (1'b1),
        .mid_arm     (1'b0),
        .mid_line    (5'd0),
        .porch_load  (porch_load),
        .h_back_i    (hb),
        .h_front_i   (hf),
        .v_back_i    (vb),
        .v_front_i   (vf),
        .hsync       (hsync),
        .vsync       (vsync),
        .de          (de),
        .pix_x       (pix_x),
        .pix_y       (pix_y),
        .frame_end   (frame_end),
        .frame_id    (frame_id),
        .mid_fire    (mid_fire),
        .h_back_o    (h_back_o),
        .h_front_o   (h_front_o),
        .v_back_o    (v_back_o),
        .v_front_o   (v_front_o),
        .shoulder_bad(shoulder_bad)
    );

    initial begin
        clk = 0;
        forever #5 clk = ~clk;
    end

    // 装载一组肩宽并观测一整帧的成品节拍数
    task load_and_count(input [3:0] ihb, input [3:0] ihf,
                        input [3:0] ivb, input [3:0] ivf);
        begin
            hb = ihb; hf = ihf; vb = ivb; vf = ivf;
            porch_load = 1;
            @(posedge clk);
            porch_load = 0;
            @(posedge clk);
            de_seen = 0;
            repeat (`H_TOTAL * `V_TOTAL + 8) begin
                @(posedge clk);
                if (de) de_seen = de_seen + 1;
            end
        end
    endtask

    integer frame_beats;
    initial begin
        frame_beats = `H_ACTIVE_W * `V_ACTIVE_W; // 128
        fail = 0;
        porch_load = 0;
        hb = 3; hf = 2; vb = 2; vf = 1;
        rst_n = 0;
        repeat (4) @(posedge clk);
        rst_n = 1;
        repeat (2) @(posedge clk);

        // 上电缺省肩宽合法：提示不亮、成品整帧
        if (shoulder_bad !== 1'b0) begin
            $display("SHOULDER_FAIL default_bad=%0d", shoulder_bad);
            fail = 1;
        end

        // 样本1：非法基准（h_back=0，对应 batch_one_bad_porch）
        load_and_count(4'd0, 4'd2, 4'd2, 4'd1);
        if (shoulder_bad !== 1'b1) begin
            $display("SHOULDER_FAIL base_bad_flag=%0d", shoulder_bad);
            fail = 1;
        end
        if (`PORCH_POLICY_REJECT == 1) begin
            if (de_seen != 0) begin
                $display("SHOULDER_FAIL base_reject_de=%0d expect=0", de_seen);
                fail = 1;
            end
        end else begin
            if (de_seen < frame_beats) begin
                $display("SHOULDER_FAIL base_deliver_de=%0d expect>=%0d", de_seen, frame_beats);
                fail = 1;
            end
        end

        // 样本2：更重非法（四路全零，对应 shoulder_dead_all）
        load_and_count(4'd0, 4'd0, 4'd0, 4'd0);
        if (shoulder_bad !== 1'b1) begin
            $display("SHOULDER_FAIL dead_bad_flag=%0d", shoulder_bad);
            fail = 1;
        end
        if (`PORCH_POLICY_REJECT == 1) begin
            if (de_seen != 0) begin
                $display("SHOULDER_FAIL dead_reject_de=%0d expect=0", de_seen);
                fail = 1;
            end
        end else begin
            if (de_seen < frame_beats) begin
                $display("SHOULDER_FAIL dead_deliver_de=%0d expect>=%0d", de_seen, frame_beats);
                fail = 1;
            end
        end

        // 样本3：非法边界（仅 v_front=0，对应 shoulder_edge_zero）
        load_and_count(4'd3, 4'd2, 4'd2, 4'd0);
        if (shoulder_bad !== 1'b1) begin
            $display("SHOULDER_FAIL edgezero_bad_flag=%0d", shoulder_bad);
            fail = 1;
        end
        if (`PORCH_POLICY_REJECT == 1) begin
            if (de_seen != 0) begin
                $display("SHOULDER_FAIL edgezero_reject_de=%0d expect=0", de_seen);
                fail = 1;
            end
        end else begin
            if (de_seen < frame_beats) begin
                $display("SHOULDER_FAIL edgezero_deliver_de=%0d expect>=%0d", de_seen, frame_beats);
                fail = 1;
            end
        end

        // 样本4：边界合法（四路最小非零肩=1，对应 shoulder_edge_min）
        load_and_count(4'd1, 4'd1, 4'd1, 4'd1);
        if (shoulder_bad !== 1'b0) begin
            $display("SHOULDER_FAIL edgemin_bad_flag=%0d expect=0", shoulder_bad);
            fail = 1;
        end
        if (de_seen < frame_beats) begin
            $display("SHOULDER_FAIL edgemin_de=%0d expect>=%0d", de_seen, frame_beats);
            fail = 1;
        end

        if (fail) begin
            $display("SHOULDER_FAIL policy_reject=%0d", `PORCH_POLICY_REJECT);
            $finish;
        end
        $display("SHOULDER_PASS policy_reject=%0d frame_beats=%0d",
                 `PORCH_POLICY_REJECT, frame_beats);
        $finish;
    end
endmodule
