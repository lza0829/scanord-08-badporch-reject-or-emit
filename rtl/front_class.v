`include "timing_params.vh"
`include "porch_policy.vh"

// Front-porch classification with the illegal-shoulder delivery fork.
//   shoulder_bad : 客观非法肩标志（由 porch_book 给出，两种口径下都会点亮提示）
//   PORCH_POLICY_REJECT=1 拒收无成品：非法肩时 de_adj 恒 0，无任何成品节拍
//   PORCH_POLICY_REJECT=0 仍交节拍：非法肩时 de_adj 照常透传，只保留提示
// 合法肩宽（shoulder_bad=0）在两种口径下都正常透传，底线不变。
module front_class (
    input  wire            de_raw,
    input  wire            in_front,   // 接 porch_book.shoulder_bad
    input  wire            mode_cut,   // 预留分叉钩子
    output wire            de_adj
);
    wire illegal_block;
    assign illegal_block = in_front & (`PORCH_POLICY_REJECT == 1);
    assign de_adj = de_raw & ~illegal_block;
    wire unused = mode_cut;
endmodule
